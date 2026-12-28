"""Explainable role matching over the project's synthetic career-role dataset.

Scores are heuristic evidence coverage, not validated hiring predictions.
"""
from __future__ import annotations

import re
import hashlib
import threading
from collections import Counter

import numpy as np

from ai.common.text import normalize_skill, parse_skill_string

VERSION = 'hybrid-role-coverage-v1'
WEIGHTS = {'skills': 0.40, 'semantic': 0.30, 'projects': 0.20, 'experience': 0.10}
CATEGORIES = ((90, 'Excellent Match'), (80, 'Strong Match'), (70, 'Good Match'), (50, 'Moderate Match'), (30, 'Low Match'), (0, 'Very Low Match'))
ALIASES = {'sklearn': 'scikit-learn', 'scikit learn': 'scikit-learn', 'postgres': 'postgresql', 'ml': 'machine learning', 'nlp': 'natural language processing', 'powerbi': 'power bi'}


class HybridCareerMatcher:
    def __init__(self, repository, artifacts, weights=None, categories=None):
        self.repository = repository
        self.artifacts = artifacts
        self.weights = dict(WEIGHTS if weights is None else weights)
        self.categories = tuple(CATEGORIES if categories is None else categories)
        if set(self.weights) != set(WEIGHTS) or any(value < 0 for value in self.weights.values()) or not np.isclose(sum(self.weights.values()), 1):
            raise ValueError('Career matching weights must be nonnegative and sum to one.')
        if not self.categories or self.categories[-1][0] != 0 or any(a[0] <= b[0] for a, b in zip(self.categories, self.categories[1:])):
            raise ValueError('Career match categories must descend to zero.')
        self._lock = threading.RLock()
        self._profiles = None
        self._role_embeddings = None

    @staticmethod
    def _canonical(value):
        value = normalize_skill(value)
        return ALIASES.get(value, value)

    def profiles(self):
        with self._lock:
            if self._profiles is not None:
                return self._profiles
            aliases = self.repository.alias_map()
            roles = self.repository.frame('career_roles')
            source_path = self.repository.settings.dataset_dir / 'career_roles_clean.csv'
            source_version = 'sha256:' + hashlib.sha256(source_path.read_bytes()).hexdigest()
            profiles = []
            for role, rows in roles.groupby('target_role', sort=True):
                def frequent(column):
                    counts = Counter()
                    for value in rows[column]:
                        counts.update(self._canonical(s) for s in parse_skill_string(value, aliases) if s)
                    return [skill for skill, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:12] if skill]
                required = frequent('primary_skills')
                preferred = [s for s in frequent('secondary_skills') if s not in required]
                tools = frequent('tools')
                level = str(rows['seniority'].mode().iloc[0]) if not rows['seniority'].mode().empty else 'Unknown'
                description = ' '.join(required + preferred + tools)
                median_experience = float(rows['experience_years'].median())
                alternative_titles = {'ML Intern': ['Machine Learning Intern'], 'Business Intelligence Analyst': ['BI Analyst']}.get(str(role), [])
                profiles.append({'role': str(role), 'career_level': level, 'required_skills': required, 'preferred_skills': preferred, 'tools': tools, 'critical_skills': required[:2], 'alternative_titles': alternative_titles, 'responsibilities': None, 'project_requirements': None, 'experience_requirements': f'Synthetic dataset median: {median_experience:g} years; not an actual job requirement', 'experience_median': median_experience, 'source': 'datasets/career_roles_clean.csv (synthetic)', 'source_version': source_version, 'description': description})
            self._profiles = profiles
            return profiles

    def _extract(self, text):
        text = re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|https?://\S+|www\.\S+|(?<!\w)\+?\d[\d ()-]{7,}\d', ' ', text)
        lines = []
        for raw in text.splitlines():
            for segment in re.split(r'(?i)(?=\b(?:technical skills|skills|projects?|work experience|experience|education|certifications|objective|desired role|target role|career goal|contact)\s*:)', raw):
                line = segment.strip()
                if re.match(r'^(?:objective|desired role|target role|career goal|contact)\s*:', line, re.I):
                    continue
                if line:
                    lines.append(line)
        aliases = self.repository.alias_map()
        lookup = {}
        vocabulary = {s for p in self.profiles() for s in p['required_skills'] + p['preferred_skills'] + p['tools']}
        vocabulary.update(ALIASES.values())
        vocabulary.update({'fastapi', 'next.js', 'onnx', 'mysql', 'postgresql'})
        for skill in vocabulary:
            lookup[skill] = skill
        for alias, preferred in aliases.items():
            canonical = self._canonical(preferred)
            if canonical in vocabulary and len(alias) >= 2:
                lookup[alias] = canonical
        for alias, preferred in ALIASES.items():
            if preferred in vocabulary:
                lookup[alias] = preferred
        found = set()
        demonstrated = set()
        project_lines = []
        education = set()
        certificates = set()
        internship_evidence = []
        in_projects = False
        for line in lines:
            section = re.match(r'^(projects?|experience|work experience|education|skills|technical skills|certifications)\s*:\s*(.*)$', line, re.I)
            if section:
                in_projects = bool(re.match(r'^projects?', section.group(1), re.I))
                line = section.group(2)
                if not line:
                    continue
            elif re.match(r'^(projects?|experience|work experience|education|skills|technical skills|certifications)$', line, re.I):
                in_projects = bool(re.match(r'^projects?', line, re.I))
                continue
            actionable = in_projects or bool(re.search(r'\b(built|developed|implemented|deployed|designed|created|analy[sz]ed|trained|evaluated)\b', line, re.I))
            line_skills = set()
            # Conservatively omit negated clauses, including coordinated lists.
            affirmative = re.sub(r'\b(?:no|without|lack(?:ing)?|never|not)\b[^.;\n]*', ' ', line, flags=re.I)
            education.update(match.group(0) for match in re.finditer(r'\b(?:b\.?tech|m\.?tech|mca|bsc|msc|bachelor(?:\x27s)?|master(?:\x27s)?|ph\.?d)\b', affirmative, flags=re.I))
            if re.search(r'\b(?:certified|certification|certificate)\b', affirmative, flags=re.I):
                certificates.add(affirmative[:160])
            if actionable and re.search(r'\bintern(?:ship)?\b', affirmative, re.I):
                internship_evidence.append(affirmative[:160])
            normalized = normalize_skill(affirmative)
            for profile in self.profiles():
                for title in [profile['role'], *profile['alternative_titles']]:
                    normalized = re.sub(r'(?<![a-z0-9])' + re.escape(normalize_skill(title)) + r'(?![a-z0-9])', ' ', normalized)
            for alias, canonical in lookup.items():
                for match in re.finditer(r'(?<![a-z0-9])' + re.escape(alias) + r'(?![a-z0-9])', normalized):
                    before = normalized[max(0, match.start()-30):match.start()]
                    if re.search(r'\b(?:no|not|without|lack|lacking|never|no experience (?:with|in))\s*$', before):
                        continue
                    line_skills.add(canonical)
            found.update(line_skills)
            if actionable and line_skills:
                demonstrated.update(line_skills)
                project_lines.append((line, line_skills))
        return found, demonstrated, project_lines, {'education_mentions': sorted(education), 'certification_mentions': sorted(certificates)[:5], 'internship_evidence': internship_evidence[:3]}

    def match(self, text, experience_years, top_n=5):
        profiles = self.profiles()
        skills, demonstrated, project_lines, profile_evidence = self._extract(text)
        if not skills:
            return {'scoring_version': VERSION, 'evidence_status': 'insufficient', 'message': 'Insufficient recognized technical skill evidence for a reliable comparison.', 'predictions': [], 'top_role': None, 'top_score': None}
        encoder = self.artifacts.load_sentence_transformer()
        with self._lock:
            if self._role_embeddings is None:
                self._role_embeddings = encoder.encode([p['description'] for p in profiles])
            role_vectors = self._role_embeddings
        # Exclude titles and unrelated free text from semantics: compare recognized
        # skills and evidence-bearing chunks, bounded to avoid long input truncation.
        chunks = [' '.join(sorted(skills))]
        for line, _ in project_lines:
            words = line.split()
            chunks.extend(' '.join(words[i:i+100]) for i in range(0, len(words), 100))
        vectors = encoder.encode(chunks[:32])
        similarities = np.max(np.asarray(vectors) @ np.asarray(role_vectors).T, axis=0)
        predictions = []
        for index, role in enumerate(profiles):
            required = set(role['required_skills'])
            matched = required & skills
            missing = required - skills
            demonstrated_matched = required & demonstrated
            coverage = len(matched) / len(required) if required else 0
            semantic = max(0.0, min(1.0, (float(similarities[index]) - 0.25) / 0.55)) * min(1.0, len(matched) / 3)
            projects = len(demonstrated_matched) / len(required) if required else 0
            level = role['career_level'].lower()
            if 'intern' in role['role'].lower() or 'entry' in level:
                experience = 1.0
            else:
                experience = min(1.0, max(0.0, float(experience_years)) / max(role['experience_median'], 1.0))
            breakdown = {'skills': round(coverage * 100, 1), 'semantic': round(semantic * 100, 1), 'projects': round(projects * 100, 1), 'experience': round(experience * 100, 1)}
            score = sum(breakdown[key] * weight for key, weight in self.weights.items())
            critical_missing = set(role['critical_skills']) - skills
            if critical_missing:
                score = min(score, 79.0)
            if len(skills) < 3:
                score = min(score, 49.0)
            # The synthetic role dataset is not a validated measure of fit;
            # reserve the top of the scale rather than implying certainty.
            score = round(max(0, min(95, score)), 1)
            category = next(label for threshold, label in self.categories if score >= threshold)
            evidence = [line[:240] for line, line_skills in project_lines if line_skills & required][:3]
            predictions.append({'role': role['role'], 'score': score, 'category': category, 'matched_skills': sorted(matched), 'missing_required_skills': sorted(missing), 'missing_preferred_skills': sorted(set(role['preferred_skills']) - skills), 'critical_missing_skills': sorted(critical_missing), 'demonstrated_skills': sorted(demonstrated_matched), 'project_evidence': evidence, 'experience_suitability': f"{role['career_level']} role; {experience_years:g} years supplied. {role['experience_requirements']}. Project work is not counted as employment.", 'score_breakdown': breakdown, 'explanation': f"Matched {len(matched)} of {len(required)} dataset-listed primary skills; {len(demonstrated_matched)} appear in project or action evidence.", 'next_steps': ['Develop and demonstrate: ' + ', '.join(sorted(missing)[:4])] if missing else ['Continue demonstrating the matched skills in projects.'], 'source': role['source'], 'source_version': role['source_version']})
        predictions.sort(key=lambda row: (-row['score'], row['role']))
        top = predictions[:min(top_n, 5)]
        return {'scoring_version': VERSION, 'evidence_status': 'limited' if len(skills) < 3 else 'available', 'message': 'Limited evidence: add more recognized skills and examples.' if len(skills) < 3 else None, 'recognized_skills': sorted(skills), 'demonstrated_skills': sorted(demonstrated), 'profile_evidence': profile_evidence, 'weights': self.weights, 'predictions': top, 'top_role': top[0]['role'], 'top_score': top[0]['score']}
