import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom/vitest';
import App from '../../frontend/src/App';

const MOCK_HEALTH = {
  status: 'ok',
  app_version: '1.0.0',
  contract_version: '0.1',
  db_connected: true,
  llm_provider: 'rule_fallback',
  llm_model: 'careerlm-rule-taxonomy-v1.1',
  finetuned_active: false,
  datasets: { students: 20, roles: 26, resources: 136 },
};

const MOCK_STUDENTS = {
  students: [
    {
      student_id: 'S001',
      education: 'B.Tech Computer Science',
      academic_year: '3rd year',
      degree: 'B.Tech',
      career_interests: ['Software development'],
      skill_count: 6,
      project_count: 2,
    },
  ],
};

const MOCK_ROLES = {
  roles: [
    {
      role_id: 'backend-developer',
      role_title: 'Backend Developer',
      role_description: 'Builds typed APIs',
      required_skills: ['Python', 'FastAPI', 'SQL'],
      preferred_skills: ['Docker'],
      skill_importance: { Python: 1.0, FastAPI: 0.8, SQL: 1.0, Docker: 0.6 },
      experience_expectations: '0-3 years',
      career_category: 'Software Development',
    },
  ],
};

const MOCK_TWIN = {
  career_twin: {
    student_id: 'S001',
    education: 'B.Tech Computer Science',
    academic_year: '3rd year',
    degree: 'B.Tech',
    career_interests: ['Software development'],
    learning_preferences: [],
    skills: [
      {
        canonical_skill: 'Python',
        raw_mentions: ['Python'],
        evidence_status: 'DEMONSTRATED',
        evidence_source: 'project',
        evidence_description: 'Demonstrated in project',
        proficiency_level: 'intermediate',
        extraction_confidence: 0.92,
        verification_status: 'verified',
        is_hypothetical: false,
      },
    ],
    projects: ['Built REST API in Python'],
    certifications: [],
    experience: [],
    ambiguities: [],
    assessment_history: [],
    updated_at: '2026-12-14T10:00:00Z',
  },
  evidence_graph: {
    nodes: [{ id: 'student:S001', label: 'Student S001', type: 'student', metadata: {} }],
    edges: [],
  },
  interview_readiness: null,
};

const MOCK_MATCHES = {
  student_id: 'S001',
  matches: [
    {
      role_id: 'backend-developer',
      role_title: 'Backend Developer',
      career_category: 'Software Development',
      compatibility_score: 95.0,
      evidence_coverage: 35.7,
      confidence_score: 32.8,
      overall_rank_score: 58.3,
      insufficient_evidence_warning: false,
      matched_required: ['Python'],
      matched_preferred: [],
      unverified_or_self_reported: [],
      unknown_skills: ['FastAPI', 'SQL', 'Docker'],
      confirmed_gaps: [],
      score_breakdown: { total_weight: 1.0, known_weight: 0.357, earned_weight: 0.339, per_skill: [] },
      explanation: { summary: 'Backend fit', evidence_points: [], limitations: [], provider_used: 'rule_fallback' },
      limitations: [],
    },
  ],
  disclaimer: 'Compatibility is an evidence-based fit indicator, not a hiring probability or employability guarantee.',
};

describe('CareerOS Frontend App', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        const u = String(url);
        let payload: unknown = {};
        if (u.endsWith('/health')) payload = MOCK_HEALTH;
        else if (u.endsWith('/students')) payload = MOCK_STUDENTS;
        else if (u.includes('/students/S001')) payload = { ...MOCK_STUDENTS.students[0], skills: ['Python'], projects: ['Built API'], certifications: [], experience: [], learning_preferences: [] };
        else if (u.includes('/roles')) payload = MOCK_ROLES;
        else if (u.includes('/career-twin/')) payload = MOCK_TWIN;
        else if (u.includes('/career/matches')) payload = MOCK_MATCHES;
        else if (u.includes('/career/gaps')) payload = { student_id: 'S001', role_id: 'backend-developer', role_title: 'Backend Developer', requirements: [], summary: { verified_count: 1, unverified_count: 0, unknown_count: 3, confirmed_gap_count: 0, compatibility_score: 95, evidence_coverage: 35.7 }, explanation: 'Gap summary' };
        else if (u.includes('/career/roadmap')) payload = { student_id: 'S001', role_id: 'backend-developer', role_title: 'Backend Developer', total_estimated_hours: 8, estimated_weeks: 1, weekly_hours: 10, steps: [], coverage_limitations: [], explanation: 'Roadmap' };
        else if (u.includes('/interview/readiness')) payload = { student_id: 'S001', role_id: 'backend-developer', role_title: 'Backend Developer', readiness_score: 52, readiness_tier: 'Developing', verified_strengths: ['Python'], verification_needed: [], confirmed_gaps: [], unknown_areas: ['FastAPI'], likely_interview_topics: [], preparation_actions: [], limitations: [] };
        else if (u.includes('/assistant/chat')) payload = { student_id: 'S001', reply: 'You match Backend Developer at 95.0% based on verified Python evidence.', provider_used: 'finetuned_local', model_name: 'Qwen2.5-3B', suggested_tab: 'roadmap', suggested_role_id: 'backend-developer', suggested_followups: ['Which skills should I verify next?'], detected_skills: [], updated_twin: null, citations: ['Backend Developer: 95.0% compatibility'] };
        return new Response(JSON.stringify(payload), { status: 200, headers: { 'Content-Type': 'application/json' } });
      })
    );
  });

  it('renders landing overview, navigates across all key workflows, and toggles theme', async () => {
    render(<App />);
    expect(await screen.findByText(/CareerOS — Turn Student Evidence Into Clear Career Pathways/i)).toBeInTheDocument();

    // Toggle dark/light mode
    const themeBtn = screen.getByLabelText('Toggle Theme');
    fireEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('dark')).toBe(false);

    // Navigate to Dashboard
    fireEvent.click(screen.getByRole('button', { name: /^Dashboard$/i }));
    await waitFor(() => expect(screen.getByText(/Career Intelligence Dashboard/i)).toBeInTheDocument());

    // Navigate to What-If Simulator
    fireEvent.click(screen.getByRole('button', { name: /^What-If$/i }));
    expect(screen.getByText(/Career What-If Simulator/i)).toBeInTheDocument();
    expect(screen.getByText(/persisted_to_twin: false/i)).toBeInTheDocument();

    // Navigate to Skill Gaps
    fireEvent.click(screen.getByRole('button', { name: /^Skill Gaps$/i }));
    expect(screen.getByText(/Skill-Gap Analysis/i)).toBeInTheDocument();
  });

  it('opens CareerLM AI Advisor drawer, chats naturally, and displays plain-English onboarding', async () => {
    render(<App />);
    expect(await screen.findByText(/CareerOS — Turn Student Evidence Into Clear Career Pathways/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Open CareerLM AI Chat/i }));
    expect(await screen.findByRole('dialog', { name: /CareerLM AI Career Advisor/i })).toBeInTheDocument();

    const chatInput = screen.getByLabelText('Ask CareerLM Input');
    fireEvent.change(chatInput, { target: { value: 'Why am I matched with Backend Developer?' } });
    fireEvent.click(screen.getByLabelText('Send Message'));

    expect(
      await screen.findByText(/You match Backend Developer at 95.0% based on verified Python evidence\./i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText('Close CareerLM Advisor'));
    fireEvent.click(screen.getByRole('button', { name: /^Onboarding$/i }));
    expect(await screen.findByText(/Describe in Plain English/i)).toBeInTheDocument();
  });
});
