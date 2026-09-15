import { ApiError, apiClient } from "./api-client";
import { authStorage } from "@/lib/auth-storage";
import { getApiUrl } from "@/lib/api-config";
import { guestFallbackMessage, guestServiceUnavailableMessage } from "@/lib/guest-session";
import type { CareerHealth, CareerPrediction, CareerPredictionResult, CourseRecommendation, CourseResult, Goal, InterviewEvaluation, InterviewPack, InterviewSession, MentorConversation, Resume, ResumeAnalysis, ResumeUploadResult, Roadmap, RoadmapResult, SkillAnalysisResult, SkillHistory } from "@/types/career";
import type { ProfileUpdate, UserProfile } from "@/types/auth";

export const careerService = {
  // Heavy ML endpoints (SBERT + TensorFlow cold start on Railway) legitimately
  // need longer than the 15s default; the backend bounds them at ~55s.
  predictCareer(payload: { text: string; experience_years: number; salary_lpa: number; top_n?: number }) { return apiClient<CareerPredictionResult>("/api/career/predict", { method: "POST", body: payload, timeoutMs: 60000 }); },
  careerHistory() { return apiClient<CareerPrediction[]>("/api/career/history"); },
  careerPath(payload: { start_role: string; target_role: string }) { return apiClient<{ path: string[]; [key: string]: unknown }>("/api/career/path", { method: "POST", body: payload }); },
  analyzeSkills(payload: { target_role: string; skills: string }) { return apiClient<SkillAnalysisResult>("/api/skills/analyze", { method: "POST", body: payload }); },
  skillHistory() { return apiClient<SkillHistory[]>("/api/skills/history"); },
  recommendCourses(payload: { target_role?: string; skills?: string; missing_skills?: string; desired_difficulty?: string; top_n?: number }) { return apiClient<CourseResult[]>("/api/courses/recommend", { method: "POST", body: payload, timeoutMs: 60000 }); },
  courseHistory() { return apiClient<CourseRecommendation[]>("/api/courses/recommendations"); },
  generateRoadmap(payload: { target_role: string; skills: string; title?: string }) { return apiClient<RoadmapResult>("/api/roadmap/generate", { method: "POST", body: payload }); },
  roadmaps() { return apiClient<Roadmap[]>("/api/roadmap"); },
  updateRoadmapProgress(payload: { roadmap_id: number; milestone_order: number; status: string; completion_percent: number; notes?: string }) { return apiClient<unknown>("/api/roadmap/progress", { method: "PUT", body: payload }); },
  uploadResume(file: File, onProgress?: (percent: number) => void) {
    const allowed = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"];
    const extension = file.name.split(".").pop()?.toLowerCase();
    if (!extension || !["pdf", "docx", "txt"].includes(extension) || (file.type && !allowed.includes(file.type))) {
      return Promise.reject(new ApiError(415, "unsupported_file", "Upload a PDF, DOCX, or TXT resume."));
    }
    if (file.size === 0) return Promise.reject(new ApiError(422, "empty_file", "The uploaded file is empty."));
    if (file.size > 5 * 1024 * 1024) return Promise.reject(new ApiError(413, "file_too_large", "Resume must not exceed 5 MB."));
    return new Promise<ResumeUploadResult>((resolve, reject) => {
      const request = new XMLHttpRequest(); const form = new FormData(); form.set("file", file);
      request.open("POST", `${getApiUrl()}/api/resume/upload`);
      request.setRequestHeader("Accept", "application/json");
      const token = authStorage.getToken(); if (token) request.setRequestHeader("Authorization", `Bearer ${token}`);
      request.upload.onprogress = (event) => { if (event.lengthComputable) onProgress?.(Math.round(event.loaded / event.total * 100)); };
      request.onerror = () => reject(new ApiError(0, "network_error", guestServiceUnavailableMessage(0, "network_error") ?? "The upload could not reach the API. Please retry."));
      request.onload = () => {
        const data: unknown = (() => { try { return JSON.parse(request.responseText); } catch { return undefined; } })();
        if (request.status < 200 || request.status >= 300) {
          const body = data as { error?: { code?: string; message?: string } } | undefined;
          const code = body?.error?.code ?? "upload_failed";
          reject(new ApiError(request.status, code, guestFallbackMessage(request.status, code) ?? guestServiceUnavailableMessage(request.status, code) ?? body?.error?.message ?? "Resume upload failed.")); return;
        }
        resolve(data as ResumeUploadResult);
      };
      request.send(form);
    });
  },
  resumeHistory() { return apiClient<Resume[]>("/api/resume/history"); },
  analyzeResume(payload: { resume_id: number; target_role: string; job_description?: string }) { return apiClient<ResumeAnalysis>("/api/resume/analyze", { method: "POST", body: payload, timeoutMs: 60000 }); },
  matchJobDescription(payload: { resume_id: number; job_description: string; target_role?: string }) { return apiClient<ResumeAnalysis>("/api/jd/match", { method: "POST", body: payload, timeoutMs: 60000 }); },
  interviewQuestions(payload: { target_role: string; skills?: string }) { return apiClient<InterviewPack>("/api/interview/questions", { method: "POST", body: payload, timeoutMs: 60000 }); },
  evaluateInterview(payload: { session_id: number; question_id: number; answer_text: string }) { return apiClient<InterviewEvaluation>("/api/interview/evaluate", { method: "POST", body: payload }); },
  interviewHistory() { return apiClient<InterviewSession[]>("/api/interview/history"); },
  predictSalary(payload: { work_year: number; experience_level: string; employment_type: string; job_title: string; employee_residence: string; remote_ratio: number; company_location: string; company_size: string }) { return apiClient<{ prediction_id: number; predicted_salary_usd: number }>("/api/salary/predict", { method: "POST", body: payload }); },
  careerHealth() { return apiClient<CareerHealth>("/api/career-health"); },
  careerTwin() { return apiClient<Record<string, unknown>>("/api/career-twin"); },
  createSnapshot(note?: string) { return apiClient<Record<string, unknown>>("/api/career-twin/snapshot", { method: "POST", body: { note: note || undefined } }); },
  snapshotHistory() { return apiClient<Array<Record<string, unknown>>>("/api/career-twin/history"); },
  goals() { return apiClient<Goal[]>("/api/goals"); },
  createGoal(payload: { title: string; description?: string; target_date?: string; target_value?: number }) { return apiClient<Goal>("/api/goals", { method: "POST", body: payload }); },
  updateGoal(goalId: number, payload: { title?: string; description?: string; status?: string; target_date?: string; target_value?: number; current_value?: number }) { return apiClient<Goal>(`/api/goals/${goalId}`, { method: "PUT", body: payload }); },
  addGoalProgress(goalId: number, payload: { value?: number; progress_percent?: number; note?: string }) { return apiClient<unknown>(`/api/goals/${goalId}/progress`, { method: "POST", body: payload }); },
  mentorChat(payload: { message: string; conversation_id?: string; target_role?: string }) { return apiClient<{ conversation_id: string; reply: string }>("/api/mentor/chat", { method: "POST", body: payload, timeoutMs: 105000 }); },
  mentorHistory() { return apiClient<MentorConversation[]>("/api/mentor/history"); },
  updateProfile(payload: ProfileUpdate) { return apiClient<UserProfile>("/api/auth/profile", { method: "PUT", body: payload }); },
};
