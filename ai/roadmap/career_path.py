"""NetworkX career-transition graph from the recovered manual edge list."""

from __future__ import annotations

from typing import Any

from ai.common.data import CareerDataRepository
from ai.common.errors import DependencyUnavailableError
from ai.common.text import normalize_role


class CareerPathService:
    def __init__(self, repository: CareerDataRepository) -> None:
        self._repository = repository

    @staticmethod
    def manual_edges() -> list[tuple[str, str]]:
        return [
            ("data analyst", "business analyst"), ("data analyst", "data scientist"), ("data analyst", "bi developer"),
            ("business analyst", "data analyst"), ("business analyst", "data scientist"),
            ("data scientist", "machine learning engineer"), ("data scientist", "nlp engineer"), ("data scientist", "data engineer"),
            ("machine learning engineer", "senior machine learning engineer"), ("nlp engineer", "senior nlp engineer"), ("data engineer", "senior data engineer"),
            ("senior machine learning engineer", "lead machine learning engineer"), ("senior data engineer", "lead data engineer"), ("senior nlp engineer", "lead nlp engineer"),
            ("lead machine learning engineer", "ai architect"), ("lead data engineer", "mlops engineer"), ("lead nlp engineer", "genai engineer"),
            ("mlops engineer", "ai architect"), ("genai engineer", "ai architect"), ("machine learning engineer", "ai engineer"),
            ("ai engineer", "senior ai engineer"), ("senior ai engineer", "ai architect"), ("data scientist", "ai engineer"),
            ("ai engineer", "genai engineer"), ("data analyst", "operations analyst"), ("operations analyst", "business analyst"),
            ("research scientist", "ai researcher"), ("ai researcher", "ai architect"),
        ]

    def _networkx(self) -> Any:
        try:
            import networkx as nx
        except ImportError as exc:
            raise DependencyUnavailableError("networkx is required for career path generation.") from exc
        return nx

    def build_graph(self) -> Any:
        nx = self._networkx()
        data = self._repository.frame("career_roles")
        frame = data.copy()
        frame["role"] = frame["target_role"].apply(normalize_role)
        info = frame.groupby("role", as_index=False).agg({"role_group": "first", "seniority": "first", "experience_years": "mean", "salary_lpa": "mean", "primary_skills": "first", "secondary_skills": "first", "tools": "first"})
        graph = nx.DiGraph()
        for _, row in info.iterrows():
            graph.add_node(row["role"], role_group=row.get("role_group", ""), seniority=row.get("seniority", ""), experience_years=round(float(row.get("experience_years", 0)), 2), salary_lpa=round(float(row.get("salary_lpa", 0)), 2), primary_skills=row.get("primary_skills", ""), secondary_skills=row.get("secondary_skills", ""), tools=row.get("tools", ""))
        graph.add_edges_from(self.manual_edges())
        role_map: dict[str, set[str]] = {}
        for _, row in data.iterrows():
            role = normalize_role(row["target_role"])
            role_map.setdefault(role, set())
            for column in ["primary_skills", "secondary_skills", "tools"]:
                if column in data.columns and row.get(column, "") is not None:
                    role_map[role].update(filter(None, (normalize_role(value) for value in str(row.get(column, "")).split(","))))
        for start, end in graph.edges():
            left, right = role_map.get(start, set()), role_map.get(end, set())
            graph[start][end]["weight"] = round(len(left & right) / len(left | right), 3) if left and right else 0.1
        return graph

    def find_path(self, start_role: str, target_role: str) -> dict[str, Any]:
        nx = self._networkx()
        graph = self.build_graph()
        start, target = normalize_role(start_role), normalize_role(target_role)
        if start not in graph.nodes:
            return {"error": f"Start role '{start}' not found in graph."}
        if target not in graph.nodes:
            return {"error": f"Target role '{target}' not found in graph."}
        try:
            path = nx.shortest_path(graph, source=start, target=target)
        except nx.NetworkXNoPath:
            return {"error": f"No path found from '{start}' to '{target}'."}
        rows = [{"role": role, "role_group": graph.nodes[role].get("role_group", ""), "seniority": graph.nodes[role].get("seniority", ""), "experience_years": graph.nodes[role].get("experience_years", 0), "salary_lpa": graph.nodes[role].get("salary_lpa", 0)} for role in path]
        return {"path": path, "path_length": len(path) - 1, "path_rows": rows}

    def recommend_next_role(self, current_role: str) -> dict[str, Any]:
        graph = self.build_graph()
        role = normalize_role(current_role)
        if role not in graph.nodes:
            return {"error": f"Role '{role}' not found."}
        successors = list(graph.successors(role))
        if not successors:
            return {"message": f"No recommended next role found for '{role}'."}
        best = sorted(((next_role, graph[role][next_role].get("weight", 0), graph.nodes[next_role].get("salary_lpa", 0)) for next_role in successors), key=lambda item: (item[1], item[2]), reverse=True)[0]
        return {"current_role": role, "recommended_role": best[0], "similarity_weight": best[1], "expected_salary_lpa": best[2]}

    def explain_next_role(self, current_role: str) -> dict[str, Any]:
        graph = self.build_graph()
        role = normalize_role(current_role)
        if role not in graph.nodes:
            return {"error": f"Role '{role}' not found."}
        successors = list(graph.successors(role))
        if not successors:
            return {"message": f"No next role defined after '{role}'."}
        return {"current_role": role, "next_roles": [{"role": next_role, "role_group": graph.nodes[next_role].get("role_group", ""), "seniority": graph.nodes[next_role].get("seniority", ""), "experience_years": graph.nodes[next_role].get("experience_years", 0), "salary_lpa": graph.nodes[next_role].get("salary_lpa", 0), "shared_skills": graph[role][next_role].get("weight", 0)} for next_role in successors]}
