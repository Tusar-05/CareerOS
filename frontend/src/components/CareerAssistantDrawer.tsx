import React, { useEffect, useRef, useState } from 'react';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  PlusCircle,
  Send,
  Sparkles,
  User,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import type {
  AssistantChatResponse,
  ExtractedSkill,
  HealthResponse,
  RoleMatchResult,
} from '../types/api';
import { StatusBadge } from './StatusBadge';
import type { NavTab } from '../views/LandingAndOnboarding';

interface ChatItem {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  rawUserMessage?: string;
  provider_used?: string;
  model_name?: string;
  suggested_tab?: string | null;
  suggested_role_id?: string | null;
  suggested_followups?: string[];
  detected_skills?: ExtractedSkill[];
  citations?: string[];
  skillsApplied?: boolean;
}

const TAB_LABELS: Record<string, string> = {
  landing: 'Overview',
  onboarding: 'Onboarding',
  analysis: 'AI Analysis',
  dashboard: 'Dashboard',
  recommendations: 'Recommendations',
  graph: 'Evidence Graph',
  gaps: 'Skill Gaps',
  roadmap: 'Roadmap',
  twin: 'Career Twin',
  whatif: 'What-If Simulator',
  assessment: 'Skill Assessment',
  interview: 'Interview Prep',
};

interface CareerAssistantDrawerProps {
  open: boolean;
  onClose: () => void;
  studentId: string;
  selectedRoleId?: string;
  topMatch?: RoleMatchResult;
  health: HealthResponse | null;
  pendingPrompt: string | null;
  onConsumePendingPrompt: () => void;
  onNavigate: (tab: NavTab, roleId?: string) => void;
  onTwinUpdated: () => Promise<void>;
}

export const CareerAssistantDrawer: React.FC<CareerAssistantDrawerProps> = ({
  open,
  onClose,
  studentId,
  selectedRoleId,
  topMatch,
  health,
  pendingPrompt,
  onConsumePendingPrompt,
  onNavigate,
  onTwinUpdated,
}) => {
  const [messages, setMessages] = useState<ChatItem[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const roleHint = topMatch
      ? `Your top match right now is **${topMatch.role_title}** (${topMatch.compatibility_score.toFixed(1)}% compatibility).`
      : 'Upload a resume or tell me about your projects to start building your Career Twin.';
    setMessages([
      {
        id: `welcome-${studentId}`,
        role: 'assistant',
        content: `Hi! I'm CareerLM, your personal AI career advisor for ${studentId}. ${roleHint} Ask me anything in plain English — or tell me about a new project or skill you learned and I can add it to your profile.`,
        suggested_followups: [
          topMatch ? `Why am I matched with ${topMatch.role_title}?` : 'What roles fit my profile best?',
          'What should I learn first and why?',
          'Which skills do I still need to verify?',
          'How ready am I for an interview?',
        ],
      },
    ]);
    setError(null);
  }, [studentId, topMatch?.role_id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView?.({ behavior: 'smooth' });
  }, [messages, open, sending]);

  const sendMessage = async (text: string, applyProfileUpdate = false, targetItemId?: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setError(null);
    setSending(true);

    const history = messages
      .filter((m) => !m.id.startsWith('welcome-'))
      .slice(-4)
      .map((m) => ({ role: m.role, content: m.content }));

    if (!applyProfileUpdate) {
      setMessages((prev) => [
        ...prev,
        { id: `u-${Date.now()}`, role: 'user', content: trimmed },
      ]);
      setInput('');
    }

    try {
      const res: AssistantChatResponse = await api.assistantChat({
        student_id: studentId,
        message: trimmed,
        role_id: selectedRoleId || topMatch?.role_id,
        history,
        apply_profile_update: applyProfileUpdate,
      });

      if (applyProfileUpdate && targetItemId) {
        setMessages((prev) =>
          prev.map((m) => (m.id === targetItemId ? { ...m, skillsApplied: true } : m))
        );
      }

      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: res.reply,
          rawUserMessage: trimmed,
          provider_used: res.provider_used,
          model_name: res.model_name,
          suggested_tab: res.suggested_tab,
          suggested_role_id: res.suggested_role_id,
          suggested_followups: res.suggested_followups,
          detected_skills: applyProfileUpdate ? [] : res.detected_skills,
          citations: res.citations,
          skillsApplied: applyProfileUpdate,
        },
      ]);

      if (res.updated_twin) {
        await onTwinUpdated();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'CareerLM could not answer right now.');
    } finally {
      setSending(false);
    }
  };

  useEffect(() => {
    if (open && pendingPrompt && !sending) {
      const promptToSend = pendingPrompt;
      onConsumePendingPrompt();
      void sendMessage(promptToSend);
    }
  }, [open, pendingPrompt]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-label="CareerLM AI Career Advisor"
      className="fixed inset-y-0 right-0 z-40 w-full sm:w-[440px] flex flex-col border-l border-indigo-500/30 bg-white/95 dark:bg-slate-950/95 backdrop-blur-2xl shadow-2xl"
    >
      <div className="px-4 py-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3 bg-gradient-to-r from-indigo-600/10 to-teal-500/10">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-9 h-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-lg shadow-indigo-500/30 shrink-0">
            <Bot className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <div className="font-bold text-sm flex items-center gap-1.5">
              CareerLM Advisor
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border border-emerald-500/30">
                <Sparkles className="w-2.5 h-2.5" />
                {health?.finetuned_active ? 'Fine-Tuned AI' : health?.llm_provider || 'AI Ready'}
              </span>
            </div>
            <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
              Context: {studentId} {topMatch ? `· ${topMatch.role_title}` : ''}
            </div>
          </div>
        </div>
        <button
          type="button"
          aria-label="Close CareerLM Advisor"
          onClick={onClose}
          className="p-1.5 rounded-lg hover:bg-slate-200/70 dark:hover:bg-slate-800"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((m) => (
          <div key={m.id} className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {m.role === 'assistant' && (
              <div className="w-7 h-7 rounded-lg bg-indigo-500/15 text-indigo-500 flex items-center justify-center shrink-0 mt-0.5">
                <Bot className="w-4 h-4" />
              </div>
            )}
            <div
              className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed space-y-2.5 ${
                m.role === 'user'
                  ? 'bg-indigo-600 text-white rounded-br-sm shadow-md shadow-indigo-500/20'
                  : 'bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-bl-sm'
              }`}
            >
              <p className="whitespace-pre-wrap">{m.content}</p>

              {m.citations && m.citations.length > 0 && (
                <div className="flex flex-wrap gap-1 pt-1 border-t border-slate-200/70 dark:border-slate-800">
                  {m.citations.map((c, idx) => (
                    <span
                      key={idx}
                      className="px-2 py-0.5 rounded-md text-[10px] bg-white/80 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200/80 dark:border-slate-700"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              )}

              {m.detected_skills && m.detected_skills.length > 0 && !m.skillsApplied && m.rawUserMessage && (
                <div className="rounded-xl border border-teal-500/35 bg-teal-500/10 p-2.5 space-y-2">
                  <div className="text-[11px] font-semibold text-teal-700 dark:text-teal-300">
                    Detected skill update from your message:
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {m.detected_skills.map((s) => (
                      <span key={s.canonical_skill} className="inline-flex items-center gap-1 text-[11px]">
                        <strong>{s.canonical_skill}</strong>
                        <StatusBadge status={s.evidence_status} />
                      </span>
                    ))}
                  </div>
                  <button
                    type="button"
                    disabled={sending}
                    onClick={() => void sendMessage(m.rawUserMessage!, true, m.id)}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-teal-600 hover:bg-teal-500 text-white text-[11px] font-semibold transition"
                  >
                    <PlusCircle className="w-3.5 h-3.5" /> Add to My Career Twin
                  </button>
                </div>
              )}

              {m.skillsApplied && (
                <div className="inline-flex items-center gap-1 text-[11px] text-emerald-600 dark:text-emerald-300 font-semibold">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Saved to your Career Twin
                </div>
              )}

              {m.suggested_tab && TAB_LABELS[m.suggested_tab] && (
                <div>
                  <button
                    type="button"
                    onClick={() => {
                      onNavigate(m.suggested_tab as NavTab, m.suggested_role_id || undefined);
                      onClose();
                    }}
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-600 dark:text-indigo-300 hover:underline"
                  >
                    Open {TAB_LABELS[m.suggested_tab]} <ArrowRight className="w-3 h-3" />
                  </button>
                </div>
              )}

              {m.suggested_followups && m.suggested_followups.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {m.suggested_followups.map((q) => (
                    <button
                      key={q}
                      type="button"
                      disabled={sending}
                      onClick={() => void sendMessage(q)}
                      className="text-left px-2.5 py-1 rounded-full text-[11px] border border-indigo-500/30 bg-indigo-500/5 hover:bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 transition"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              )}
            </div>
            {m.role === 'user' && (
              <div className="w-7 h-7 rounded-lg bg-slate-200 dark:bg-slate-800 flex items-center justify-center shrink-0 mt-0.5">
                <User className="w-4 h-4" />
              </div>
            )}
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-slate-500 px-2">
            <Sparkles className="w-3.5 h-3.5 text-indigo-500 animate-pulse" />
            CareerLM is thinking based on your Career Twin...
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-2.5 text-xs text-rose-500">
            {error}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage(input);
        }}
        className="p-3 border-t border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 space-y-2"
      >
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about roles, gaps, study plan, or share a new skill..."
            aria-label="Ask CareerLM Input"
            className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-xs focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            aria-label="Send Message"
            className="px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5 transition"
          >
            <Send className="w-3.5 h-3.5" />
          </button>
        </div>
        <div className="text-[10px] text-slate-500 text-center">
          Grounded strictly in {studentId}&apos;s verified skills, role weights &amp; CSV learning catalog.
        </div>
      </form>
    </div>
  );
};
