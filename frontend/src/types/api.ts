export type SkillStatus =
  | 'DEMONSTRATED'
  | 'ASSESSED'
  | 'CERTIFIED'
  | 'SELF_REPORTED'
  | 'UNVERIFIED'
  | 'UNKNOWN'
  | 'CONFIRMED_GAP';

export type EvidenceSource =
  | 'project'
  | 'course'
  | 'certificate'
  | 'assessment'
  | 'experience'
  | 'self_report'
  | 'inferred_missing';

export type VerificationStatus = 'verified' | 'unverified' | 'unknown' | 'confirmed_gap';

export interface HealthResponse {
  status: string;
  app_version: string;
  contract_version: string;
  db_connected: boolean;
  llm_provider: string;
  llm_model: string;
  finetuned_active: boolean;
  datasets: {
    students: number;
    roles: number;
    resources: number;
  };
}

export interface StudentSummary {
  student_id: string;
  education: string;
  academic_year: string;
  degree: string;
  career_interests: string[];
  skill_count: number;
  project_count: number;
}

export interface StudentProfile {
  student_id: string;
  education: string;
  academic_year: string;
  degree: string;
  skills: string[];
  projects: string[];
  certifications: string[];
  experience: string[];
  career_interests: string[];
  learning_preferences: string[];
  raw_text?: string;
}

export interface StudentProfileCreate {
  student_id?: string;
  education: string;
  academic_year: string;
  degree: string;
  skills: string[];
  projects: string[];
  certifications: string[];
  experience: string[];
  career_interests: string[];
  learning_preferences: string[];
  raw_text?: string;
}

export interface ExtractedSkill {
  canonical_skill: string;
  raw_mentions: string[];
  evidence_status: SkillStatus;
  evidence_source: EvidenceSource;
  evidence_description: string;
  proficiency_level: string | null;
  extraction_confidence: number;
  verification_status: VerificationStatus;
  is_hypothetical: boolean;
}

export interface AssessmentHistoryItem {
  assessment_id: string;
  skill: string;
  score: number;
  passed: boolean;
  resulting_status: SkillStatus;
  feedback: string;
}

export interface CareerTwin {
  student_id: string;
  education: string;
  academic_year: string;
  degree: string;
  career_interests: string[];
  learning_preferences: string[];
  skills: ExtractedSkill[];
  projects: string[];
  certifications: string[];
  experience: string[];
  ambiguities: string[];
  assessment_history: AssessmentHistoryItem[];
  updated_at: string;
}

export interface JobRole {
  role_id: string;
  role_title: string;
  role_description: string;
  required_skills: string[];
  preferred_skills: string[];
  skill_importance: Record<string, number>;
  experience_expectations: string;
  career_category: string;
}

export interface LearningResource {
  resource_id: string;
  resource_title: string;
  skill: string;
  difficulty_level: string;
  prerequisites: string[];
  resource_type: string;
  estimated_hours: number;
  resource_url: string;
  learning_outcome: string;
}

export interface GroundedExplanation {
  summary: string;
  evidence_points: string[];
  limitations: string[];
  provider_used: string;
}

export interface SkillScoreDetail {
  skill: string;
  group: 'required' | 'preferred';
  weight: number;
  share: number;
  status: SkillStatus;
  multiplier: number;
  contribution: number;
}

export interface RoleMatchResult {
  role_id: string;
  role_title: string;
  career_category: string;
  compatibility_score: number;
  evidence_coverage: number;
  confidence_score: number;
  overall_rank_score: number;
  insufficient_evidence_warning: boolean;
  matched_required: string[];
  matched_preferred: string[];
  unverified_or_self_reported: string[];
  unknown_skills: string[];
  confirmed_gaps: string[];
  score_breakdown: {
    total_weight: number;
    known_weight: number;
    earned_weight: number;
    per_skill: SkillScoreDetail[];
  };
  explanation: GroundedExplanation;
  limitations: string[];
}

export interface ProfileAnalyzeResponse {
  student_id: string;
  career_twin: CareerTwin;
  analysis_summary: string;
  ambiguities: string[];
  provider_used: string;
}

export interface ProfileParseResponse {
  extracted_skills: ExtractedSkill[];
  normalization_notes: string[];
  ambiguities: string[];
  provider_used: string;
}

export interface CareerMatchesResponse {
  student_id: string;
  matches: RoleMatchResult[];
  disclaimer: string;
}

export interface RequirementGapItem {
  skill: string;
  group: 'required' | 'preferred';
  importance_weight: number;
  status: SkillStatus;
  verification_status: VerificationStatus;
  evidence_description: string;
  action_needed: string;
}

export interface CareerGapsResponse {
  student_id: string;
  role_id: string;
  role_title: string;
  requirements: RequirementGapItem[];
  summary: {
    verified_count: number;
    unverified_count: number;
    unknown_count: number;
    confirmed_gap_count: number;
    compatibility_score: number;
    evidence_coverage: number;
  };
  explanation: string;
}

export interface RoadmapStep {
  step_order: number;
  skill: string;
  priority_reason: string;
  target_status_before: SkillStatus;
  resource: LearningResource;
  prerequisites_satisfied: boolean;
  missing_prerequisites: string[];
}

export interface CareerRoadmapResponse {
  student_id: string;
  role_id: string;
  role_title: string;
  total_estimated_hours: number;
  estimated_weeks: number;
  weekly_hours: number;
  steps: RoadmapStep[];
  coverage_limitations: string[];
  explanation: string;
}

export interface RoleDelta {
  role_id: string;
  role_title: string;
  before_compatibility: number;
  after_compatibility: number;
  delta: number;
  before_coverage: number;
  after_coverage: number;
}

export interface WhatIfSimulateResponse {
  student_id: string;
  is_hypothetical: boolean;
  persisted_to_twin: boolean;
  hypothetical_skills_applied: ExtractedSkill[];
  baseline_matches: RoleMatchResult[];
  simulated_matches: RoleMatchResult[];
  deltas: RoleDelta[];
}

export interface GraphNode {
  id: string;
  label: string;
  type: 'student' | 'project' | 'certificate' | 'skill' | 'experience' | 'role';
  status?: SkillStatus | null;
  metadata: Record<string, unknown>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  label: string;
  weight: number;
}

export interface SkillEvidenceGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface InterviewReadinessSummary {
  student_id: string;
  role_id: string;
  role_title: string;
  readiness_score: number;
  readiness_tier: 'Not ready' | 'Developing' | 'Interview-ready' | 'Strong';
  verified_strengths: string[];
  verification_needed: string[];
  confirmed_gaps: string[];
  unknown_areas: string[];
  likely_interview_topics: string[];
  preparation_actions: string[];
  limitations: string[];
}

export interface CareerTwinDetailResponse {
  career_twin: CareerTwin;
  evidence_graph: SkillEvidenceGraph;
  interview_readiness: InterviewReadinessSummary | null;
}

export interface AssessmentQuestion {
  question_id: string;
  skill: string;
  question_type: 'multiple_choice' | 'short_answer' | 'practical_task';
  prompt: string;
  options: string[];
  difficulty: string;
}

export interface AssessmentGenerateResponse {
  assessment_id: string;
  student_id: string;
  questions: AssessmentQuestion[];
}

export interface SkillAssessmentResult {
  question_id: string;
  skill: string;
  score: number;
  passed: boolean;
  resulting_status: SkillStatus;
  feedback: string;
}

export interface AssessmentEvaluateResponse {
  assessment_id: string;
  student_id: string;
  results: SkillAssessmentResult[];
  updated_twin: CareerTwin;
}

export interface ResumeUploadResponse {
  filename: string;
  extracted_char_count: number;
  extracted_text_preview: string;
  student_id: string;
  career_twin: CareerTwin;
  analysis_summary: string;
  ambiguities: string[];
  provider_used: string;
}

export interface AssistantChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface AssistantChatResponse {
  student_id: string;
  reply: string;
  provider_used: string;
  model_name: string;
  suggested_tab?: string | null;
  suggested_role_id?: string | null;
  suggested_followups: string[];
  detected_skills: ExtractedSkill[];
  updated_twin?: CareerTwin | null;
  citations: string[];
}