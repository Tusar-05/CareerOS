import React from 'react';
import type { SkillStatus } from '../types/api';

const STYLES: Record<SkillStatus, string> = {
  ASSESSED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/40',
  DEMONSTRATED: 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border-teal-500/40',
  CERTIFIED: 'bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/40',
  SELF_REPORTED: 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/40',
  UNVERIFIED: 'bg-orange-500/15 text-orange-700 dark:text-orange-300 border-orange-500/40',
  UNKNOWN: 'bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-400/40',
  CONFIRMED_GAP: 'bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/40',
};

const DESCRIPTIONS: Record<SkillStatus, string> = {
  ASSESSED: 'Verified by passing a CareerOS skill assessment.',
  DEMONSTRATED: 'Backed by concrete project or work experience evidence.',
  CERTIFIED: 'Backed by a completed certification.',
  SELF_REPORTED: 'Listed by you, not yet backed by a project or assessment.',
  UNVERIFIED: 'Mentioned as in-progress or awaiting proof.',
  UNKNOWN: 'Not mentioned yet — never penalized as a gap.',
  CONFIRMED_GAP: 'Explicitly noted as an area you have not learned yet.',
};

export const StatusBadge: React.FC<{ status: SkillStatus; hypothetical?: boolean }> = ({
  status,
  hypothetical,
}) => {
  return (
    <span className="inline-flex items-center gap-1" title={DESCRIPTIONS[status]}>
      <span
        className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border ${STYLES[status]}`}
      >
        {status}
      </span>
      {hypothetical && (
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-fuchsia-500/15 text-fuchsia-600 dark:text-fuchsia-300 border border-fuchsia-500/40">
          HYPOTHETICAL
        </span>
      )}
    </span>
  );
};
