import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  Cpu,
  FileText,
  FileUp,
  MessageSquare,
  Search,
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
  topRoleTitle?: string;
  onSelectStudent: (id: string) => void;
  onNavigate: (tab: NavTab) => void;
  onAskAssistant: (prompt?: string) => void;
}

export const LandingView: React.FC<LandingProps> = ({
  health,
  students,
  activeStudentId,
  activeTwin,
  topCompatibility,
  topRoleTitle,
  onSelectStudent,
  onNavigate,
  onAskAssistant,
}) => {
  const [heroQuestion, setHeroQuestion] = useState('');
  const [studentFilter, setStudentFilter] = useState('');

  const filteredStudents = useMemo(() => {
    const q = studentFilter.trim().toLowerCase();
    if (!q) return students;
    return students.filter(
      (s) =>
        s.student_id.toLowerCase().includes(q) ||
        (s.education || '').toLowerCase().includes(q) ||
        (s.academic_year || '').toLowerCase().includes(q) ||
        s.career_interests.some((c) => c.toLowerCase().includes(q))
    );
  }, [students, studentFilter]);

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-indigo-500/25 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-6 sm:p-8 shadow-2xl grid grid-cols-1 lg:grid-cols-5 gap-6 items-center">
        <div className="lg:col-span-3 space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border border-indigo-500/30">
            <Sparkles className="w-3.5 h-3.5" />
            {health?.finetuned_active
              ? 'Fine-Tuned Open-Source CareerLM Active'
              : '3D Evidence-Grounded Career Intelligence'}
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
            CareerOS — Turn Student Evidence Into Clear Career Pathways
          </h1>
          <p className="text-slate-600 dark:text-slate-300 text-base leading-relaxed">
            Upload a resume or describe your experience in plain English. CareerLM builds your interactive{' '}
            <strong>3D Career Twin</strong>, separates verified strengths from unverified claims and unknowns, and
            guides you with personalized roadmaps and natural AI advice.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              onAskAssistant(heroQuestion.trim() || undefined);
              setHeroQuestion('');
            }}
            className="flex flex-col sm:flex-row gap-2 pt-1"
          >
            <div className="relative flex-1">
              <Bot className="w-4 h-4 text-indigo-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={heroQuestion}
                onChange={(e) => setHeroQuestion(e.target.value)}
                placeholder={
                  topRoleTitle
                    ? `Ask CareerLM: "Why am I matched with ${topRoleTitle}?"`
                    : 'Ask CareerLM anything about your skills, roles, or study plan...'
                }
                aria-label="Hero Ask CareerLM"
                className="w-full rounded-xl border border-indigo-400/40 bg-white/85 dark:bg-slate-950/75 pl-9 pr-3 py-2.5 text-sm focus:outline-none focus:border-indigo-500"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold shadow-lg shadow-indigo-500/25 transition shrink-0"
            >
              <MessageSquare className="w-4 h-4" /> Ask AI Advisor
            </button>
          </form>

          <div className="flex flex-wrap gap-2.5 pt-1">
            <button
              onClick={() => onNavigate('onboarding')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 hover:opacity-90 text-xs font-semibold transition"
            >
              Add Your Resume / Story <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onNavigate('dashboard')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold transition"
            >
              Open Career Dashboard
            </button>
            <button
              onClick={() => onNavigate('graph')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-indigo-400/40 bg-indigo-500/10 hover:bg-indigo-500/20 text-xs font-semibold transition"
            >
              Explore 3D Skill Graph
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

      <section className="grid grid-cols-1 md:grid-cols-4 gap-3">
        {[
          {
            step: '1. Share Profile',
            desc: 'Upload a resume or describe projects in plain English.',
            tab: 'onboarding' as NavTab,
          },
          {
            step: '2. Explore Matches',
            desc: 'See how verified skills align with 26 engineering roles.',
            tab: 'recommendations' as NavTab,
          },
          {
            step: '3. Follow Roadmap',
            desc: 'Step-by-step free/curated courses ordered by prerequisites.',
            tab: 'roadmap' as NavTab,
          },
          {
            step: '4. Verify & Prep',
            desc: 'Take quick skill checks and review tailored interview topics.',
            tab: 'interview' as NavTab,
          },
        ].map((g) => (
          <button
            key={g.step}
            onClick={() => onNavigate(g.tab)}
            className="text-left rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white/75 dark:bg-slate-900/70 backdrop-blur-md p-4 hover:border-indigo-400 transition group"
          >
            <div className="text-xs font-bold text-indigo-500 flex items-center justify-between">
              {g.step}
              <ArrowRight className="w-3.5 h-3.5 opacity-60 group-hover:translate-x-0.5 transition" />
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5 leading-relaxed">{g.desc}</p>
          </button>
        ))}
      </section>

      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-4">
          <div className="text-xs text-slate-500">Student Profiles</div>
          <div className="text-2xl font-bold mt-1">{health?.datasets.students ?? students.length}</div>
          <div className="text-xs text-slate-500 mt-1">Sample + uploaded resumes</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-4">
          <div className="text-xs text-slate-500">Target Job Roles</div>
          <div className="text-2xl font-bold mt-1">{health?.datasets.roles ?? 26}</div>
          <div className="text-xs text-slate-500 mt-1">Across 11 tech domains</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-4">
          <div className="text-xs text-slate-500">Verified Learning Resources</div>
          <div className="text-2xl font-bold mt-1">{health?.datasets.resources ?? 136}</div>
          <div className="text-xs text-slate-500 mt-1">Curated courses & docs</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-4">
          <div className="text-xs text-slate-500">AI Advisor Engine</div>
          <div className="text-sm font-bold mt-1 flex items-center gap-1.5">
            <Cpu className="w-4 h-4 text-emerald-500" />
            {health?.finetuned_active
              ? 'Fine-Tuned CareerLM'
              : health?.llm_provider === 'openai_compatible'
              ? 'Local LLM Server'
              : health?.llm_provider ?? 'Connecting...'}
          </div>
          <div className="text-xs text-slate-500 mt-1 truncate">{health?.llm_model ?? ''}</div>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold text-base">Switch Active Student Profile</h2>
            <p className="text-xs text-slate-500">Currently viewing: {activeStudentId}</p>
          </div>
          <div className="relative w-full sm:w-64">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={studentFilter}
              onChange={(e) => setStudentFilter(e.target.value)}
              placeholder="Filter by ID, degree, year..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent pl-8 pr-3 py-1.5 text-xs"
            />
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 max-h-80 overflow-y-auto pr-1">
          {filteredStudents.map((s) => (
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
  onAnalyzeNaturalText: (rawText: string, education: string, academicYear: string) => Promise<void>;
  activeStudentId: string;
  lastUploadedMeta?: { filename: string; charCount: number; preview: string } | null;
  onUploadResume: (file: File, attachToActive: boolean) => Promise<void>;
}

const NATURAL_EXAMPLES = [
  {
    label: 'Backend & Cloud Builder',
    education: 'B.Tech Computer Science',
    year: '3rd year',
    story:
      'I built a FastAPI microservice with PostgreSQL and Docker for my capstone project. I completed an AWS Cloud Practitioner course and know Python and Git well, though I have no experience with Kubernetes or Terraform yet.',
  },
  {
    label: 'AI / Computer Vision Student',
    education: 'B.Tech Artificial Intelligence',
    year: '4th year',
    story:
      'Developed an object detection pipeline using PyTorch and OpenCV during my summer internship. Comfortable with Python, Pandas, and SQL. Never used MLOps tools like Kubeflow.',
  },
  {
    label: '1st-Year Explorer (Sparse)',
    education: 'B.Sc Computer Science',
    year: '1st year',
    story:
      '1st year student learning Python and HTML/CSS basics. Listed Docker as an interest, no hands-on experience with cloud or Kubernetes yet.',
  },
];

export const OnboardingView: React.FC<OnboardingProps> = ({
  currentProfile,
  loading,
  onAnalyzeNewProfile,
  onAnalyzeNaturalText,
  activeStudentId,
  lastUploadedMeta,
  onUploadResume,
}) => {
  const [entryMode, setEntryMode] = useState<'natural' | 'resume' | 'structured'>('natural');

  // Natural AI mode
  const [storyText, setStoryText] = useState(
    'I am a 3rd year Computer Science student. Built a FastAPI backend with PostgreSQL and React, used Git and Docker in coursework, and have no experience with Kubernetes yet.'
  );
  const [quickEdu, setQuickEdu] = useState('B.Tech Computer Science');
  const [quickYear, setQuickYear] = useState('3rd year');

  // Structured mode
  const [education, setEducation] = useState(currentProfile?.education || 'B.Tech Computer Science');
  const [academicYear, setAcademicYear] = useState(currentProfile?.academic_year || '2nd year');
  const [degree, setDegree] = useState(currentProfile?.degree || 'Bachelor of Technology');
  const [skillChips, setSkillChips] = useState<string[]>(currentProfile?.skills || ['Python', 'Git', 'SQL']);
  const [skillDraft, setSkillDraft] = useState('');
  const [projectsText, setProjectsText] = useState(
    currentProfile?.projects.join('\n') || 'REST API Task Tracker — Built a FastAPI backend with SQLite'
  );
  const [certsText, setCertsText] = useState(currentProfile?.certifications.join('\n') || '');
  const [expText, setExpText] = useState(currentProfile?.experience.join('\n') || '');
  const [interestsText, setInterestsText] = useState(
    currentProfile?.career_interests.join(', ') || 'Backend Development, Cloud Engineering'
  );
  const [prefsText, setPrefsText] = useState(
    currentProfile?.learning_preferences.join(', ') || 'Hands-on labs, 8 hours/week'
  );
  const [rawText, setRawText] = useState('');

  const splitMulti = (s: string) =>
    s
      .split(/\||\n|,/)
      .map((x) => x.trim())
      .filter(Boolean);

  const splitLines = (s: string) =>
    s
      .split(/\||\n/)
      .map((x) => x.trim())
      .filter(Boolean);

  const addSkillChip = () => {
    const clean = skillDraft.trim();
    if (!clean) return;
    if (!skillChips.some((c) => c.toLowerCase() === clean.toLowerCase())) {
      setSkillChips([...skillChips, clean]);
    }
    setSkillDraft('');
  };

  const loadSparsePreset = () => {
    setEducation('B.Sc Computer Science');
    setAcademicYear('1st year');
    setDegree('Bachelor of Science');
    setSkillChips(['Python']);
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
    setSkillChips(['Machine Learning', 'PyTorch', 'Deep Learning', 'Kubernetes']);
    setProjectsText('');
    setCertsText('AWS Solutions Architect — In progress');
    setExpText('');
    setInterestsText('AI/ML');
    setRawText('I am an expert in AI and ML, though I have no experience with Docker or Terraform.');
  };

  const handleStructuredSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onAnalyzeNewProfile({
      education,
      academic_year: academicYear,
      degree,
      skills: skillChips,
      projects: splitLines(projectsText),
      certifications: splitLines(certsText),
      experience: splitLines(expText),
      career_interests: splitMulti(interestsText),
      learning_preferences: splitMulti(prefsText),
      raw_text: rawText,
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <UserPlus className="w-6 h-6 text-indigo-500" /> Student Onboarding &amp; Profile Entry
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Choose the easiest way for you — tell CareerLM about yourself in plain English, upload your resume, or fill out
          guided fields.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <button
          type="button"
          onClick={() => setEntryMode('natural')}
          className={`text-left rounded-2xl border p-4 transition ${
            entryMode === 'natural'
              ? 'border-indigo-500 bg-indigo-500/10 shadow-md'
              : 'border-slate-200 dark:border-slate-800 bg-white/75 dark:bg-slate-900/70 hover:border-indigo-400'
          }`}
        >
          <div className="flex items-center gap-2 font-bold text-sm">
            <MessageSquare className="w-4 h-4 text-indigo-500" /> Describe in Plain English
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Fastest way: type your background naturally and let CareerLM extract your skills &amp; gaps.
          </p>
        </button>

        <button
          type="button"
          onClick={() => setEntryMode('resume')}
          className={`text-left rounded-2xl border p-4 transition ${
            entryMode === 'resume'
              ? 'border-indigo-500 bg-indigo-500/10 shadow-md'
              : 'border-slate-200 dark:border-slate-800 bg-white/75 dark:bg-slate-900/70 hover:border-indigo-400'
          }`}
        >
          <div className="flex items-center gap-2 font-bold text-sm">
            <FileUp className="w-4 h-4 text-indigo-500" /> Upload Resume File
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Drop a PDF, DOCX, TXT, or Markdown resume for automatic reading.
          </p>
        </button>

        <button
          type="button"
          onClick={() => setEntryMode('structured')}
          className={`text-left rounded-2xl border p-4 transition ${
            entryMode === 'structured'
              ? 'border-indigo-500 bg-indigo-500/10 shadow-md'
              : 'border-slate-200 dark:border-slate-800 bg-white/75 dark:bg-slate-900/70 hover:border-indigo-400'
          }`}
        >
          <div className="flex items-center gap-2 font-bold text-sm">
            <FileText className="w-4 h-4 text-indigo-500" /> Detailed Skill Builder
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Add individual skill chips, projects, and certifications manually.
          </p>
        </button>
      </div>

      {entryMode === 'natural' && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void onAnalyzeNaturalText(storyText, quickEdu, quickYear);
          }}
          className="rounded-2xl border border-indigo-500/30 bg-white/85 dark:bg-slate-900/80 backdrop-blur-xl p-6 space-y-4 shadow-xl"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-bold text-base flex items-center gap-2">
                <Bot className="w-5 h-5 text-indigo-500" /> Tell CareerLM About Your Experience
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Mention projects you built, classes or certifications you finished, skills you just listed, and anything
                you haven&apos;t learned yet.
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {NATURAL_EXAMPLES.map((ex) => (
                <button
                  key={ex.label}
                  type="button"
                  onClick={() => {
                    setQuickEdu(ex.education);
                    setQuickYear(ex.year);
                    setStoryText(ex.story);
                  }}
                  className="px-2.5 py-1 rounded-full text-[11px] font-medium border border-indigo-500/30 bg-indigo-500/5 hover:bg-indigo-500/15 text-indigo-600 dark:text-indigo-300"
                >
                  Try: {ex.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-xs font-medium space-y-1">
              <span>Major / Degree (optional)</span>
              <input
                value={quickEdu}
                onChange={(e) => setQuickEdu(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </label>
            <label className="block text-xs font-medium space-y-1">
              <span>Current Year (optional)</span>
              <input
                value={quickYear}
                onChange={(e) => setQuickYear(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </label>
          </div>

          <label className="block text-xs font-medium space-y-1">
            <span>Your Background in Your Own Words</span>
            <textarea
              rows={5}
              value={storyText}
              onChange={(e) => setStoryText(e.target.value)}
              placeholder="e.g., I'm a 3rd year CS student. Built an e-commerce app with React and Node.js. Completed an AWS course. No experience with Kubernetes yet..."
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent px-3.5 py-2.5 text-sm leading-relaxed"
            />
          </label>

          <button
            type="submit"
            disabled={loading || !storyText.trim()}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-semibold shadow-lg shadow-indigo-500/20 transition"
          >
            <Sparkles className="w-4 h-4" />
            {loading ? 'CareerLM is reading your profile...' : 'Build My Career Twin with AI'}
          </button>
        </form>
      )}

      {entryMode === 'resume' && (
        <ResumeUploadCard
          activeStudentId={activeStudentId}
          loading={loading}
          lastUploadedMeta={lastUploadedMeta}
          onUploadResume={onUploadResume}
        />
      )}

      {entryMode === 'structured' && (
        <form
          onSubmit={handleStructuredSubmit}
          className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-6 space-y-4 shadow-xl"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-sm font-semibold">Structured Profile Editor</div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={loadSparsePreset}
                className="px-3 py-1 rounded-lg text-xs font-medium border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                Example: Beginner Student
              </button>
              <button
                type="button"
                onClick={loadAmbiguousPreset}
                className="px-3 py-1 rounded-lg text-xs font-medium border border-amber-400/50 text-amber-600 dark:text-amber-300 hover:bg-amber-500/10"
              >
                Example: Unverified / In-Progress Claims
              </button>
            </div>
          </div>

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

          <div className="space-y-2">
            <span className="block text-xs font-medium">Skills</span>
            <div className="flex flex-wrap gap-1.5">
              {skillChips.map((chip) => (
                <span
                  key={chip}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 border border-indigo-500/30 text-xs font-medium"
                >
                  {chip}
                  <button
                    type="button"
                    onClick={() => setSkillChips(skillChips.filter((c) => c !== chip))}
                    className="hover:text-rose-500 font-bold"
                    aria-label={`Remove ${chip}`}
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <input
                value={skillDraft}
                onChange={(e) => setSkillDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addSkillChip();
                  }
                }}
                placeholder="Type a skill (e.g., Docker, PyTorch) and press Add..."
                className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-sm"
              />
              <button
                type="button"
                onClick={addSkillChip}
                className="px-3.5 py-1.5 rounded-lg border border-indigo-500 text-indigo-500 text-xs font-semibold hover:bg-indigo-500/10"
              >
                + Add Skill
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <label className="block text-xs font-medium space-y-1">
              <span>Projects (one per line)</span>
              <textarea
                rows={3}
                value={projectsText}
                onChange={(e) => setProjectsText(e.target.value)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </label>
            <label className="block text-xs font-medium space-y-1">
              <span>Experience / Internships (one per line)</span>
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
                placeholder="e.g., AWS Cloud Practitioner"
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </label>
            <label className="block text-xs font-medium space-y-1">
              <span>Career Interests (comma separated)</span>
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
            <span>Extra Context or Explicit Gaps (optional)</span>
            <textarea
              rows={2}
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
      )}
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
  onAskAssistant: (prompt?: string) => void;
  loading: boolean;
}

export const AnalysisView: React.FC<AnalysisProps> = ({
  analysis,
  activeStudentId,
  lastUploadedMeta,
  onUploadResume,
  onRunParseOnly,
  onReanalyzeActive,
  onAskAssistant,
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
            See how CareerLM turns your projects, resume, and statements into verified skill evidence vs. explicit gaps.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => onAskAssistant('Explain my extracted skills and any ambiguities in plain language.')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-indigo-400/50 bg-indigo-500/10 hover:bg-indigo-500/20 text-xs font-semibold"
          >
            <Bot className="w-3.5 h-3.5 text-indigo-500" /> Ask CareerLM About Results
          </button>
          <button
            onClick={onReanalyzeActive}
            disabled={loading}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
          >
            Re-Analyze {activeStudentId}
          </button>
        </div>
      </div>

      <ResumeUploadCard
        activeStudentId={activeStudentId}
        loading={loading}
        lastUploadedMeta={lastUploadedMeta}
        onUploadResume={onUploadResume}
      />

      {analysis && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              {analysis.analysis_summary}
            </div>
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-indigo-500/15 text-indigo-600 dark:text-indigo-300">
              AI Engine: {analysis.provider_used === 'finetuned_local' ? 'Fine-Tuned CareerLM' : analysis.provider_used}
            </span>
          </div>

          {analysis.ambiguities.length > 0 && (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3.5 space-y-1">
              <div className="text-xs font-semibold text-amber-700 dark:text-amber-300 flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" /> Notes &amp; Items Needing Proof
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
                  <th className="py-2 pr-3">Skill</th>
                  <th className="py-2 pr-3">Evidence Status</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Confidence</th>
                  <th className="py-2">Why CareerLM Marked This</th>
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

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/80 p-5 space-y-3">
        <h2 className="font-semibold text-sm">Try AI Skill Extraction (Preview Without Saving)</h2>
        <p className="text-xs text-slate-500">
          Paste any sentence from a resume or bio to preview how CareerLM distinguishes verified projects from
          self-reported claims and gaps.
        </p>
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
          Preview AI Extraction
        </button>
      </div>
    </div>
  );
};
