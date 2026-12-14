import React, { useRef, useState } from 'react';
import { FileUp, Sparkles } from 'lucide-react';

interface ResumeUploadCardProps {
  activeStudentId: string;
  loading: boolean;
  lastUploadedMeta?: { filename: string; charCount: number; preview: string } | null;
  onUploadResume: (file: File, attachToActive: boolean) => Promise<void>;
}

export const ResumeUploadCard: React.FC<ResumeUploadCardProps> = ({
  activeStudentId,
  loading,
  lastUploadedMeta,
  onUploadResume,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [attachToActive, setAttachToActive] = useState(false);
  const [dragging, setDragging] = useState(false);

  const handleFilePick = (file: File | undefined | null) => {
    if (file) setSelectedFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    await onUploadResume(selectedFile, attachToActive);
  };

  return (
    <div className="rounded-2xl border border-indigo-500/35 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-5 space-y-4 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-bold text-base flex items-center gap-2">
            <FileUp className="w-5 h-5 text-indigo-500" /> Upload Resume File for AI Reading
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Supports <code>.pdf</code>, <code>.docx</code>, <code>.txt</code>, and <code>.md</code> (up to 5 MB).
            CareerLM extracts skills, project evidence, certifications, and explicit gaps into your Career Twin.
          </p>
        </div>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFilePick(e.dataTransfer.files?.[0]);
        }}
        onClick={() => inputRef.current?.click()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-5 text-center transition ${
          dragging
            ? 'border-indigo-500 bg-indigo-500/10'
            : 'border-slate-300 dark:border-slate-700 hover:border-indigo-400 hover:bg-indigo-500/5'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md"
          aria-label="Resume File Input"
          className="hidden"
          onChange={(e) => handleFilePick(e.target.files?.[0])}
        />
        <div className="text-sm font-semibold">
          {selectedFile
            ? `Selected: ${selectedFile.name} (${(selectedFile.size / 1024).toFixed(1)} KB)`
            : 'Drag & drop your resume here, or click to browse'}
        </div>
        <div className="text-xs text-slate-500 mt-1">PDF, DOCX, TXT, or Markdown</div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-4 text-xs">
          <label className="inline-flex items-center gap-1.5 cursor-pointer">
            <input
              type="radio"
              checked={!attachToActive}
              onChange={() => setAttachToActive(false)}
            />
            <span>Create new student profile from resume</span>
          </label>
          <label className="inline-flex items-center gap-1.5 cursor-pointer">
            <input
              type="radio"
              checked={attachToActive}
              onChange={() => setAttachToActive(true)}
            />
            <span>Merge onto active student ({activeStudentId})</span>
          </label>
        </div>

        <button
          type="button"
          disabled={!selectedFile || loading}
          onClick={() => void handleUpload()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-semibold shadow-lg shadow-indigo-500/20 transition"
        >
          <Sparkles className="w-4 h-4" />
          {loading ? 'Reading Resume...' : 'Read & Analyze Resume with AI'}
        </button>
      </div>

      {lastUploadedMeta && (
        <details className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3 text-xs">
          <summary className="cursor-pointer font-semibold">
            Extracted Resume Text Preview — {lastUploadedMeta.filename} ({lastUploadedMeta.charCount} chars)
          </summary>
          <pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] text-slate-600 dark:text-slate-300 max-h-48 overflow-y-auto">
            {lastUploadedMeta.preview}
          </pre>
        </details>
      )}
    </div>
  );
};
