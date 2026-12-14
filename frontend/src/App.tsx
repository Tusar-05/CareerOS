import React, { useCallback, useEffect, useState } from 'react';
import {
  Award,
  BookOpen,
  Bot,
  Compass,
  FileText,
  FlaskConical,
  GitBranch,
  Home,
  LayoutDashboard,
  Layers,
  ClipboardCheck,
  Moon,
  Sparkles,
  Sun,
  UserCheck,
  UserPlus,
  X,
} from 'lucide-react';
import { api } from './api/client';
import type {
  AssessmentEvaluateResponse,
  AssessmentGenerateResponse,
  CareerGapsResponse,
  CareerRoadmapResponse,
  CareerTwinDetailResponse,
  HealthResponse,
  InterviewReadinessSummary,
  JobRole,
  ProfileAnalyzeResponse,
  RoleMatchResult,
  SkillStatus,
  StudentProfile,
  StudentSummary,
  WhatIfSimulateResponse,
} from './types/api';
import { AnalysisView, LandingView, type NavTab, OnboardingView } from './views/LandingAndOnboarding';
import {
  DashboardView,
  GapsView,
  GraphView,
  RecommendationsView,
  RoadmapView,
} from './views/IntelligenceAndCareer';
import {
  AssessmentView,
  CareerTwinView,
  InterviewReadinessView,
  WhatIfView,
} from './views/TwinSimulatorAssessment';
import { Scene3DBackground } from './components/three/Scene3DBackground';
import { CareerAssistantDrawer } from './components/CareerAssistantDrawer';

const NAV_GROUPS: Array<{
  title: string;
  items: Array<{ id: NavTab; label: string; icon: React.ReactNode }>;
}> = [
  {
    title: 'Start Here',
    items: [
      { id: 'landing', label: 'Overview', icon: <Home className="w-4 h-4" /> },
      { id: 'onboarding', label: 'Onboarding', icon: <UserPlus className="w-4 h-4" /> },
      { id: 'analysis', label: 'AI Analysis', icon: <FileText className="w-4 h-4" /> },
    ],
  },
  {
    title: 'Explore Fit',
    items: [
      { id: 'dashboard', label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
      { id: 'recommendations', label: 'Recommendations', icon: <Compass className="w-4 h-4" /> },
      { id: 'graph', label: 'Evidence Graph', icon: <GitBranch className="w-4 h-4" /> },
    ],
  },
  {
    title: 'Grow Skills',
    items: [
      { id: 'gaps', label: 'Skill Gaps', icon: <Layers className="w-4 h-4" /> },
      { id: 'roadmap', label: 'Roadmap', icon: <BookOpen className="w-4 h-4" /> },
      { id: 'whatif', label: 'What-If', icon: <FlaskConical className="w-4 h-4" /> },
    ],
  },
  {
    title: 'Prove Readiness',
    items: [
      { id: 'twin', label: 'Career Twin', icon: <UserCheck className="w-4 h-4" /> },
      { id: 'assessment', label: 'Assessment', icon: <ClipboardCheck className="w-4 h-4" /> },
      { id: 'interview', label: 'Interview Prep', icon: <Award className="w-4 h-4" /> },
    ],
  },
];

export default function App() {
  const [dark, setDark] = useState(true);
  const [tab, setTab] = useState<NavTab>('landing');
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [students, setStudents] = useState<StudentSummary[]>([]);
  const [roles, setRoles] = useState<JobRole[]>([]);
  const [activeStudentId, setActiveStudentId] = useState('S001');
  const [activeProfile, setActiveProfile] = useState<StudentProfile | null>(null);
  const [twinDetail, setTwinDetail] = useState<CareerTwinDetailResponse | null>(null);
  const [analysis, setAnalysis] = useState<ProfileAnalyzeResponse | null>(null);
  const [matches, setMatches] = useState<RoleMatchResult[]>([]);
  const [disclaimer, setDisclaimer] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [selectedRoleId, setSelectedRoleId] = useState('fullstack-developer');
  const [gaps, setGaps] = useState<CareerGapsResponse | null>(null);
  const [roadmap, setRoadmap] = useState<CareerRoadmapResponse | null>(null);
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [simulation, setSimulation] = useState<WhatIfSimulateResponse | null>(null);
  const [assessmentGen, setAssessmentGen] = useState<AssessmentGenerateResponse | null>(null);
  const [assessmentEval, setAssessmentEval] = useState<AssessmentEvaluateResponse | null>(null);
  const [readiness, setReadiness] = useState<InterviewReadinessSummary | null>(null);
  const [lastUploadedMeta, setLastUploadedMeta] = useState<{
    filename: string;
    charCount: number;
    preview: string;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const openAssistant = (prompt?: string) => {
    if (prompt) setPendingPrompt(prompt);
    setAssistantOpen(true);
  };

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  const loadBootstrap = useCallback(async () => {
    try {
      const [h, sResp, rResp] = await Promise.all([api.health(), api.listStudents(), api.listRoles()]);
      setHealth(h);
      setStudents(sResp.students);
      setRoles(rResp.roles);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to connect to CareerOS API');
    }
  }, []);

  useEffect(() => {
    void loadBootstrap();
  }, [loadBootstrap]);

  const loadStudentContext = useCallback(
    async (sid: string, cat: string) => {
      setLoading(true);
      setError(null);
      try {
        const [prof, twinResp, matchResp] = await Promise.all([
          api.getStudent(sid),
          api.getCareerTwin(sid),
          api.careerMatches(sid, 26, cat),
        ]);
        setActiveProfile(prof);
        setTwinDetail(twinResp);
        setMatches(matchResp.matches);
        setDisclaimer(matchResp.disclaimer);
        setSimulation(null);
        setAssessmentGen(null);
        setAssessmentEval(null);
        if (matchResp.matches.length > 0 && !matchResp.matches.some((m) => m.role_id === selectedRoleId)) {
          setSelectedRoleId(matchResp.matches[0].role_id);
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to load student data');
      } finally {
        setLoading(false);
      }
    },
    [selectedRoleId]
  );

  useEffect(() => {
    void loadStudentContext(activeStudentId, selectedCategory);
  }, [activeStudentId, selectedCategory, loadStudentContext]);

  useEffect(() => {
    if (!activeStudentId || !selectedRoleId) return;
    let cancelled = false;
    Promise.all([
      api.careerGaps(activeStudentId, selectedRoleId),
      api.careerRoadmap(activeStudentId, selectedRoleId, weeklyHours),
      api.interviewReadiness(activeStudentId, selectedRoleId),
    ])
      .then(([g, rm, ir]) => {
        if (!cancelled) {
          setGaps(g);
          setRoadmap(rm);
          setReadiness(ir);
        }
      })
      .catch(() => {
        /* Handled gracefully on individual views */
      });
    return () => {
      cancelled = true;
    };
  }, [activeStudentId, selectedRoleId, weeklyHours, twinDetail?.career_twin.updated_at]);

  const categories = ['All', ...Array.from(new Set(roles.map((r) => r.career_category)))];

  const handleAnalyzeNewProfile = async (payload: {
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
  }) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeProfile({ profile: payload, persist_twin: true });
      setAnalysis(res);
      await loadBootstrap();
      setActiveStudentId(res.student_id);
      setTab('analysis');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Profile analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeNaturalText = async (
    rawText: string,
    education: string,
    academicYear: string
  ) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeProfile({
        raw_text: rawText,
        profile: {
          education,
          academic_year: academicYear,
          degree: education,
          skills: [],
          projects: [],
          certifications: [],
          experience: [],
          career_interests: [],
          learning_preferences: [],
          raw_text: rawText,
        },
        persist_twin: true,
      });
      setAnalysis(res);
      await loadBootstrap();
      setActiveStudentId(res.student_id);
      setTab('analysis');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'AI profile analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const handleReanalyzeActive = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeProfile({ student_id: activeStudentId, persist_twin: true });
      setAnalysis(res);
      await loadStudentContext(activeStudentId, selectedCategory);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const handleParseOnly = async (rawText: string) => {
    setLoading(true);
    setError(null);
    try {
      const parsed = await api.parseProfile({ raw_text: rawText });
      if (twinDetail) {
        setAnalysis({
          student_id: 'SCRATCHPAD',
          career_twin: {
            ...twinDetail.career_twin,
            student_id: 'SCRATCHPAD',
            skills: parsed.extracted_skills,
            ambiguities: parsed.ambiguities,
          },
          analysis_summary: `Scratchpad parsed ${parsed.extracted_skills.length} skill(s) without modifying DB.`,
          ambiguities: parsed.ambiguities,
          provider_used: parsed.provider_used,
        });
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Parse failed');
    } finally {
      setLoading(false);
    }
  };

  const handleUploadResume = async (file: File, attachToActive: boolean) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.uploadResume(
        file,
        attachToActive ? activeStudentId : undefined,
        true
      );
      setLastUploadedMeta({
        filename: res.filename,
        charCount: res.extracted_char_count,
        preview: res.extracted_text_preview,
      });
      setAnalysis({
        student_id: res.student_id,
        career_twin: res.career_twin,
        analysis_summary: res.analysis_summary,
        ambiguities: res.ambiguities,
        provider_used: res.provider_used,
      });
      await loadBootstrap();
      setActiveStudentId(res.student_id);
      await loadStudentContext(res.student_id, selectedCategory);
      setTab('analysis');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Resume upload failed');
    } finally {
      setLoading(false);
    }
  };

  const handleSimulate = async (
    hypothetical_skills: Array<{ skill: string; simulated_status: SkillStatus }>,
    roleId?: string
  ) => {
    setLoading(true);
    setError(null);
    try {
      const sim = await api.simulateWhatIf(activeStudentId, hypothetical_skills, roleId);
      setSimulation(sim);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Simulation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateAssessment = async (skills: string[]) => {
    setLoading(true);
    setError(null);
    try {
      const gen = await api.generateAssessment(activeStudentId, skills, selectedRoleId);
      setAssessmentGen(gen);
      setAssessmentEval(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to generate assessment');
    } finally {
      setLoading(false);
    }
  };

  const handleEvaluateAssessment = async (
    responses: Array<{ question_id: string; skill: string; answer: string }>
  ) => {
    if (!assessmentGen) return;
    setLoading(true);
    setError(null);
    try {
      const ev = await api.evaluateAssessment(assessmentGen.assessment_id, activeStudentId, responses);
      setAssessmentEval(ev);
      await loadStudentContext(activeStudentId, selectedCategory);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Evaluation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 overflow-x-hidden">
      <Scene3DBackground dark={dark} />
      <header className="sticky top-0 z-20 border-b border-slate-200/80 dark:border-slate-800/80 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between gap-4">
          <button onClick={() => setTab('landing')} className="font-bold text-lg tracking-tight flex items-center gap-2">
            <span className="w-7 h-7 rounded-lg bg-indigo-600 text-white inline-flex items-center justify-center text-xs font-extrabold shadow-lg shadow-indigo-500/30">
              C
            </span>
            CareerOS <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-400">3D</span>
          </button>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => openAssistant()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-md shadow-indigo-500/25 transition"
            >
              <Bot className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Ask CareerLM</span>
              {health?.finetuned_active && (
                <span className="w-2 h-2 rounded-full bg-emerald-400" title="Fine-tuned local LLM active" />
              )}
            </button>
            <select
              aria-label="Active Student"
              value={activeStudentId}
              onChange={(e) => setActiveStudentId(e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-white/85 dark:bg-slate-900/85 px-2.5 py-1.5 text-xs font-medium max-w-[190px]"
            >
              {students.map((s) => (
                <option key={s.student_id} value={s.student_id}>
                  {s.student_id} — {s.education || 'Sparse'}
                </option>
              ))}
            </select>
            <button
              aria-label="Toggle Theme"
              onClick={() => setDark(!dark)}
              className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </header>

      <div className="relative z-10 max-w-7xl w-full mx-auto px-4 py-6 flex flex-col lg:flex-row gap-6 flex-1">
        <aside className="lg:w-60 shrink-0">
          <nav
            aria-label="Primary Workflows"
            className="flex lg:flex-col gap-3 overflow-x-auto pb-2 lg:pb-0 rounded-2xl lg:p-3 lg:border lg:border-slate-200/70 lg:dark:border-slate-800/70 lg:bg-white/65 lg:dark:bg-slate-900/60 lg:backdrop-blur-xl"
          >
            {NAV_GROUPS.map((grp) => (
              <div key={grp.title} className="flex lg:flex-col gap-1 shrink-0">
                <div className="hidden lg:block px-2.5 pt-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  {grp.title}
                </div>
                {grp.items.map((item) => (
                  <button
                    key={item.id}
                    onClick={() => setTab(item.id)}
                    className={`inline-flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                      tab === item.id
                        ? 'bg-indigo-600 text-white shadow-md shadow-indigo-500/25'
                        : 'text-slate-600 dark:text-slate-300 hover:bg-slate-200/60 dark:hover:bg-slate-800/70'
                    }`}
                  >
                    {item.icon}
                    {item.label}
                  </button>
                ))}
              </div>
            ))}
          </nav>
        </aside>

        <main className="flex-1 min-w-0">
          {error && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-600 dark:text-rose-300 flex items-center justify-between gap-2">
              <span>{error}</span>
              <button type="button" onClick={() => setError(null)} aria-label="Dismiss error">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {tab === 'landing' && (
            <LandingView
              health={health}
              students={students}
              activeStudentId={activeStudentId}
              activeTwin={twinDetail?.career_twin || null}
              topCompatibility={matches[0]?.compatibility_score}
              topRoleTitle={matches[0]?.role_title}
              onSelectStudent={setActiveStudentId}
              onNavigate={setTab}
              onAskAssistant={openAssistant}
            />
          )}
          {tab === 'onboarding' && (
            <OnboardingView
              currentProfile={activeProfile}
              loading={loading}
              onAnalyzeNewProfile={handleAnalyzeNewProfile}
              onAnalyzeNaturalText={handleAnalyzeNaturalText}
              activeStudentId={activeStudentId}
              lastUploadedMeta={lastUploadedMeta}
              onUploadResume={handleUploadResume}
            />
          )}
          {tab === 'analysis' && (
            <AnalysisView
              analysis={analysis}
              activeStudentId={activeStudentId}
              lastUploadedMeta={lastUploadedMeta}
              onUploadResume={handleUploadResume}
              onRunParseOnly={handleParseOnly}
              onReanalyzeActive={handleReanalyzeActive}
              onAskAssistant={openAssistant}
              loading={loading}
            />
          )}
          {tab === 'dashboard' && (
            <DashboardView
              twin={twinDetail?.career_twin || null}
              matches={matches}
              onNavigate={setTab}
              onSelectRole={setSelectedRoleId}
              onAskAssistant={openAssistant}
            />
          )}
          {tab === 'recommendations' && (
            <RecommendationsView
              matches={matches}
              disclaimer={disclaimer}
              categories={categories}
              selectedCategory={selectedCategory}
              onCategoryChange={setSelectedCategory}
              onInspectRole={(rid, nextTab) => {
                setSelectedRoleId(rid);
                setTab(nextTab);
              }}
              onAskAssistant={openAssistant}
            />
          )}
          {tab === 'graph' && <GraphView graph={twinDetail?.evidence_graph || null} />}
          {tab === 'gaps' && (
            <GapsView
              gaps={gaps}
              roles={roles}
              selectedRoleId={selectedRoleId}
              onSelectRole={setSelectedRoleId}
              onAskAssistant={openAssistant}
            />
          )}
          {tab === 'roadmap' && (
            <RoadmapView
              roadmap={roadmap}
              roles={roles}
              selectedRoleId={selectedRoleId}
              weeklyHours={weeklyHours}
              onSelectRole={setSelectedRoleId}
              onWeeklyHoursChange={setWeeklyHours}
              onAskAssistant={openAssistant}
            />
          )}
          {tab === 'twin' && (
            <CareerTwinView
              twin={twinDetail?.career_twin || null}
              onRefresh={() => void loadStudentContext(activeStudentId, selectedCategory)}
            />
          )}
          {tab === 'whatif' && (
            <WhatIfView
              studentId={activeStudentId}
              roles={roles}
              simulation={simulation}
              loading={loading}
              onSimulate={handleSimulate}
            />
          )}
          {tab === 'assessment' && (
            <AssessmentView
              twin={twinDetail?.career_twin || null}
              generated={assessmentGen}
              evaluated={assessmentEval}
              loading={loading}
              onGenerate={handleGenerateAssessment}
              onEvaluate={handleEvaluateAssessment}
            />
          )}
          {tab === 'interview' && (
            <InterviewReadinessView
              readiness={readiness}
              roles={roles}
              selectedRoleId={selectedRoleId}
              onSelectRole={setSelectedRoleId}
              onAskAssistant={openAssistant}
            />
          )}
        </main>
      </div>

      {!assistantOpen && (
        <button
          type="button"
          onClick={() => openAssistant()}
          aria-label="Open CareerLM AI Chat"
          className="fixed bottom-5 right-5 z-30 inline-flex items-center gap-2 px-4 py-3 rounded-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-2xl shadow-indigo-500/40 transition"
        >
          <Sparkles className="w-4 h-4" /> Chat with CareerLM
        </button>
      )}

      <CareerAssistantDrawer
        open={assistantOpen}
        onClose={() => setAssistantOpen(false)}
        studentId={activeStudentId}
        selectedRoleId={selectedRoleId}
        topMatch={matches[0]}
        health={health}
        pendingPrompt={pendingPrompt}
        onConsumePendingPrompt={() => setPendingPrompt(null)}
        onNavigate={(nextTab, rid) => {
          if (rid) setSelectedRoleId(rid);
          setTab(nextTab);
        }}
        onTwinUpdated={async () => {
          await loadBootstrap();
          await loadStudentContext(activeStudentId, selectedCategory);
        }}
      />
    </div>
  );
}
