"""Immutable, per-instance access to recovered datasets and derived role maps."""

from __future__ import annotations

from collections import Counter, defaultdict
import threading
from dataclasses import dataclass, field
from typing import Any

from .config import AISettings
from .text import build_skill_alias_map, normalize_skill, parse_skill_string


@dataclass(slots=True)
class CareerDataRepository:
    """Loads CSV resources once per repository instance, never at import time."""

    settings: AISettings
    _frames: dict[str, Any] = field(default_factory=dict, init=False, repr=False)
    _derived: dict[str, Any] = field(default_factory=dict, init=False, repr=False)
    # Reentrant so derived-map builders can safely call self.frame() while
    # already holding the lock (see alias_map/role_skill_map below); a plain
    # Lock self-deadlocks on first use.
    _lock: threading.RLock = field(default_factory=threading.RLock, init=False, repr=False)

    _files = {
        "career_roles": "career_roles_clean.csv",
        "skills": "skills_clean.csv",
        "courses": "courses_clean.csv",
        "salary": "salary_clean.csv",
        "salary_processed": "salary_processed.csv",
        "jobs": "jobs_clean.csv",
    }

    def frame(self, name: str) -> Any:
        if name not in self._files:
            raise KeyError(f"Unknown dataset: {name}")
        if name not in self._frames:
            # One thread loads the CSV; concurrent requests wait instead of
            # each re-reading the multi-MB file from disk.
            with self._lock:
                if name not in self._frames:
                    try:
                        import pandas as pd
                    except ImportError as exc:
                        from .errors import DependencyUnavailableError
                        raise DependencyUnavailableError("pandas is required to load datasets.") from exc
                    path = self.settings.require_file(self.settings.dataset_dir, self._files[name])
                    self._frames[name] = pd.read_csv(path)
        return self._frames[name].copy()

    def alias_map(self, split_pattern: str = r"[|,;/]") -> dict[str, str]:
        key = f"alias_map:{split_pattern}"
        cached = self._derived.get(key)
        if cached is None:
            with self._lock:
                cached = self._derived.get(key)
                if cached is None:
                    cached = build_skill_alias_map(self.frame("skills"), split_pattern)
                    self._derived[key] = cached
        return dict(cached)

    def role_skill_map(self, split_pattern: str = r"[|,;/]") -> dict[str, dict[str, int]]:
        """Reproduces notebook weighting: primary=3, secondary=2, tools=1."""
        key = f"role_skill_map:{split_pattern}"
        cached = self._derived.get(key)
        if cached is None:
            with self._lock:
                cached = self._derived.get(key)
                if cached is None:
                    # Computed once (not once per request): iterates the full
                    # 6.5MB career_roles CSV with pandas iterrows.
                    aliases = self.alias_map(split_pattern)
                    weighted: defaultdict[str, Counter[str]] = defaultdict(Counter)
                    for _, row in self.frame("career_roles").iterrows():
                        role = normalize_skill(row["target_role"])
                        for skill in parse_skill_string(row.get("primary_skills", ""), aliases):
                            weighted[role][skill] += 3
                        for skill in parse_skill_string(row.get("secondary_skills", ""), aliases):
                            weighted[role][skill] += 2
                        for skill in parse_skill_string(row.get("tools", ""), aliases):
                            weighted[role][skill] += 1
                    cached = {role: dict(counter) for role, counter in weighted.items()}
                    self._derived[key] = cached
        return {role: dict(counter) for role, counter in cached.items()}

