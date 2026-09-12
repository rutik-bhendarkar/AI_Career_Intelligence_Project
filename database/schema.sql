-- AI Career Intelligence System: MySQL 8.0+ schema
-- This stores application data and per-user AI results only. Trained models stay in ../models/
-- and datasets stay in ../datasets/.

CREATE DATABASE IF NOT EXISTS ai_career_platform
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ai_career_platform;

CREATE TABLE users (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  email VARCHAR(255) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  is_verified BOOLEAN NOT NULL DEFAULT FALSE,
  last_login_at DATETIME(6) NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB;

CREATE TABLE revoked_access_tokens (
  jti VARCHAR(64) NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  expires_at DATETIME(6) NOT NULL,
  revoked_at DATETIME(6) NOT NULL,
  PRIMARY KEY (jti), KEY ix_revoked_access_tokens_user_id (user_id), KEY ix_revoked_access_tokens_expires_at (expires_at),
  CONSTRAINT fk_revoked_access_tokens_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE profiles (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL,
  headline VARCHAR(255) NULL, location VARCHAR(150) NULL, current_role VARCHAR(150) NULL,
  years_experience DOUBLE NULL, education_level VARCHAR(100) NULL,
  preferred_roles JSON NULL, preferred_locations JSON NULL, profile_data JSON NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), UNIQUE KEY uq_profiles_user_id (user_id),
  CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE resumes (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL,
  original_filename VARCHAR(255) NOT NULL, storage_path VARCHAR(500) NULL, content_hash VARCHAR(64) NOT NULL,
  mime_type VARCHAR(100) NULL, parsed_text TEXT NULL, parsed_data JSON NULL, is_primary BOOLEAN NOT NULL DEFAULT FALSE,
  processed_at DATETIME(6) NULL, created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_resumes_user_id (user_id), UNIQUE KEY uq_resumes_user_content_hash (user_id, content_hash),
  CONSTRAINT fk_resumes_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE career_predictions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, resume_id BIGINT UNSIGNED NULL,
  predicted_role VARCHAR(150) NOT NULL, confidence_score DOUBLE NULL, model_version VARCHAR(100) NULL,
  input_data JSON NULL, prediction_data JSON NULL, generated_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_career_predictions_user_id (user_id), KEY ix_career_predictions_resume_id (resume_id),
  CONSTRAINT fk_predictions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_predictions_resume FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE skill_history (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, skill_name VARCHAR(150) NOT NULL,
  proficiency_level VARCHAR(30) NULL, proficiency_score DOUBLE NULL, source VARCHAR(50) NOT NULL DEFAULT 'assessment', recorded_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_skill_history_user_id (user_id), KEY ix_skill_history_recorded_at (recorded_at), UNIQUE KEY uq_skill_history_user_skill_recorded (user_id, skill_name, recorded_at),
  CONSTRAINT fk_skill_history_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE skill_gaps (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, career_prediction_id BIGINT UNSIGNED NULL,
  skill_name VARCHAR(150) NOT NULL, required_level VARCHAR(30) NULL, current_level VARCHAR(30) NULL, gap_score DOUBLE NULL,
  priority VARCHAR(20) NOT NULL DEFAULT 'medium', is_resolved BOOLEAN NOT NULL DEFAULT FALSE, resolved_at DATETIME(6) NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_skill_gaps_user_id (user_id), KEY ix_skill_gaps_prediction_id (career_prediction_id), UNIQUE KEY uq_skill_gaps_prediction_skill (career_prediction_id, skill_name),
  CONSTRAINT fk_skill_gaps_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_skill_gaps_prediction FOREIGN KEY (career_prediction_id) REFERENCES career_predictions(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE salary_predictions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, career_prediction_id BIGINT UNSIGNED NULL,
  target_role VARCHAR(150) NOT NULL, location VARCHAR(150) NULL, currency_code VARCHAR(3) NOT NULL DEFAULT 'USD',
  predicted_min DECIMAL(14,2) NULL, predicted_median DECIMAL(14,2) NULL, predicted_max DECIMAL(14,2) NULL, confidence_score DOUBLE NULL, model_version VARCHAR(100) NULL, generated_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_salary_predictions_user_id (user_id), KEY ix_salary_predictions_prediction_id (career_prediction_id),
  CONSTRAINT fk_salary_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_salary_prediction FOREIGN KEY (career_prediction_id) REFERENCES career_predictions(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE course_recommendations (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, skill_gap_id BIGINT UNSIGNED NULL,
  course_name VARCHAR(255) NOT NULL, provider VARCHAR(100) NULL, course_url VARCHAR(500) NULL, target_skill VARCHAR(150) NULL,
  estimated_hours DOUBLE NULL, relevance_score DOUBLE NULL, status VARCHAR(30) NOT NULL DEFAULT 'recommended', recommended_at DATETIME(6) NOT NULL, completed_at DATETIME(6) NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_course_recommendations_user_id (user_id), KEY ix_course_recommendations_skill_gap_id (skill_gap_id), UNIQUE KEY uq_course_recommendations_user_url_time (user_id, course_url, recommended_at),
  CONSTRAINT fk_course_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_course_skill_gap FOREIGN KEY (skill_gap_id) REFERENCES skill_gaps(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE career_roadmaps (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, career_prediction_id BIGINT UNSIGNED NULL,
  target_role VARCHAR(150) NOT NULL, title VARCHAR(255) NOT NULL, summary TEXT NULL, status VARCHAR(30) NOT NULL DEFAULT 'active', target_date DATE NULL, roadmap_data JSON NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_career_roadmaps_user_id (user_id), KEY ix_career_roadmaps_prediction_id (career_prediction_id),
  CONSTRAINT fk_roadmaps_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_roadmaps_prediction FOREIGN KEY (career_prediction_id) REFERENCES career_predictions(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE roadmap_progress (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, roadmap_id BIGINT UNSIGNED NOT NULL, milestone_order INT NOT NULL, milestone_title VARCHAR(255) NOT NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'not_started', completion_percent DOUBLE NOT NULL DEFAULT 0, completed_at DATETIME(6) NULL, notes TEXT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_roadmap_progress_roadmap_id (roadmap_id), UNIQUE KEY uq_roadmap_progress_order (roadmap_id, milestone_order),
  CONSTRAINT fk_roadmap_progress_roadmap FOREIGN KEY (roadmap_id) REFERENCES career_roadmaps(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE projects (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, roadmap_id BIGINT UNSIGNED NULL,
  title VARCHAR(255) NOT NULL, description TEXT NULL, project_url VARCHAR(1000) NULL, repository_url VARCHAR(1000) NULL, status VARCHAR(30) NOT NULL DEFAULT 'planned', started_at DATE NULL, completed_at DATE NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_projects_user_id (user_id), KEY ix_projects_roadmap_id (roadmap_id),
  CONSTRAINT fk_projects_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_projects_roadmap FOREIGN KEY (roadmap_id) REFERENCES career_roadmaps(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE interview_sessions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, target_role VARCHAR(150) NOT NULL, interview_type VARCHAR(50) NOT NULL DEFAULT 'technical', difficulty VARCHAR(30) NOT NULL DEFAULT 'intermediate', status VARCHAR(30) NOT NULL DEFAULT 'started',
  started_at DATETIME(6) NOT NULL, completed_at DATETIME(6) NULL, overall_score DOUBLE NULL, session_data JSON NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_interview_sessions_user_id (user_id),
  CONSTRAINT fk_interview_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE interview_questions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, session_id BIGINT UNSIGNED NOT NULL, question_order INT NOT NULL, question_text TEXT NOT NULL, category VARCHAR(100) NULL, difficulty VARCHAR(30) NULL, expected_skills JSON NULL, reference_answer TEXT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_interview_questions_session_id (session_id), UNIQUE KEY uq_interview_questions_session_order (session_id, question_order),
  CONSTRAINT fk_interview_questions_session FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE interview_results (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, session_id BIGINT UNSIGNED NOT NULL, question_id BIGINT UNSIGNED NOT NULL, answer_text TEXT NULL, score DOUBLE NULL, feedback TEXT NULL, strengths JSON NULL, improvements JSON NULL, evaluated_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_interview_results_session_id (session_id), UNIQUE KEY uq_interview_results_question_id (question_id),
  CONSTRAINT fk_interview_results_session FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
  CONSTRAINT fk_interview_results_question FOREIGN KEY (question_id) REFERENCES interview_questions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE career_snapshots (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, readiness_score DOUBLE NULL, profile_completeness_score DOUBLE NULL, snapshot_data JSON NULL, captured_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_career_snapshots_user_id (user_id), KEY ix_career_snapshots_captured_at (captured_at), UNIQUE KEY uq_career_snapshots_user_captured (user_id, captured_at),
  CONSTRAINT fk_snapshots_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE career_goals (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, title VARCHAR(255) NOT NULL, description TEXT NULL, goal_type VARCHAR(50) NOT NULL DEFAULT 'career', target_date DATE NULL, status VARCHAR(30) NOT NULL DEFAULT 'active', target_value DOUBLE NULL, current_value DOUBLE NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_career_goals_user_id (user_id),
  CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE goal_progress (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, goal_id BIGINT UNSIGNED NOT NULL, value DOUBLE NULL, progress_percent DOUBLE NULL, note TEXT NULL, recorded_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_goal_progress_goal_id (goal_id), UNIQUE KEY uq_goal_progress_goal_recorded (goal_id, recorded_at),
  CONSTRAINT fk_goal_progress_goal FOREIGN KEY (goal_id) REFERENCES career_goals(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE career_health (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, snapshot_id BIGINT UNSIGNED NULL, overall_score DOUBLE NOT NULL, skill_score DOUBLE NULL, market_score DOUBLE NULL, readiness_score DOUBLE NULL, health_data JSON NULL, measured_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_career_health_user_id (user_id), KEY ix_career_health_snapshot_id (snapshot_id), KEY ix_career_health_measured_at (measured_at), UNIQUE KEY uq_career_health_user_measured (user_id, measured_at),
  CONSTRAINT fk_health_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_health_snapshot FOREIGN KEY (snapshot_id) REFERENCES career_snapshots(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE mentor_conversations (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, conversation_id VARCHAR(36) NOT NULL, message_order INT NOT NULL, role VARCHAR(20) NOT NULL, content TEXT NOT NULL, model_name VARCHAR(100) NULL, token_usage INT NULL, metadata JSON NULL, sent_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_mentor_conversations_user_id (user_id), KEY ix_mentor_conversations_conversation_id (conversation_id), KEY ix_mentor_conversations_sent_at (sent_at), UNIQUE KEY uq_mentor_conversations_order (user_id, conversation_id, message_order),
  CONSTRAINT fk_mentor_conversations_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE mentor_memory (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, memory_key VARCHAR(150) NOT NULL, memory_value JSON NOT NULL, importance INT NOT NULL DEFAULT 1, last_used_at DATETIME(6) NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_mentor_memory_user_id (user_id), UNIQUE KEY uq_mentor_memory_user_key (user_id, memory_key),
  CONSTRAINT fk_mentor_memory_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE reports (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT, user_id BIGINT UNSIGNED NOT NULL, report_type VARCHAR(100) NOT NULL, title VARCHAR(255) NOT NULL, status VARCHAR(30) NOT NULL DEFAULT 'generated', storage_path VARCHAR(500) NULL, report_data JSON NULL, generated_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (id), KEY ix_reports_user_id (user_id), KEY ix_reports_generated_at (generated_at),
  CONSTRAINT fk_reports_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
