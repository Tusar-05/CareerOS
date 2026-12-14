import type {
  AssessmentEvaluateResponse,
  AssessmentGenerateResponse,
  CareerGapsResponse,
  CareerMatchesResponse,
  CareerRoadmapResponse,
  CareerTwinDetailResponse,
  HealthResponse,
  InterviewReadinessSummary,
  JobRole,
  LearningResource,
  ProfileAnalyzeResponse,
  ProfileParseResponse,
  ResumeUploadResponse,
  SkillStatus,
  StudentProfile,
  StudentProfileCreate,
  StudentSummary,
  WhatIfSimulateResponse,
} from '../types/api';

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api/v1';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`API ${res.status}: ${errText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>('/health'),
  listStudents: () => request<{ students: StudentSummary[] }>('/students'),
  getStudent: (id: string) => request<StudentProfile>(`/students/${encodeURIComponent(id)}`),
  createStudent: (payload: StudentProfileCreate) =>
    request<StudentProfile>('/students', { method: 'POST', body: JSON.stringify(payload) }),
  listRoles: (category?: string) =>
    request<{ roles: JobRole[] }>(
      category && category !== 'All' ? `/roles?category=${encodeURIComponent(category)}` : '/roles'
    ),
  listResources: (skill?: string) =>
    request<{ resources: LearningResource[] }>(
      skill ? `/resources?skill=${encodeURIComponent(skill)}` : '/resources'
    ),
  parseProfile: (payload: { student_id?: string; raw_text?: string; profile?: StudentProfileCreate }) =>
    request<ProfileParseResponse>('/profile/parse', { method: 'POST', body: JSON.stringify(payload) }),
  analyzeProfile: (payload: {
    student_id?: string;
    raw_text?: string;
    profile?: StudentProfileCreate;
    persist_twin?: boolean;
  }) => request<ProfileAnalyzeResponse>('/profile/analyze', { method: 'POST', body: JSON.stringify(payload) }),
  uploadResume: async (
    file: File,
    studentId?: string,
    persistTwin = true
  ): Promise<ResumeUploadResponse> => {
    const form = new FormData();
    form.append('file', file);
    if (studentId) form.append('student_id', studentId);
    form.append('persist_twin', String(persistTwin));
    const res = await fetch(`${API_BASE}/profile/upload-resume`, {
      method: 'POST',
      body: form,
    });
    if (!res.ok) {
      const errText = await res.text();
      throw new Error(`API ${res.status}: ${errText}`);
    }
    return res.json() as Promise<ResumeUploadResponse>;
  },
  careerMatches: (student_id: string, top_k = 12, category?: string) =>
    request<CareerMatchesResponse>('/career/matches', {
      method: 'POST',
      body: JSON.stringify({ student_id, top_k, category }),
    }),
  careerGaps: (student_id: string, role_id: string) =>
    request<CareerGapsResponse>('/career/gaps', {
      method: 'POST',
      body: JSON.stringify({ student_id, role_id }),
    }),
  careerRoadmap: (student_id: string, role_id: string, weekly_hours = 10) =>
    request<CareerRoadmapResponse>('/career/roadmap', {
      method: 'POST',
      body: JSON.stringify({ student_id, role_id, weekly_hours }),
    }),
  simulateWhatIf: (
    student_id: string,
    hypothetical_skills: Array<{ skill: string; simulated_status?: SkillStatus }>,
    role_id?: string
  ) =>
    request<WhatIfSimulateResponse>('/career/simulate', {
      method: 'POST',
      body: JSON.stringify({ student_id, role_id, hypothetical_skills }),
    }),
  getCareerTwin: (student_id: string, role_id?: string) =>
    request<CareerTwinDetailResponse>(
      role_id
        ? `/career-twin/${encodeURIComponent(student_id)}?role_id=${encodeURIComponent(role_id)}`
        : `/career-twin/${encodeURIComponent(student_id)}`
    ),
  generateAssessment: (student_id: string, skills: string[], role_id?: string) =>
    request<AssessmentGenerateResponse>('/assessment/generate', {
      method: 'POST',
      body: JSON.stringify({ student_id, skills, role_id }),
    }),
  evaluateAssessment: (
    assessment_id: string,
    student_id: string,
    responses: Array<{ question_id: string; skill: string; answer: string }>
  ) =>
    request<AssessmentEvaluateResponse>('/assessment/evaluate', {
      method: 'POST',
      body: JSON.stringify({ assessment_id, student_id, responses, persist: true }),
    }),
  interviewReadiness: (student_id: string, role_id: string) =>
    request<InterviewReadinessSummary>('/interview/readiness', {
      method: 'POST',
      body: JSON.stringify({ student_id, role_id }),
    }),
  assistantChat: (payload: {
    student_id: string;
    message: string;
    role_id?: string;
    history?: Array<{ role: 'user' | 'assistant'; content: string }>;
    apply_profile_update?: boolean;
  }) =>
    request<import('../types/api').AssistantChatResponse>('/assistant/chat', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};