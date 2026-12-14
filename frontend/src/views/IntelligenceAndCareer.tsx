import React, { useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  Bot,
  Compass,
  ExternalLink,
  GitBranch,
  LayoutDashboard,
  Layers,
  ShieldAlert,
} from 'lucide-react';
import type {
  CareerGapsResponse,
  CareerRoadmapResponse,
  CareerTwin,
  RoleMatchResult,
  SkillEvidenceGraph,
} from '../types/api';
import { StatusBadge } from '../components/StatusBadge';
import { EvidenceGraphCanvas } from '../components/EvidenceGraphCanvas';
import { CareerTwin3DOrb } from '../components/three/CareerTwin3DOrb';
import type { NavTab } from './LandingAndOnboarding';

interface DashboardProps {
  twin: CareerTwin | null;
  matches: RoleMatchResult[];
  onNavigate: (tab: NavTab) => void;
  onSelectRole: (roleId: string) => void;
  onAskAssistant?: (prompt?: string) => void;
}

export const DashboardView: React.FC<DashboardProps> = ({
  twin,
  matches,
  onNavigate,
  onSelectRole,
  onAskAssistant,
}) => {
  if (!twin) return null;
  const top = matches[0];
  const verified = twin.skills.filter((s) => s.verification_status === 'verified');
  const unverified = twin.skills.filter((s) => s.verification_status === 'unverified');
  const gaps = twin.skills.filter((s) => s.verification_status === 'confirmed_gap');

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <LayoutDashboard className="w-6 h-6 text-indigo-500" /> Career Intelligence Dashboard
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            {twin.student_id} · {twin.education || 'Education unspecified'} ({twin.academic_year || 'Year N/A'})
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {onAskAssistant && (
            <button
              onClick={() =>
                onAskAssistant(
                  top
                    ? `Summarize my strengths and what I should focus on next for ${top.role_title}.`
                    : 'Summarize my profile strengths and recommended next steps.'
                )
              }
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-indigo-400/50 bg-indigo-500/10 hover:bg-indigo-500/20 text-xs font-semibold"
            >
              <Bot className="w-3.5 h-3.5 text-indigo-500" /> Ask CareerLM
            </button>
          )}
          {top && (
            <button
              onClick={() => {
                onSelectRole(top.role_id);
                onNavigate('roadmap');
              }}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-500/20"
            >
              Build Roadmap for {top.role_title}
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 shadow-lg">
          <div className="text-xs text-slate-500">Top Role Compatibility</div>
          <div className="text-2xl font-bold mt-1 text-indigo-500">
            {top ? `${top.compatibility_score.toFixed(1)}%` : '—'}
          </div>
          <div className="text-xs text-slate-500 mt-1 truncate">{top?.role_title || 'No role matched'}</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 shadow-lg">
          <div className="text-xs text-slate-500">Evidence Coverage</div>
          <div className="text-2xl font-bold mt-1 text-teal-500">
            {top ? `${top.evidence_coverage.toFixed(1)}%` : '—'}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            Confidence: {top ? `${top.confidence_score.toFixed(1)}%` : '—'}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 shadow-lg">
          <div className="text-xs text-slate-500">Verified vs Unverified Skills</div>
          <div className="text-2xl font-bold mt-1">
            <span className="text-emerald-500">{verified.length}</span>{' '}
            <span className="text-sm font-normal text-slate-500">/ {unverified.length} unverified</span>
          </div>
          <div className="text-xs text-slate-500 mt-1">Projects: {twin.projects.length} · Certs: {twin.certifications.length}</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 shadow-lg">
          <div className="text-xs text-slate-500">Confirmed Gaps vs Unknowns</div>
          <div className="text-2xl font-bold mt-1">
            <span className="text-rose-500">{gaps.length}</span>{' '}
            <span className="text-sm font-normal text-slate-500">
              / {top ? top.unknown_skills.length : 0} unknown
            </span>
          </div>
          <div className="text-xs text-slate-500 mt-1">Unknowns are never penalized as gaps</div>
        </div>
      </div>

      <CareerTwin3DOrb
        studentId={twin.student_id}
        skills={twin.skills}
        compatibility={top?.compatibility_score}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-5 space-y-3 shadow-lg">
          <h2 className="font-semibold text-sm">Skill Portfolio by Evidence Status</h2>
          <div className="flex flex-wrap gap-2">
            {twin.skills.length === 0 ? (
              <p className="text-xs text-slate-500">No skills extracted yet. All role requirements remain UNKNOWN.</p>
            ) : (
              twin.skills.map((s) => (
                <div
                  key={s.canonical_skill}
                  className="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 text-xs"
                >
                  <span className="font-semibold">{s.canonical_skill}</span>
                  <StatusBadge status={s.evidence_status} />
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm">Top Recommended Pathways</h2>
            <button onClick={() => onNavigate('recommendations')} className="text-xs text-indigo-500 hover:underline">
              View All
            </button>
          </div>
          <div className="space-y-2.5">
            {matches.slice(0, 4).map((m) => (
              <div
                key={m.role_id}
                className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="font-semibold text-sm truncate">{m.role_title}</div>
                  <div className="text-xs text-slate-500">
                    {m.career_category} · Coverage {m.evidence_coverage.toFixed(0)}% · Unknown {m.unknown_skills.length}
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="font-bold text-sm text-indigo-500">{m.compatibility_score.toFixed(1)}%</div>
                  <button
                    onClick={() => {
                      onSelectRole(m.role_id);
                      onNavigate('gaps');
                    }}
                    className="text-[11px] text-slate-500 hover:text-indigo-500 underline"
                  >
                    Inspect Gaps
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

interface RecommendationsProps {
  matches: RoleMatchResult[];
  disclaimer: string;
  categories: string[];
  selectedCategory: string;
  onCategoryChange: (cat: string) => void;
  onInspectRole: (roleId: string, tab: NavTab) => void;
  onAskAssistant?: (prompt?: string) => void;
}

export const RecommendationsView: React.FC<RecommendationsProps> = ({
  matches,
  disclaimer,
  categories,
  selectedCategory,
  onCategoryChange,
  onInspectRole,
  onAskAssistant,
}) => {
  const [expandedRole, setExpandedRole] = useState<string | null>(matches[0]?.role_id || null);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Compass className="w-6 h-6 text-indigo-500" /> Career Recommendations & Explanations
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{disclaimer}</p>
        </div>
        <select
          value={selectedCategory}
          onChange={(e) => onCategoryChange(e.target.value)}
          className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-xs font-medium"
        >
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      <div className="space-y-4">
        {matches.map((m) => {
          const isOpen = expandedRole === m.role_id;
          return (
            <div
              key={m.role_id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-bold text-base">{m.role_title}</h2>
                    <span className="px-2 py-0.5 rounded-full text-[11px] bg-slate-100 dark:bg-slate-800">
                      {m.career_category}
                    </span>
                    {m.insufficient_evidence_warning && (
                      <span className="px-2 py-0.5 rounded-full text-[11px] bg-amber-500/15 text-amber-600 dark:text-amber-300 border border-amber-500/30">
                        Low Coverage (&lt;30%)
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{m.explanation.summary}</p>
                </div>

                <div className="flex gap-4 text-right shrink-0">
                  <div>
                    <div className="text-[11px] text-slate-500">Compatibility</div>
                    <div className="text-lg font-bold text-indigo-500">{m.compatibility_score.toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500">Coverage</div>
                    <div className="text-lg font-bold text-teal-500">{m.evidence_coverage.toFixed(1)}%</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500">Confidence</div>
                    <div className="text-lg font-bold">{m.confidence_score.toFixed(1)}%</div>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 text-xs">
                <span className="px-2 py-1 rounded bg-emerald-500/10 text-emerald-700 dark:text-emerald-300">
                  Matched Required: {m.matched_required.join(', ') || 'None'}
                </span>
                <span className="px-2 py-1 rounded bg-amber-500/10 text-amber-700 dark:text-amber-300">
                  Unverified: {m.unverified_or_self_reported.join(', ') || 'None'}
                </span>
                <span className="px-2 py-1 rounded bg-slate-500/10 text-slate-600 dark:text-slate-300">
                  UNKNOWN: {m.unknown_skills.join(', ') || 'None'}
                </span>
                <span className="px-2 py-1 rounded bg-rose-500/10 text-rose-700 dark:text-rose-300">
                  Confirmed Gaps: {m.confirmed_gaps.join(', ') || 'None'}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  onClick={() => setExpandedRole(isOpen ? null : m.role_id)}
                  className="text-xs font-semibold text-indigo-500 hover:underline"
                >
                  {isOpen ? 'Hide Score Breakdown' : 'Show Deterministic Score Breakdown'}
                </button>
                <button
                  onClick={() => onInspectRole(m.role_id, 'gaps')}
                  className="text-xs font-semibold text-slate-600 dark:text-slate-300 hover:underline"
                >
                  Gap Analysis
                </button>
                <button
                  onClick={() => onInspectRole(m.role_id, 'roadmap')}
                  className="text-xs font-semibold text-slate-600 dark:text-slate-300 hover:underline"
                >
                  Learning Roadmap
                </button>
                <button
                  onClick={() => onInspectRole(m.role_id, 'interview')}
                  className="text-xs font-semibold text-slate-600 dark:text-slate-300 hover:underline"
                >
                  Interview Readiness
                </button>
                {onAskAssistant && (
                  <button
                    onClick={() =>
                      onAskAssistant(
                        `Why am I a ${m.compatibility_score.toFixed(1)}% match for ${m.role_title} and how can I improve?`
                      )
                    }
                    className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-500 hover:underline"
                  >
                    <Bot className="w-3.5 h-3.5" /> Ask CareerLM
                  </button>
                )}
              </div>

              {isOpen && (
                <div className="pt-2 border-t border-slate-200 dark:border-slate-800 space-y-2">
                  <div className="text-xs text-slate-500">
                    Formula: known_weight={m.score_breakdown.known_weight}, earned_weight=
                    {m.score_breakdown.earned_weight}, rank_score={m.overall_rank_score}
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="text-slate-500 border-b border-slate-200 dark:border-slate-800">
                          <th className="py-1.5 pr-3">Skill</th>
                          <th className="py-1.5 pr-3">Group</th>
                          <th className="py-1.5 pr-3">Status</th>
                          <th className="py-1.5 pr-3">Share</th>
                          <th className="py-1.5 pr-3">Multiplier</th>
                          <th className="py-1.5">Contribution</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                        {m.score_breakdown.per_skill.map((d) => (
                          <tr key={`${d.group}-${d.skill}`}>
                            <td className="py-1.5 pr-3 font-medium">{d.skill}</td>
                            <td className="py-1.5 pr-3 capitalize">{d.group}</td>
                            <td className="py-1.5 pr-3">
                              <StatusBadge status={d.status} />
                            </td>
                            <td className="py-1.5 pr-3 font-mono">{d.share.toFixed(3)}</td>
                            <td className="py-1.5 pr-3 font-mono">{d.multiplier.toFixed(2)}</td>
                            <td className="py-1.5 font-mono">{d.contribution.toFixed(3)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const GraphView: React.FC<{ graph: SkillEvidenceGraph | null }> = ({ graph }) => (
  <div className="space-y-4">
    <div>
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <GitBranch className="w-6 h-6 text-indigo-500" /> Skill Evidence Graph
      </h1>
      <p className="text-sm text-slate-500 dark:text-slate-400">
        Interactive lineage connecting student projects, certifications, work experience, skills, and target roles.
      </p>
    </div>
    {graph ? (
      <EvidenceGraphCanvas graph={graph} />
    ) : (
      <div className="text-sm text-slate-500">Loading graph...</div>
    )}
  </div>
);

interface GapsProps {
  gaps: CareerGapsResponse | null;
  roles: Array<{ role_id: string; role_title: string }>;
  selectedRoleId: string;
  onSelectRole: (id: string) => void;
  onAskAssistant?: (prompt?: string) => void;
}

export const GapsView: React.FC<GapsProps> = ({ gaps, roles, selectedRoleId, onSelectRole, onAskAssistant }) => {
  const verified = gaps?.requirements.filter((r) => r.verification_status === 'verified') || [];
  const unverified = gaps?.requirements.filter((r) => r.verification_status === 'unverified') || [];
  const unknown = gaps?.requirements.filter((r) => r.verification_status === 'unknown') || [];
  const confirmed = gaps?.requirements.filter((r) => r.verification_status === 'confirmed_gap') || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Layers className="w-6 h-6 text-indigo-500" /> Skill-Gap Analysis
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Explicitly separates verified skills, unverified claims, UNKNOWN skills, and CONFIRMED_GAPs.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {onAskAssistant && gaps && (
            <button
              onClick={() => onAskAssistant(`Explain my skill gaps vs unknown areas for ${gaps.role_title}.`)}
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

      {gaps && (
        <>
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 text-sm">
            {gaps.explanation}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              { title: 'Verified Evidence', items: verified, tone: 'border-emerald-500/30' },
              { title: 'Unverified / Self-Reported', items: unverified, tone: 'border-amber-500/30' },
              { title: 'UNKNOWN (Not Penalized as Gap)', items: unknown, tone: 'border-slate-400/30' },
              { title: 'CONFIRMED_GAP', items: confirmed, tone: 'border-rose-500/40' },
            ].map((bucket) => (
              <div
                key={bucket.title}
                className={`rounded-xl border ${bucket.tone} bg-white dark:bg-slate-900 p-4 space-y-3`}
              >
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-sm">{bucket.title}</h2>
                  <span className="text-xs font-mono text-slate-500">{bucket.items.length}</span>
                </div>
                {bucket.items.length === 0 ? (
                  <p className="text-xs text-slate-500">None in this category.</p>
                ) : (
                  <div className="space-y-2">
                    {bucket.items.map((item) => (
                      <div
                        key={`${item.group}-${item.skill}`}
                        className="rounded-lg bg-slate-50 dark:bg-slate-800/50 p-2.5 text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold">
                            {item.skill}{' '}
                            <span className="text-[10px] uppercase text-slate-500">({item.group})</span>
                          </span>
                          <StatusBadge status={item.status} />
                        </div>
                        <p className="text-slate-600 dark:text-slate-300">{item.evidence_description}</p>
                        <p className="text-indigo-600 dark:text-indigo-300 font-medium">Next: {item.action_needed}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};

interface RoadmapProps {
  roadmap: CareerRoadmapResponse | null;
  roles: Array<{ role_id: string; role_title: string }>;
  selectedRoleId: string;
  weeklyHours: number;
  onSelectRole: (id: string) => void;
  onWeeklyHoursChange: (hrs: number) => void;
  onAskAssistant?: (prompt?: string) => void;
}

export const RoadmapView: React.FC<RoadmapProps> = ({
  roadmap,
  roles,
  selectedRoleId,
  weeklyHours,
  onSelectRole,
  onWeeklyHoursChange,
  onAskAssistant,
}) => {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <BookOpen className="w-6 h-6 text-indigo-500" /> Personalized Learning Roadmap
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Prerequisite-ordered study sequence sourced exclusively from <code>data/learning_resources.csv</code>.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {onAskAssistant && roadmap && (
            <button
              onClick={() => onAskAssistant(`What should I learn first in my ${roadmap.role_title} roadmap and why?`)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-indigo-400/50 bg-indigo-500/10 hover:bg-indigo-500/20 text-xs font-semibold"
            >
              <Bot className="w-3.5 h-3.5 text-indigo-500" /> Ask CareerLM
            </button>
          )}
          <label className="text-xs flex items-center gap-2">
            <span>{weeklyHours} hrs/wk</span>
            <input
              type="range"
              min={2}
              max={30}
              value={weeklyHours}
              onChange={(e) => onWeeklyHoursChange(Number(e.target.value))}
            />
          </label>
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

      {roadmap && (
        <>
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3 text-sm">
            <span>{roadmap.explanation}</span>
            <span className="font-mono text-xs px-2.5 py-1 rounded bg-indigo-500/15 text-indigo-500">
              {roadmap.total_estimated_hours}h total · ~{roadmap.estimated_weeks} weeks
            </span>
          </div>

          {roadmap.coverage_limitations.length > 0 && (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 space-y-1">
              <div className="text-xs font-semibold text-amber-700 dark:text-amber-300 flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4" /> Dataset Coverage Limitations (No Fabricated Courses)
              </div>
              <ul className="list-disc pl-5 text-xs space-y-0.5 text-amber-800 dark:text-amber-200">
                {roadmap.coverage_limitations.map((lim, i) => (
                  <li key={i}>{lim}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="space-y-3">
            {roadmap.steps.map((step) => (
              <div
                key={step.step_order}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-start justify-between gap-4"
              >
                <div className="space-y-1.5 max-w-2xl">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-indigo-600 text-white text-xs font-bold inline-flex items-center justify-center">
                      {step.step_order}
                    </span>
                    <span className="font-bold text-sm">{step.resource.resource_title}</span>
                    <StatusBadge status={step.target_status_before} />
                    <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                      {step.resource.difficulty_level} · {step.resource.resource_type}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500">
                    Skill: <strong>{step.skill}</strong> · {step.priority_reason}
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300">
                    Outcome: {step.resource.learning_outcome}
                  </p>
                  {step.resource.prerequisites.length > 0 && (
                    <div className="text-[11px] text-slate-500">
                      Prerequisites: {step.resource.prerequisites.join(', ')}
                    </div>
                  )}
                </div>

                <div className="text-right space-y-2 shrink-0">
                  <div className="font-mono text-xs font-semibold">{step.resource.estimated_hours} hrs</div>
                  {step.resource.resource_url && step.resource.resource_url !== 'UNVERIFIED' ? (
                    <a
                      href={step.resource.resource_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-500 hover:underline"
                    >
                      Open Resource <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                      <AlertCircle className="w-3 h-3" /> URL unverified/blank
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};
