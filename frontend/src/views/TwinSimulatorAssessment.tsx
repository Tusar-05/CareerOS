import React, { useState } from 'react';
import {
  Award,
  Bot,
  CheckCircle2,
  FlaskConical,
  ClipboardCheck,
  RefreshCw,
  UserCheck,
  XCircle,
} from 'lucide-react';
import type {
  AssessmentEvaluateResponse,
  AssessmentGenerateResponse,
  CareerTwin,
  InterviewReadinessSummary,
  SkillStatus,
  WhatIfSimulateResponse,
} from '../types/api';
import { StatusBadge } from '../components/StatusBadge';
import { CareerTwin3DOrb } from '../components/three/CareerTwin3DOrb';

export const CareerTwinView: React.FC<{
  twin: CareerTwin | null;
  onRefresh: () => void;
}> = ({ twin, onRefresh }) => {
  if (!twin) return null;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <UserCheck className="w-6 h-6 text-indigo-500" /> Career Twin ({twin.student_id})
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Continuously updated structured representation persisted in SQLite. Last updated:{' '}
            {twin.updated_at ? new Date(twin.updated_at).toLocaleString() : 'Now'}
          </p>
        </div>
        <button
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh Twin
        </button>
      </div>

      <CareerTwin3DOrb studentId={twin.student_id} skills={twin.skills} />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 space-y-2 text-xs shadow-lg">
          <div className="font-semibold text-sm">Academic Profile</div>
          <div>Education: {twin.education || 'Unspecified'}</div>
          <div>Year: {twin.academic_year || 'Unspecified'}</div>
          <div>Degree: {twin.degree || 'Unspecified'}</div>
          <div>Interests: {twin.career_interests.join(', ') || 'Unspecified'}</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2 text-xs">
          <div className="font-semibold text-sm">Projects ({twin.projects.length})</div>
          <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
            {twin.projects.length ? twin.projects.map((p, i) => <li key={i}>{p}</li>) : <li>None supplied</li>}
          </ul>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2 text-xs">
          <div className="font-semibold text-sm">
            Certifications ({twin.certifications.length}) & Experience ({twin.experience.length})
          </div>
          <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
            {twin.certifications.map((c, i) => (
              <li key={`c-${i}`}>{c}</li>
            ))}
            {twin.experience.map((e, i) => (
              <li key={`e-${i}`}>{e}</li>
            ))}
            {twin.certifications.length === 0 && twin.experience.length === 0 && <li>None supplied</li>}
          </ul>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h2 className="font-semibold text-sm">Tracked Skills ({twin.skills.length})</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {twin.skills.map((s) => (
            <div
              key={s.canonical_skill}
              className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-sm">{s.canonical_skill}</span>
                <StatusBadge status={s.evidence_status} />
              </div>
              <p className="text-slate-600 dark:text-slate-300">{s.evidence_description}</p>
            </div>
          ))}
        </div>
      </div>

      {twin.assessment_history.length > 0 && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-2">
          <h2 className="font-semibold text-sm">Assessment History</h2>
          <div className="space-y-2 text-xs">
            {twin.assessment_history.map((a, i) => (
              <div key={i} className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2">
                <div>
                  <strong>{a.skill}</strong> ({a.assessment_id}) — {a.feedback}
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="font-mono">{a.score}/100</span>
                  <StatusBadge status={a.resulting_status} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

interface WhatIfProps {
  studentId: string;
  roles: Array<{ role_id: string; role_title: string }>;
  simulation: WhatIfSimulateResponse | null;
  loading: boolean;
  onSimulate: (
    skills: Array<{ skill: string; simulated_status: SkillStatus }>,
    roleId?: string
  ) => Promise<void>;
}

const SUGGESTED_SKILLS = [
  'Docker',
  'Kubernetes',
  'FastAPI',
  'TypeScript',
  'PyTorch',
  'SQL',
  'Terraform',
  'AWS',
  'CI/CD',
  'RTOS',
  'Verilog',
  'ROS',
];

export const WhatIfView: React.FC<WhatIfProps> = ({
  roles,
  simulation,
  loading,
  onSimulate,
}) => {
  const [skillInput, setSkillInput] = useState('Docker');
  const [simStatus, setSimStatus] = useState<SkillStatus>('DEMONSTRATED');
  const [hypSkills, setHypSkills] = useState<Array<{ skill: string; simulated_status: SkillStatus }>>([
    { skill: 'Docker', simulated_status: 'DEMONSTRATED' },
    { skill: 'Kubernetes', simulated_status: 'DEMONSTRATED' },
  ]);
  const [targetRole, setTargetRole] = useState<string>('');

  const addSkill = (name: string) => {
    const trimmed = name.trim();
    if (!trimmed || hypSkills.some((s) => s.skill.toLowerCase() === trimmed.toLowerCase())) return;
    setHypSkills([...hypSkills, { skill: trimmed, simulated_status: simStatus }]);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <FlaskConical className="w-6 h-6 text-fuchsia-500" /> Career What-If Simulator
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Test hypothetical skill additions safely. Hypothetical skills are NEVER saved into your verified Career Twin.
        </p>
      </div>

      <div className="rounded-xl border border-fuchsia-500/40 bg-fuchsia-500/10 p-3.5 text-xs font-medium text-fuchsia-700 dark:text-fuchsia-300">
        Isolation Guarantee: Simulated results carry <code>is_hypothetical: true</code> and{' '}
        <code>persisted_to_twin: false</code>. Your persistent Career Twin remains untouched.
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex flex-wrap gap-2">
          <input
            value={skillInput}
            onChange={(e) => setSkillInput(e.target.value)}
            placeholder="Add hypothetical skill..."
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
          />
          <select
            value={simStatus}
            onChange={(e) => setSimStatus(e.target.value as SkillStatus)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs"
          >
            <option value="DEMONSTRATED">Simulated: DEMONSTRATED</option>
            <option value="ASSESSED">Simulated: ASSESSED</option>
            <option value="CERTIFIED">Simulated: CERTIFIED</option>
          </select>
          <button
            type="button"
            onClick={() => addSkill(skillInput)}
            className="px-3 py-1.5 rounded-lg border border-indigo-500 text-indigo-500 text-xs font-semibold hover:bg-indigo-500/10"
          >
            + Add Hypothetical Skill
          </button>
          <select
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs"
          >
            <option value="">Top 5 Roles (Auto)</option>
            {roles.map((r) => (
              <option key={r.role_id} value={r.role_id}>
                {r.role_title}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {SUGGESTED_SKILLS.map((sk) => (
            <button
              key={sk}
              type="button"
              onClick={() => addSkill(sk)}
              className="px-2 py-0.5 rounded-full text-[11px] border border-slate-300 dark:border-slate-700 hover:border-fuchsia-400"
            >
              + {sk}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap gap-2">
          {hypSkills.map((h) => (
            <span
              key={h.skill}
              className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-fuchsia-500/15 text-fuchsia-700 dark:text-fuchsia-300 border border-fuchsia-500/30 text-xs"
            >
              <span>
                {h.skill} ({h.simulated_status})
              </span>
              <button
                onClick={() => setHypSkills(hypSkills.filter((x) => x.skill !== h.skill))}
                className="font-bold hover:text-rose-500"
              >
                ×
              </button>
            </span>
          ))}
        </div>

        <button
          onClick={() => onSimulate(hypSkills, targetRole || undefined)}
          disabled={loading || hypSkills.length === 0}
          className="px-4 py-2 rounded-xl bg-fuchsia-600 hover:bg-fuchsia-500 disabled:opacity-50 text-white text-xs font-semibold"
        >
          {loading ? 'Simulating...' : 'Run Hypothetical Simulation'}
        </button>
      </div>

      {simulation && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm">Before vs. After Compatibility & Coverage Deltas</h2>
            <span className="text-xs font-mono text-fuchsia-500">
              persisted_to_twin: {String(simulation.persisted_to_twin)}
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-slate-500 border-b border-slate-200 dark:border-slate-800">
                  <th className="py-2 pr-3">Role</th>
                  <th className="py-2 pr-3">Before Compat</th>
                  <th className="py-2 pr-3">After Compat</th>
                  <th className="py-2 pr-3">Delta</th>
                  <th className="py-2 pr-3">Before Coverage</th>
                  <th className="py-2">After Coverage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {simulation.deltas.map((d) => (
                  <tr key={d.role_id}>
                    <td className="py-2 pr-3 font-semibold">{d.role_title}</td>
                    <td className="py-2 pr-3 font-mono">{d.before_compatibility.toFixed(1)}%</td>
                    <td className="py-2 pr-3 font-mono font-bold">{d.after_compatibility.toFixed(1)}%</td>
                    <td
                      className={`py-2 pr-3 font-mono font-bold ${
                        d.delta > 0 ? 'text-emerald-500' : d.delta < 0 ? 'text-rose-500' : 'text-slate-500'
                      }`}
                    >
                      {d.delta >= 0 ? `+${d.delta.toFixed(1)}%` : `${d.delta.toFixed(1)}%`}
                    </td>
                    <td className="py-2 pr-3 font-mono">{d.before_coverage.toFixed(1)}%</td>
                    <td className="py-2 font-mono text-teal-500 font-bold">{d.after_coverage.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

interface AssessmentProps {
  twin: CareerTwin | null;
  generated: AssessmentGenerateResponse | null;
  evaluated: AssessmentEvaluateResponse | null;
  loading: boolean;
  onGenerate: (skills: string[]) => Promise<void>;
  onEvaluate: (responses: Array<{ question_id: string; skill: string; answer: string }>) => Promise<void>;
}

export const AssessmentView: React.FC<AssessmentProps> = ({
  twin,
  generated,
  evaluated,
  loading,
  onGenerate,
  onEvaluate,
}) => {
  const defaultSkills =
    twin?.skills
      .filter((s) => s.verification_status !== 'verified')
      .map((s) => s.canonical_skill)
      .slice(0, 3) || [];
  const [skillsInput, setSkillsInput] = useState(
    defaultSkills.length ? defaultSkills.join(', ') : 'Python, Docker, SQL'
  );
  const [answers, setAnswers] = useState<Record<string, string>>({});

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!generated) return;
    await onEvaluate(
      generated.questions.map((q) => ({
        question_id: q.question_id,
        skill: q.skill,
        answer: answers[q.question_id] || '',
      }))
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ClipboardCheck className="w-6 h-6 text-indigo-500" /> Practical Skill Assessment
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Verify self-reported or unknown skills. Passing (&ge;60) upgrades to <code>ASSESSED</code>; failing records{' '}
          <code>CONFIRMED_GAP</code>.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 flex flex-wrap items-center gap-3">
        <input
          value={skillsInput}
          onChange={(e) => setSkillsInput(e.target.value)}
          placeholder="Skills to assess (comma-separated)"
          className="flex-1 min-w-[240px] rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <button
          onClick={() =>
            onGenerate(
              skillsInput
                .split(',')
                .map((s) => s.trim())
                .filter(Boolean)
            )
          }
          disabled={loading}
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
        >
          Generate Assessment
        </button>
      </div>

      {generated && (
        <form
          onSubmit={handleSubmit}
          className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-5"
        >
          <div className="text-xs font-mono text-slate-500">Assessment ID: {generated.assessment_id}</div>
          {generated.questions.map((q) => (
            <div key={q.question_id} className="space-y-2 border-b border-slate-100 dark:border-slate-800 pb-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-sm">
                  {q.question_id}: {q.skill}
                </span>
                <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                  {q.question_type} · {q.difficulty}
                </span>
              </div>
              <p className="text-sm">{q.prompt}</p>
              {q.question_type === 'multiple_choice' && q.options.length > 0 ? (
                <div className="space-y-1.5 pt-1">
                  {q.options.map((opt) => (
                    <label key={opt} className="flex items-center gap-2 text-xs cursor-pointer">
                      <input
                        type="radio"
                        name={q.question_id}
                        value={opt}
                        checked={answers[q.question_id] === opt}
                        onChange={(e) => setAnswers({ ...answers, [q.question_id]: e.target.value })}
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <textarea
                  rows={3}
                  value={answers[q.question_id] || ''}
                  onChange={(e) => setAnswers({ ...answers, [q.question_id]: e.target.value })}
                  placeholder="Enter your technical explanation (or 'I don't know' if unfamiliar)..."
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-xs"
                />
              )}
            </div>
          ))}
          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
          >
            Submit & Update Career Twin
          </button>
        </form>
      )}

      {evaluated && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h2 className="font-semibold text-sm">Assessment Results (Persisted to Career Twin)</h2>
          <div className="space-y-2">
            {evaluated.results.map((r) => (
              <div
                key={r.question_id}
                className="rounded-lg bg-slate-50 dark:bg-slate-800/50 p-3 flex items-center justify-between gap-3 text-xs"
              >
                <div className="flex items-start gap-2">
                  {r.passed ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                  ) : (
                    <XCircle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
                  )}
                  <div>
                    <div className="font-semibold">
                      {r.skill} — {r.score}/100
                    </div>
                    <div className="text-slate-600 dark:text-slate-300">{r.feedback}</div>
                  </div>
                </div>
                <StatusBadge status={r.resulting_status} />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

interface InterviewProps {
  readiness: InterviewReadinessSummary | null;
  roles: Array<{ role_id: string; role_title: string }>;
  selectedRoleId: string;
  onSelectRole: (id: string) => void;
  onAskAssistant?: (prompt?: string) => void;
}

export const InterviewReadinessView: React.FC<InterviewProps> = ({
  readiness,
  roles,
  selectedRoleId,
  onSelectRole,
  onAskAssistant,
}) => {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Award className="w-6 h-6 text-indigo-500" /> Interview Readiness Analysis
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Readiness score combines verified required coverage, evidence completeness, and assessment pass rate.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {onAskAssistant && readiness && (
            <button
              onClick={() =>
                onAskAssistant(
                  `How ready am I for a ${readiness.role_title} interview, and what topics should I prepare first?`
                )
              }
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-indigo-400/50 bg-indigo-500/10 hover:bg-indigo-500/20 text-xs font-semibold"
            >
              <Bot className="w-3.5 h-3.5 text-indigo-500" /> Ask CareerLM
            </button>
          )}
          <select
            value={selectedRoleId}
            onChange={(e) => onSelectRole(e.target.value)}
            className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-xs font-medium"
          >
            {roles.map((r) => (
              <option key={r.role_id} value={r.role_id}>
                {r.role_title}
              </option>
            ))}
          </select>
        </div>
      </div>

      {readiness && (
        <>
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="text-xs text-slate-500">Target Role: {readiness.role_title}</div>
              <div className="text-3xl font-bold mt-1">{readiness.readiness_score.toFixed(1)} / 100</div>
            </div>
            <span className="px-4 py-1.5 rounded-full text-sm font-bold bg-indigo-500/15 text-indigo-500 border border-indigo-500/30">
              {readiness.readiness_tier}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2 text-xs">
              <h2 className="font-semibold text-sm">Likely Interview Topics</h2>
              <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                {readiness.likely_interview_topics.map((t, i) => (
                  <li key={i}>{t}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2 text-xs">
              <h2 className="font-semibold text-sm">Preparation Actions</h2>
              <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                {readiness.preparation_actions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <div className="rounded-xl border border-emerald-500/30 bg-white dark:bg-slate-900 p-3.5">
              <div className="font-semibold text-emerald-600 dark:text-emerald-400">Verified Strengths</div>
              <div className="mt-1">{readiness.verified_strengths.join(', ') || 'None'}</div>
            </div>
            <div className="rounded-xl border border-amber-500/30 bg-white dark:bg-slate-900 p-3.5">
              <div className="font-semibold text-amber-600 dark:text-amber-400">Verification Probes</div>
              <div className="mt-1">{readiness.verification_needed.join(', ') || 'None'}</div>
            </div>
            <div className="rounded-xl border border-slate-400/30 bg-white dark:bg-slate-900 p-3.5">
              <div className="font-semibold text-slate-500">Unknown Areas</div>
              <div className="mt-1">{readiness.unknown_areas.join(', ') || 'None'}</div>
            </div>
            <div className="rounded-xl border border-rose-500/30 bg-white dark:bg-slate-900 p-3.5">
              <div className="font-semibold text-rose-600 dark:text-rose-400">Confirmed Gaps</div>
              <div className="mt-1">{readiness.confirmed_gaps.join(', ') || 'None'}</div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
