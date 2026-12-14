"""Unit tests for learning roadmap prerequisite ordering."""

import pytest
from typing import Dict, List, Set, Optional
from dataclasses import dataclass
from collections import defaultdict, deque


@dataclass
class LearningResource:
    resource_id: str
    skill: str
    difficulty_level: str  # Beginner, Intermediate, Advanced
    prerequisites: List[str]  # List of skill names
    estimated_hours: float
    resource_type: str


@dataclass
class RoadmapStep:
    resource: LearningResource
    target_skill: str
    priority: int  # Lower = higher priority
    week: int


def topological_sort(resources: List[LearningResource], target_skills: Set[str]) -> List[LearningResource]:
    """
    Sort resources by prerequisite dependencies.
    Resources whose prerequisites are met or scheduled earlier come first.
    """
    # Build adjacency graph: skill -> resources that teach it
    skill_to_resources: Dict[str, List[LearningResource]] = defaultdict(list)
    for r in resources:
        skill_to_resources[r.skill].append(r)
    
    # Build prerequisite graph between resources
    # Resource A depends on Resource B if A's prerequisites include B's skill
    resource_graph: Dict[str, Set[str]] = defaultdict(set)  # resource_id -> set of prerequisite resource_ids
    in_degree: Dict[str, int] = defaultdict(int)
    
    resource_by_id = {r.resource_id: r for r in resources}
    
    for r in resources:
        for prereq_skill in r.prerequisites:
            # Find resources that teach this prerequisite skill
            for prereq_resource in skill_to_resources.get(prereq_skill, []):
                if prereq_resource.resource_id != r.resource_id:
                    if r.resource_id not in resource_graph[prereq_resource.resource_id]:
                        resource_graph[prereq_resource.resource_id].add(r.resource_id)
                        in_degree[r.resource_id] += 1
    
    # Kahn's algorithm for topological sort
    queue = deque([r.resource_id for r in resources if in_degree[r.resource_id] == 0])
    sorted_ids = []
    
    while queue:
        current_id = queue.popleft()
        sorted_ids.append(current_id)
        
        for neighbor_id in resource_graph[current_id]:
            in_degree[neighbor_id] -= 1
            if in_degree[neighbor_id] == 0:
                queue.append(neighbor_id)
    
    # Check for cycles
    if len(sorted_ids) != len(resources):
        # Cycle detected - fall back to difficulty-based ordering
        return sorted(resources, key=lambda r: {"Beginner": 0, "Intermediate": 1, "Advanced": 2}[r.difficulty_level])
    
    return [resource_by_id[rid] for rid in sorted_ids]


def prioritize_skills_for_role(
    required_skills: Set[str],
    preferred_skills: Set[str],
    student_evidence: Dict[str, str],  # skill -> status
) -> List[tuple[str, int]]:
    """
    Prioritize skills for learning roadmap.
    
    Priority order per ARCHITECTURE.md:
    1. CONFIRMED_GAP required skills
    2. UNVERIFIED/SELF_REPORTED required skills
    3. UNKNOWN required skills
    4. Preferred skills (same sub-ordering)
    
    Returns list of (skill, priority) where lower priority = higher importance.
    """
    priority = 0
    result = []
    
    # Helper to get status or UNKNOWN
    def get_status(skill: str) -> str:
        return student_evidence.get(skill, "UNKNOWN")
    
    # 1. CONFIRMED_GAP required
    for skill in required_skills:
        if get_status(skill) == "CONFIRMED_GAP":
            result.append((skill, priority))
            priority += 1
    
    # 2. UNVERIFIED/SELF_REPORTED required
    for skill in required_skills:
        status = get_status(skill)
        if status in ("UNVERIFIED", "SELF_REPORTED"):
            result.append((skill, priority))
            priority += 1
    
    # 3. UNKNOWN required
    for skill in required_skills:
        if get_status(skill) == "UNKNOWN":
            result.append((skill, priority))
            priority += 1
    
    # 4. Preferred skills (same sub-ordering)
    for skill in preferred_skills:
        if get_status(skill) == "CONFIRMED_GAP":
            result.append((skill, priority))
            priority += 1
    
    for skill in preferred_skills:
        status = get_status(skill)
        if status in ("UNVERIFIED", "SELF_REPORTED"):
            result.append((skill, priority))
            priority += 1
    
    for skill in preferred_skills:
        if get_status(skill) == "UNKNOWN":
            result.append((skill, priority))
            priority += 1
    
    return result


def generate_roadmap(
    resources: List[LearningResource],
    required_skills: Set[str],
    preferred_skills: Set[str],
    student_evidence: Dict[str, str],
    hours_per_week: int = 10,
) -> List[RoadmapStep]:
    """Generate a prioritized, prerequisite-ordered learning roadmap."""
    # Filter resources to only those relevant to target skills
    target_skills = required_skills | preferred_skills
    relevant_resources = [r for r in resources if r.skill in target_skills]
    
    # Topological sort by prerequisites
    sorted_resources = topological_sort(relevant_resources, target_skills)
    
    # Prioritize skills
    skill_priorities = prioritize_skills_for_role(required_skills, preferred_skills, student_evidence)
    skill_to_priority = {skill: p for skill, p in skill_priorities}
    
    # Assign priority to resources (use skill priority, then difficulty)
    difficulty_order = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}
    
    def resource_sort_key(r: LearningResource):
        skill_prio = skill_to_priority.get(r.skill, 999)
        return (skill_prio, difficulty_order.get(r.difficulty_level, 999))
    
    sorted_resources.sort(key=resource_sort_key)
    
    # Generate steps with week estimates
    steps = []
    cumulative_hours = 0
    for resource in sorted_resources:
        cumulative_hours += resource.estimated_hours
        week = max(1, (cumulative_hours + hours_per_week - 1) // hours_per_week)
        priority = skill_to_priority.get(resource.skill, 999)
        steps.append(RoadmapStep(
            resource=resource,
            target_skill=resource.skill,
            priority=priority,
            week=week,
        ))
    
    return steps


class TestRoadmapPrerequisiteOrdering:
    """Test prerequisite-aware roadmap ordering."""
    
    def test_prerequisites_scheduled_before_dependents(self):
        """Resources with prerequisites must come after prerequisite resources."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
            LearningResource("res-013", "FastAPI", "Intermediate", ["Python"], 8, "Documentation"),
            LearningResource("res-004", "React", "Beginner", ["JavaScript"], 12, "Documentation"),
            LearningResource("res-002", "JavaScript", "Beginner", [], 14, "Documentation"),
        ]
        
        required = {"FastAPI", "React"}
        preferred = set()
        evidence = {}
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # Find positions
        python_pos = next(i for i, s in enumerate(roadmap) if s.resource.skill == "Python")
        fastapi_pos = next(i for i, s in enumerate(roadmap) if s.resource.skill == "FastAPI")
        js_pos = next(i for i, s in enumerate(roadmap) if s.resource.skill == "JavaScript")
        react_pos = next(i for i, s in enumerate(roadmap) if s.resource.skill == "React")
        
        assert python_pos < fastapi_pos, "Python must come before FastAPI"
        assert js_pos < react_pos, "JavaScript must come before React"
    
    def test_confirmed_gap_highest_priority(self):
        """CONFIRMED_GAP required skills must be highest priority."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
            LearningResource("res-013", "FastAPI", "Intermediate", ["Python"], 8, "Documentation"),
            LearningResource("res-064", "Docker", "Beginner", ["Linux"], 6, "Documentation"),
        ]
        
        required = {"Python", "FastAPI", "Docker"}
        preferred = set()
        evidence = {
            "Python": "DEMONSTRATED",
            "FastAPI": "UNKNOWN",
            "Docker": "CONFIRMED_GAP",  # Explicit gap
        }
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # Docker (CONFIRMED_GAP) should be first priority
        docker_step = next(s for s in roadmap if s.resource.skill == "Docker")
        fastapi_step = next(s for s in roadmap if s.resource.skill == "FastAPI")
        
        assert docker_step.priority < fastapi_step.priority
    
    def test_unverified_self_reported_before_unknown(self):
        """UNVERIFIED/SELF_REPORTED required before UNKNOWN required."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
            LearningResource("res-013", "FastAPI", "Intermediate", ["Python"], 8, "Documentation"),
            LearningResource("res-064", "Docker", "Beginner", ["Linux"], 6, "Documentation"),
        ]
        
        required = {"Python", "FastAPI", "Docker"}
        preferred = set()
        evidence = {
            "Python": "DEMONSTRATED",
            "FastAPI": "SELF_REPORTED",  # Unverified
            "Docker": "UNKNOWN",  # Unknown
        }
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        fastapi_step = next(s for s in roadmap if s.resource.skill == "FastAPI")
        docker_step = next(s for s in roadmap if s.resource.skill == "Docker")
        
        assert fastapi_step.priority < docker_step.priority
    
    def test_required_before_preferred(self):
        """Required skills must be prioritized over preferred skills."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
            LearningResource("res-004", "React", "Beginner", ["JavaScript"], 12, "Documentation"),
            LearningResource("res-003", "TypeScript", "Intermediate", ["JavaScript"], 8, "Documentation"),
        ]
        
        required = {"Python", "React"}
        preferred = {"TypeScript"}
        evidence = {
            "Python": "UNKNOWN",
            "React": "UNKNOWN",
            "TypeScript": "UNKNOWN",
        }
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # Required skills should have lower priority numbers
        python_step = next(s for s in roadmap if s.resource.skill == "Python")
        react_step = next(s for s in roadmap if s.resource.skill == "React")
        ts_step = next(s for s in roadmap if s.resource.skill == "TypeScript")
        
        assert python_step.priority < ts_step.priority
        assert react_step.priority < ts_step.priority
    
    def test_cycle_detection_fallback(self):
        """Cyclic prerequisites should fall back to difficulty ordering."""
        resources = [
            LearningResource("res-A", "SkillA", "Intermediate", ["SkillB"], 10, "Documentation"),
            LearningResource("res-B", "SkillB", "Intermediate", ["SkillA"], 10, "Documentation"),
        ]
        
        required = {"SkillA", "SkillB"}
        preferred = set()
        evidence = {}
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # Should still produce a valid roadmap (difficulty fallback)
        assert len(roadmap) == 2
        # Both are Intermediate, so order may vary but both present
        skills = {s.resource.skill for s in roadmap}
        assert skills == {"SkillA", "SkillB"}
    
    def test_week_estimation(self):
        """Week estimates should be based on cumulative hours."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
            LearningResource("res-013", "FastAPI", "Intermediate", ["Python"], 8, "Documentation"),
            LearningResource("res-064", "Docker", "Beginner", ["Linux"], 6, "Documentation"),
        ]
        
        required = {"Python", "FastAPI", "Docker"}
        preferred = set()
        evidence = {}
        
        roadmap = generate_roadmap(resources, required, preferred, evidence, hours_per_week=10)
        
        # Python (12h) -> week 2 (12/10 = 1.2 -> ceil = 2)
        # FastAPI (8h) -> cumulative 20h -> week 2
        # Docker (6h) -> cumulative 26h -> week 3
        python_step = next(s for s in roadmap if s.resource.skill == "Python")
        fastapi_step = next(s for s in roadmap if s.resource.skill == "FastAPI")
        docker_step = next(s for s in roadmap if s.resource.skill == "Docker")
        
        assert python_step.week >= 1
        assert fastapi_step.week >= python_step.week
        assert docker_step.week >= fastapi_step.week


class TestRoadmapEdgeCases:
    """Edge cases for roadmap generation."""
    
    def test_no_resources_for_skill(self):
        """Skills without resources should be noted in coverage_limitations."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
        ]
        
        required = {"Python", "Rust"}  # No Rust resource
        preferred = set()
        evidence = {}
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # Only Python resource should be in roadmap
        assert len(roadmap) == 1
        assert roadmap[0].resource.skill == "Python"
    
    def test_empty_resources(self):
        """Empty resource list should return empty roadmap."""
        roadmap = generate_roadmap([], {"Python"}, set(), {})
        assert roadmap == []
    
    def test_all_skills_verified_no_roadmap_needed(self):
        """If all required skills are verified, roadmap may be empty or only preferred."""
        resources = [
            LearningResource("res-001", "Python", "Beginner", [], 12, "Documentation"),
            LearningResource("res-004", "React", "Beginner", ["JavaScript"], 12, "Documentation"),
        ]
        
        required = {"Python"}
        preferred = {"React"}
        evidence = {"Python": "DEMONSTRATED", "React": "UNKNOWN"}
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # Only React (preferred, UNKNOWN) should be in roadmap
        assert len(roadmap) == 1
        assert roadmap[0].resource.skill == "React"
    
    def test_difficulty_ordering_within_same_priority(self):
        """Within same priority, Beginner before Intermediate before Advanced."""
        resources = [
            LearningResource("res-A", "SkillA", "Advanced", [], 10, "Documentation"),
            LearningResource("res-B", "SkillB", "Beginner", [], 10, "Documentation"),
            LearningResource("res-C", "SkillC", "Intermediate", [], 10, "Documentation"),
        ]
        
        required = {"SkillA", "SkillB", "SkillC"}
        preferred = set()
        evidence = {s: "UNKNOWN" for s in required}
        
        roadmap = generate_roadmap(resources, required, preferred, evidence)
        
        # All same priority (UNKNOWN required), so difficulty should order them
        skills_in_order = [s.resource.skill for s in roadmap]
        assert skills_in_order == ["SkillB", "SkillC", "SkillA"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
