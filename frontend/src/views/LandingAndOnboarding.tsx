import React, { useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  FileText,
  Sparkles,
  UserPlus,
} from 'lucide-react';
import type {
  CareerTwin,
  HealthResponse,
  ProfileAnalyzeResponse,
  StudentProfile,
  StudentSummary,
} from '../types/api';
import { StatusBadge } from '../components/StatusBadge';
import { CareerTwin3DOrb } from '../components/three/CareerTwin3DOrb';
import { ResumeUploadCard } from '../components/ResumeUploadCard';

export type NavTab =
  | 'landing'
  | 'onboarding'
  | 'analysis'
  | 'dashboard'
  | 'recommendations'
  | 'graph'
  | 'gaps'
  | 'roadmap'
  | 'twin'
  | 'whatif'
  | 'assessment'
  | 'interview';

interface LandingProps {
  health: HealthResponse | null;
  students: StudentSummary[];
  activeStudentId: string;
  activeTwin?: CareerTwin | null;
  topCompatibility?: number;
  onSelectStudent: (id: string) => void;
  onNavigate: (tab: NavTab) => void;
}

export const LandingView: React.FC<LandingProps> = ({
  health,
  students,
  activeStudentId,
  activeTwin,
  topCompatibility,
  onSelectStudent,
  onNavigate,
}) => {
  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-indigo-500/25 bg-white/75 dark:bg-slate-900/70 backdrop-blur-xl p-6 sm:p-8 shadow-2xl grid grid-cols-1 lg:grid-cols-5 gap-6 items-center">
        <div className="lg:col-span-3 space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border border-indigo-500/30">
            <Sparkles className="w-3.5 h-3.5" /> 3D Evidence-Grounded Career Intelligence
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
            CareerOS — Turn Student Evidence Into Clear Career Pathways
          </h1>
          <p className="text-slate-600 dark:text-slate-300 text-base leading-relaxed">
            Built around an interactive 3D <strong>Career Twin</strong>, deterministic role compatibility scoring,
            strict separation of <strong>UNKNOWN</strong> vs. <strong>CONFIRMED_GAP</strong> skills, prerequisite-aware
            learning roadmaps, and safe <strong>What-If</strong> simulations.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <button
              onClick={() => onNavigate('onboarding')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold shadow-lg shadow-indigo-500/25 transition"
            >
              Onboard / Enter Profile <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => onNavigate('graph')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-indigo-400/40 bg-indigo-500/10 hover:bg-indigo-500/20 text-sm font-semibold transition"
            >
              Explore 3D Skill Graph
            </button>
            <button
              onClick={() => onNavigate('dashboard')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-sm font-semibold transition"
            >
              Open Career Dashboard
            </button>
          </div>
        </div>
        <div className="lg:col-span-2">
          <CareerTwin3DOrb
            studentId={activeTwin?.student_id || activeStudentId}
            skills={activeTwin?.skills || []}
            compatibility={topCompatibility}
          />
        </div>
      </section>

      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500">Student Profiles</div>
          <div className="text-2xl font-bold mt-1">{health?.datasets.students ?? students.length}</div>
          <div className="text-xs text-slate-500 mt-1">Synthetic + custom persisted profiles</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500">Target Job Roles</div>
          <div className="text-2xl font-bold mt-1">{health?.datasets.roles ?? 26}</div>
          <div className="text-xs text-slate-500 mt-1">Across 11 engineering categories</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500">Verified Learning Resources</div>
          <div className="text-2xl font-bold mt-1">{health?.datasets.resources ?? 136}</div>
          <div className="text-xs text-slate-500 mt-1">Sourced solely from CSV dataset</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500">CareerLM Provider</div>
          <div className="text-sm font-bold mt-1 flex items-center gap-1.5">
            <Cpu className="w-4 h-4 text-indigo-500" />
            {health?.llm_provider ?? 'connecting...'}
          </div>
          <div className="text-xs text-slate-500 mt-1 truncate">{health?.llm_model ?? ''}</div>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold text-base">Quick-Load Student Profile</h2>
          <span className="text-xs text-slate-500">Active: {activeStudentId}</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 max-h-80 overflow-y-auto pr-1">
          {students.map((s) => (
            <button
              key={s.student_id}
              onClick={() => {
                onSelectStudent(s.student_id);
                onNavigate('dashboard');
              }}
              className={`text-left rounded-xl border p-3.5 transition ${
                s.student_id === activeStudentId
                  ? 'border-indigo-500 bg-indigo-500/10'
                  : 'border-slate-200 dark:border-slate-800 hover:border-indigo-400'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-sm">{s.student_id}</span>
                <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                  {s.academic_year || 'Unspecified'}
                </span>
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-300 mt-1 truncate">
                {s.education || 'Sparse Education Info'}
              </div>
              <div className="text-[11px] text-slate-500 mt-1.5">
                {s.skill_count} listed skills · {s.project_count} projects
              </div>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
};

interface OnboardingProps {
  currentProfile: StudentProfile | null;
  loading: boolean;
  onAnalyzeNewProfile: (payload: {
    education: string;
    academic_year: string;
    degree: string;
    skills: string[];
    projects: string[];
    certifications: string[];
    experience: string[];
    career_interests: string[];
    learning_preferences: string[];
    raw_text: string;
  }) => Promise<void>;
  activeStudentId: string;
  lastUploadedMeta?: { filename: string; charCount: number; preview: string } | null;
  onUploadResume: (file: File, attachToActive: boolean) => Promise<void>;
}

export const OnboardingView: React.FC<OnboardingProps> = ({
  currentProfile,
  loading,
  onAnalyzeNewProfile,
  activeStudentId,
  lastUploadedMeta,
  onUploadResume,
}) => {
  const [education, setEducation] = useState(currentProfile?.education || 'B.Tech Computer Science');
  const [academicYear, setAcademicYear] = useState(currentProfile?.academic_year || '2nd year');
  const [degree, setDegree] = useState(currentProfile?.degree || 'Bachelor of Technology');
  const [skillsText, setSkillsText] = useState(currentProfile?.skills.join(' | ') || 'Python | Git | SQL');
  const [projectsText, setProjectsText] = useState(
    currentProfile?.projects.join('\n') || 'REST API Task Tracker — Built a FastAPI backend with SQLite'
  );
  const [certsText, setCertsText] = useState(currentProfile?.certifications.join('\n') || '');
  const [expText, setExpText] = useState(currentProfile?.experience.join('\n') || '');
  const [interestsText, setInterestsText] = useState(
    currentProfile?.career_interests.join(' | ') || 'Backend Development | Cloud Engineering'
  );
  const [prefsText, setPrefsText] = useState(
    currentProfile?.learning_preferences.join(' | ') || 'Hands-on labs | 8 hours/week'
  );
  const [rawText, setRawText] = useState('');

  const splitLinesOrPipes = (s: string) =>
    s
      .split(/\||\n/)
      .map((x) => x.trim())
      .filter(Boolean);

  const loadSparsePreset = () => {
    setEducation('B.Sc Computer Science');
    setAcademicYear('1st year');
    setDegree('Bachelor of Science');
    setSkillsText('Python');
    setProjectsText('');
    setCertsText('');
    setExpText('');
    setInterestsText('Software Development');
    setRawText('1st year student exploring Python. No experience with Docker or Kubernetes yet.');
  };

  const loadAmbiguousPreset = () => {
    setEducation('');
    setAcademicYear('');
    setDegree('');
    setSkillsText('Machine Learning | PyTorch | Deep Learning | Kubernetes');
    setProjectsText('');
    setCertsText('AWS Solutions Architect — In progress');
    setExpText('');
    setInterestsText('AI/ML');
    setRawText('I am an expert in AI and ML, though I have no experience with Docker or Terraform.');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onAnalyzeNewProfile({
      education,
      academic_year: academicYear,
      degree,
      skills: splitLinesOrPipes(skillsText),
      projects: splitLinesOrPipes(projectsText),
      certifications: splitLinesOrPipes(certsText),
      experience: splitLinesOrPipes(expText),
      career_interests: splitLinesOrPipes(interestsText),
      learning_preferences: splitLinesOrPipes(prefsText),
      raw_text: rawText,
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <UserPlus className="w-6 h-6 text-indigo-500" /> Student Onboarding & Profile Entry
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Upload a resume file or enter structured background / narrative text to create and analyze a Career Twin.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={loadSparsePreset}
            className="px-3 py-1.5 rounded-lg text-xs font-medium border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            Preset: Sparse + Explicit Gap
          </button>
          <button
            type="button"
            onClick={loadAmbiguousPreset}
            className="px-3 py-1.5 rounded-lg text-xs font-medium border border-amber-400/50 text-amber-600 dark:text-amber-300 hover:bg-amber-500/10"
          >
            Preset: Contradictory / In-Progress
          </button>
        </div>
      </div>

      <ResumeUploadCard
        activeStudentId={activeStudentId}
        loading={loading}
        lastUploadedMeta={lastUploadedMeta}
        onUploadResume={onUploadResume}
      />

      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-6 space-y-4 shadow-xl"
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <label className="block text-xs font-medium space-y-1">
            <span>Education / Major</span>
            <input
              value={education}
              onChange={(e) => setEducation(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium space-y-1">
            <span>Academic Year</span>
            <input
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium space-y-1">
            <span>Degree</span>
            <input
              value={degree}
              onChange={(e) => setDegree(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
        </div>

        <label className="block text-xs font-medium space-y-1">
          <span>Self-Reported Skills (separated by | or newline)</span>
          <input
            value={skillsText}
            onChange={(e) => setSkillsText(e.target.value)}
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
        </label>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <label className="block text-xs font-medium space-y-1">
            <span>Projects (one per line or | separated)</span>
            <textarea
              rows={3}
              value={projectsText}
              onChange={(e) => setProjectsText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium space-y-1">
            <span>Experience / Internships</span>
            <textarea
              rows={3}
              value={expText}
              onChange={(e) => setExpText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <label className="block text-xs font-medium space-y-1">
            <span>Certifications</span>
            <input
              value={certsText}
              onChange={(e) => setCertsText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium space-y-1">
            <span>Career Interests</span>
            <input
              value={interestsText}
              onChange={(e) => setInterestsText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium space-y-1">
            <span>Learning Preferences</span>
            <input
              value={prefsText}
              onChange={(e) => setPrefsText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </label>
        </div>

        <label className="block text-xs font-medium space-y-1">
          <span>Free-Text Narrative / Resume Excerpt (optional — CareerLM parses claims & explicit gaps)</span>
          <textarea
            rows={3}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="e.g., Built a FastAPI service in Python; no experience with Kubernetes..."
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
        </label>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-semibold transition"
        >
          {loading ? 'Analyzing with CareerLM...' : 'Create & Run AI Profile Analysis'}
        </button>
      </form>
    </div>
  );
};

interface AnalysisProps {
  analysis: ProfileAnalyzeResponse | null;
  activeStudentId: string;
  lastUploadedMeta?: { filename: string; charCount: number; preview: string } | null;
  onUploadResume: (file: File, attachToActive: boolean) => Promise<void>;
  onRunParseOnly: (rawText: string) => Promise<void>;
  onReanalyzeActive: () => Promise<void>;
  loading: boolean;
}

export const AnalysisView: React.FC<AnalysisProps> = ({
  analysis,
  activeStudentId,
  lastUploadedMeta,
  onUploadResume,
  onRunParseOnly,
  onReanalyzeActive,
  loading,
}) => {
  const [quickText, setQuickText] = useState(
    'Built a PyTorch image classifier and FastAPI API. Completed AWS Cloud Practitioner. Never used Terraform.'
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <FileText className="w-6 h-6 text-indigo-500" /> AI Profile Analysis (CareerLM)
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Evidence extraction, alias normalization, ambiguity flags, and verification status separation.
          </p>
        </div>
        <button
          onClick={onReanalyzeActive}
          disabled={loading}
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
        >
          Re-Analyze Active Student
        </button>
      </div>

      <ResumeUploadCard
        activeStudentId={activeStudentId}
        loading={loading}
        lastUploadedMeta={lastUploadedMeta}
        onUploadResume={onUploadResume}
      />

      {analysis && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              {analysis.analysis_summary}
            </div>
            <span className="px-2.5 py-1 rounded-full text-xs font-mono bg-indigo-500/15 text-indigo-500">
              provider: {analysis.provider_used}
            </span>
          </div>

          {analysis.ambiguities.length > 0 && (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3.5 space-y-1">
              <div className="text-xs font-semibold text-amber-700 dark:text-amber-300 flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" /> Ambiguities & Verification Notes
              </div>
              <ul className="list-disc pl-5 text-xs space-y-0.5 text-amber-800 dark:text-amber-200">
                {analysis.ambiguities.map((a, idx) => (
                  <li key={idx}>{a}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <th className="py-2 pr-3">Canonical Skill</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Confidence</th>
                  <th className="py-2">Grounded Evidence Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {analysis.career_twin.skills.map((sk) => (
                  <tr key={sk.canonical_skill}>
                    <td className="py-2.5 pr-3 font-semibold">{sk.canonical_skill}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge status={sk.evidence_status} hypothetical={sk.is_hypothetical} />
                    </td>
                    <td className="py-2.5 pr-3 capitalize">{sk.evidence_source.replace('_', ' ')}</td>
                    <td className="py-2.5 pr-3 font-mono">{(sk.extraction_confidence * 100).toFixed(0)}%</td>
                    <td className="py-2.5 text-slate-600 dark:text-slate-300">{sk.evidence_description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h2 className="font-semibold text-sm">Scratchpad: Parse Any Free-Text Bio (Non-Persistent Test)</h2>
        <textarea
          rows={3}
          value={quickText}
          onChange={(e) => setQuickText(e.target.value)}
          className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <button
          onClick={() => onRunParseOnly(quickText)}
          disabled={loading}
          className="px-4 py-2 rounded-lg border border-indigo-500/50 text-indigo-600 dark:text-indigo-300 hover:bg-indigo-500/10 text-xs font-semibold"
        >
          Parse Raw Text with /profile/parse
        </button>
      </div>
    </div>
  );
};
