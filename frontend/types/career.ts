export interface Timestamped { id: number; created_at?: string; updated_at?: string; }
export interface CareerPrediction extends Timestamped { predicted_role: string; confidence_score: number | null; generated_at: string; prediction_data: CareerPredictionResult | null; }
export interface CareerPredictionResult { prediction_id?: number; scoring_version: string; evidence_status: string; message?: string; top_role: string | null; top_score: number | null; predictions: Array<{ role: string; score: number; category: string; matched_skills: string[]; missing_required_skills: string[]; missing_preferred_skills: string[]; critical_missing_skills: string[]; project_evidence: string[]; experience_suitability: string; score_breakdown: Record<string, number>; explanation: string; next_steps: string[] }>; }
export interface SkillHistory extends Timestamped { skill_name: string; proficiency_level: string | null; proficiency_score: number | null; source: string; recorded_at: string; }
export interface SkillAnalysisResult { target_role: string; user_skills: string[]; required_skills: string[]; matched_skills: string[]; missing_skills: string[]; readiness_score: number; priority_missing_skills: Array<{ missing_skill: string; importance_weight: number }>; role_requirements: Array<{ skill: string; weight: number }>; }
export interface CourseRecommendation extends Timestamped { id: number; course_name: string; provider: string | null; target_skill: string | null; relevance_score: number | null; status: string; recommended_at: string; }
export interface CourseResult { course_title: string; course_organization: string; course_Certificate_type: string; course_rating: string | number; course_difficulty: string; course_students_enrolled: string; semantic_similarity: number; final_score: number; }
export interface Roadmap extends Timestamped { id: number; target_role: string; title: string; summary: string | null; status: string; roadmap_data: { milestones?: RoadmapMilestone[] } | null; }
export type RoadmapMilestoneStatus = "upcoming" | "in_progress" | "completed";
export interface RoadmapMilestone { week: number; phase?: string; topic: string; practice_task?: string; estimated_weeks?: number; status?: RoadmapMilestoneStatus; completion_percent?: number; completed_at?: string | null; }
export interface RoadmapResult { roadmap_id: number; target_role: string; milestones: RoadmapMilestone[]; }
export interface Resume extends Timestamped { id: number; original_filename: string; parsed_text: string | null; parsed_data: ResumeParsed | null; processed_at: string | null; }
export interface ResumeParsed { raw_text?: string; skills?: string[]; sections?: Record<string, string>; [key: string]: unknown; }
export interface ResumeUploadResult { resume_id: number; parsed: ResumeParsed; duplicate?: boolean; }
export interface ResumeAnalysis { [key: string]: unknown; }
export interface InterviewSession extends Timestamped { id: number; target_role: string; status: string; overall_score: number | null; started_at: string; session_data: { questions?: InterviewQuestion[] } | null; }
export interface InterviewQuestion { id?: number; question: string; question_text?: string; category: string; difficulty: string; topic?: string; expected_answer_hint?: string; }
export interface InterviewPack { session_id: number; bank: unknown; questions: InterviewQuestion[]; }
export interface InterviewEvaluation { result_id: number; session_id: number; question_id: number; score: number; strengths: string[]; improvements: string[]; feedback: string; suggested_improvement: string; stronger_response: string; }
export interface CareerHealth { overall_score: number; skill_score: number; readiness_score: number; measured_at?: string; details: Record<string, unknown>; }
export interface Goal extends Timestamped { id: number; title: string; description: string | null; status: string; target_date: string | null; target_value: number | null; current_value: number | null; }
export interface MentorConversation extends Timestamped { id: number; conversation_id: string; role: string; content: string; sent_at: string; }
