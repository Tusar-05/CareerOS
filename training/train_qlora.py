"""Reproducible QLoRA fine-tuning script for CareerLM (requires GPU + training/requirements.txt)."""

from __future__ import annotations

import argparse
import inspect
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Fine-tune CareerLM with 4-bit QLoRA.")
    p.add_argument("--model-id", default="unsloth/Qwen2.5-3B-Instruct-bnb-4bit")
    p.add_argument("--train-file", default=str(REPO_ROOT / "data/training/train.jsonl"))
    p.add_argument("--eval-file", default=str(REPO_ROOT / "data/training/eval.jsonl"))
    p.add_argument("--output-dir", default=str(REPO_ROOT / "models/careerlm-lora"))
    p.add_argument("--epochs", type=int, default=1)
    p.add_argument("--max-steps", type=int, default=140)
    p.add_argument("--batch-size", type=int, default=2)
    p.add_argument("--grad-accum", type=int, default=4)
    p.add_argument("--lr", type=float, default=2e-4)
    p.add_argument("--max-seq-len", type=int, default=512)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    import torch
    from datasets import load_dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTConfig, SFTTrainer

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required for 4-bit QLoRA training.")

    compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    load_kwargs: dict = {"device_map": "auto"}
    if "bnb-4bit" not in args.model_id.lower():
        load_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )
    else:
        load_kwargs["dtype"] = compute_dtype

    tokenizer = AutoTokenizer.from_pretrained(args.model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(args.model_id, **load_kwargs)
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    dataset = load_dataset("json", data_files={"train": args.train_file, "eval": args.eval_file})

    def _format_example(ex: dict) -> dict:
        return {"text": tokenizer.apply_chat_template(ex["messages"], tokenize=False, add_generation_prompt=False)}

    train_ds = dataset["train"].map(_format_example, remove_columns=dataset["train"].column_names)
    eval_ds = dataset["eval"].map(_format_example, remove_columns=dataset["eval"].column_names)

    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )

    sft_sig = inspect.signature(SFTConfig.__init__).parameters
    sft_kwargs: dict = {
        "output_dir": args.output_dir,
        "num_train_epochs": args.epochs,
        "max_steps": args.max_steps,
        "per_device_train_batch_size": args.batch_size,
        "gradient_accumulation_steps": args.grad_accum,
        "learning_rate": args.lr,
        "logging_steps": 10,
        "eval_strategy": "steps",
        "eval_steps": 35,
        "save_strategy": "steps",
        "save_steps": 70,
        "bf16": torch.cuda.is_bf16_supported(),
        "fp16": not torch.cuda.is_bf16_supported(),
        "gradient_checkpointing": True,
        "optim": "paged_adamw_8bit",
        "seed": args.seed,
        "report_to": "none",
    }
    if "dataset_text_field" in sft_sig:
        sft_kwargs["dataset_text_field"] = "text"
    if "max_length" in sft_sig:
        sft_kwargs["max_length"] = args.max_seq_len
    elif "max_seq_length" in sft_sig:
        sft_kwargs["max_seq_length"] = args.max_seq_len

    sft_args = SFTConfig(**sft_kwargs)

    trainer_sig = inspect.signature(SFTTrainer.__init__).parameters
    trainer_kwargs: dict = {
        "model": model,
        "args": sft_args,
        "train_dataset": train_ds,
        "eval_dataset": eval_ds,
        "peft_config": lora_config,
    }
    if "processing_class" in trainer_sig:
        trainer_kwargs["processing_class"] = tokenizer
    elif "tokenizer" in trainer_sig:
        trainer_kwargs["tokenizer"] = tokenizer

    trainer = SFTTrainer(**trainer_kwargs)

    result = trainer.train()
    eval_metrics = trainer.evaluate()
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)

    metadata = {
        "model_id": args.model_id,
        "seed": args.seed,
        "max_steps": args.max_steps,
        "train_loss": float(result.training_loss),
        "eval_metrics": {k: float(v) if isinstance(v, (int, float)) else v for k, v in eval_metrics.items()},
        "gpu_name": torch.cuda.get_device_name(0),
        "lora_r": 16,
        "lora_alpha": 32,
        "train_examples": len(train_ds),
        "eval_examples": len(eval_ds),
    }
    Path(args.output_dir, "training_run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("Training complete:", json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
