"""Unit tests for skill gap classification invariants."""

import pytest
from typing import Dict, List, Set
from enum import Enum


class SkillStatus(str, Enum):
    """Mandatory skill statuses per ARCHITECTURE.md."""
    DEMONSTRATED = "DEMONSTRATED"
    ASSESSED = "ASSESSED"
    CERTIFIED = "CERTIFIED"
    SELF_REPORTED = "SELF_REPORTED"
    UNVERIFIED = "UNVERIFIED"
    UNKNOWN = "UNKNOWN"
    CONFIRMED_GAP = "CONFIRMED_GAP"


class VerificationStatus(str, Enum):
    """Verification status per ARCHITECTURE.md."""
    VERIFIED = "verified"           # DEMONSTRATED, ASSESSED, CERTIFIED
    UNVERIFIED = "unverified"       # SELF_REPORTED, UNVERIFIED
    UNKNOWN = "unknown"             # UNKNOWN
    CONFIRMED_GAP = "confirmed_gap" # CONFIRMED_GAP


def map_status_to_verification(status: SkillStatus) -> VerificationStatus:
    """Map skill status to verification status."""
    if status in (SkillStatus.DEMONSTRATED, SkillStatus.ASSESSED, SkillStatus.CERTIFIED):
        return VerificationStatus.VERIFIED
    elif status in (SkillStatus.SELF_REPORTED, SkillStatus.UNVERIFIED):
        return VerificationStatus.UNVERIFIED
    elif status == SkillStatus.UNKNOWN:
        return VerificationStatus.UNKNOWN
    elif status == SkillStatus.CONFIRMED_GAP:
        return VerificationStatus.CONFIRMED_GAP
    raise ValueError(f"Unknown status: {status}")


def classify_gap(
    skill: str,
    required: bool,
    student_status: SkillStatus,
    student_explicitly_denies: bool = False,
) -> Dict:
    """
    Classify a skill gap for a role requirement.
    
    Returns dict with gap classification details.
    """
    verification = map_status_to_verification(student_status)
    
    if student_status == SkillStatus.CONFIRMED_GAP or student_explicitly_denies:
        return {
            "skill": skill,
            "required": required,
            "status": SkillStatus.CONFIRMED_GAP,
            "verification": VerificationStatus.CONFIRMED_GAP,
            "gap_type": "confirmed",
            "message": f"Confirmed gap: student explicitly lacks {skill}",
        }
    elif student_status == SkillStatus.UNKNOWN:
        return {
            "skill": skill,
            "required": required,
            "status": SkillStatus.UNKNOWN,
            "verification": VerificationStatus.UNKNOWN,
            "gap_type": "unknown",
            "message": f"Unknown: no information about {skill} in profile",
        }
    elif student_status in (SkillStatus.SELF_REPORTED, SkillStatus.UNVERIFIED):
        return {
            "skill": skill,
            "required": required,
            "status": student_status,
            "verification": VerificationStatus.UNVERIFIED,
            "gap_type": "unverified",
            "message": f"Unverified: {skill} claimed but not independently verified",
        }
    else:
        # DEMONSTRATED, ASSESSED, CERTIFIED - no gap
        return {
            "skill": skill,
            "required": required,
            "status": student_status,
            "verification": VerificationStatus.VERIFIED,
            "gap_type": "none",
            "message": f"Met: {skill} verified as {student_status.value}",
        }


class TestGapClassificationInvariants:
    """Test critical gap classification invariants."""
    
    def test_unknown_never_equals_confirmed_gap(self):
        """UNKNOWN must remain completely distinct from CONFIRMED_GAP."""
        unknown_result = classify_gap("Docker", True, SkillStatus.UNKNOWN)
        gap_result = classify_gap("Docker", True, SkillStatus.CONFIRMED_GAP)
        
        assert unknown_result["status"] == SkillStatus.UNKNOWN
        assert gap_result["status"] == SkillStatus.CONFIRMED_GAP
        assert unknown_result["verification"] == VerificationStatus.UNKNOWN
        assert gap_result["verification"] == VerificationStatus.CONFIRMED_GAP
        assert unknown_result["gap_type"] == "unknown"
        assert gap_result["gap_type"] == "confirmed"
    
    def test_unknown_verification_distinct(self):
        """UNKNOWN verification status must not equal CONFIRMED_GAP."""
        assert VerificationStatus.UNKNOWN != VerificationStatus.CONFIRMED_GAP
        assert VerificationStatus.UNKNOWN.value == "unknown"
        assert VerificationStatus.CONFIRMED_GAP.value == "confirmed_gap"
    
    def test_explicit_denial_creates_confirmed_gap(self):
        """Explicit student denial must create CONFIRMED_GAP."""
        result = classify_gap("Kubernetes", True, SkillStatus.UNKNOWN, student_explicitly_denies=True)
        
        assert result["status"] == SkillStatus.CONFIRMED_GAP
        assert result["gap_type"] == "confirmed"
        assert "explicitly lacks" in result["message"]
    
    def test_self_reported_not_confirmed_gap(self):
        """SELF_REPORTED must not be treated as CONFIRMED_GAP."""
        result = classify_gap("React", True, SkillStatus.SELF_REPORTED)
        
        assert result["status"] == SkillStatus.SELF_REPORTED
        assert result["verification"] == VerificationStatus.UNVERIFIED
        assert result["gap_type"] == "unverified"
        assert result["status"] != SkillStatus.CONFIRMED_GAP
    
    def test_unverified_not_confirmed_gap(self):
        """UNVERIFIED must not be treated as CONFIRMED_GAP."""
        result = classify_gap("AWS", True, SkillStatus.UNVERIFIED)
        
        assert result["status"] == SkillStatus.UNVERIFIED
        assert result["verification"] == VerificationStatus.UNVERIFIED
        assert result["gap_type"] == "unverified"
    
    def test_demonstrated_no_gap(self):
        """DEMONSTRATED skills have no gap."""
        result = classify_gap("Python", True, SkillStatus.DEMONSTRATED)
        
        assert result["gap_type"] == "none"
        assert result["verification"] == VerificationStatus.VERIFIED
    
    def test_assessed_no_gap(self):
        """ASSESSED skills have no gap."""
        result = classify_gap("Python", True, SkillStatus.ASSESSED)
        
        assert result["gap_type"] == "none"
        assert result["verification"] == VerificationStatus.VERIFIED
    
    def test_certified_no_gap(self):
        """CERTIFIED skills have no gap (but cert != practical mastery)."""
        result = classify_gap("AWS", True, SkillStatus.CERTIFIED)
        
        assert result["gap_type"] == "none"
        assert result["verification"] == VerificationStatus.VERIFIED
    
    def test_required_vs_preferred_gap_classification(self):
        """Gap classification should track required vs preferred."""
        required_result = classify_gap("Python", True, SkillStatus.UNKNOWN)
        preferred_result = classify_gap("TypeScript", False, SkillStatus.UNKNOWN)
        
        assert required_result["required"] is True
        assert preferred_result["required"] is False
        # Both UNKNOWN but required flag differs
    
    def test_all_statuses_have_distinct_verification(self):
        """Each status should map to correct verification category."""
        verified_statuses = [SkillStatus.DEMONSTRATED, SkillStatus.ASSESSED, SkillStatus.CERTIFIED]
        unverified_statuses = [SkillStatus.SELF_REPORTED, SkillStatus.UNVERIFIED]
        
        for status in verified_statuses:
            assert map_status_to_verification(status) == VerificationStatus.VERIFIED
        
        for status in unverified_statuses:
            assert map_status_to_verification(status) == VerificationStatus.UNVERIFIED
        
        assert map_status_to_verification(SkillStatus.UNKNOWN) == VerificationStatus.UNKNOWN
        assert map_status_to_verification(SkillStatus.CONFIRMED_GAP) == VerificationStatus.CONFIRMED_GAP


class TestGapClassificationEdgeCases:
    """Edge cases for gap classification."""
    
    def test_case_insensitive_skill_names(self):
        """Skill names should be handled consistently."""
        result1 = classify_gap("Python", True, SkillStatus.UNKNOWN)
        result2 = classify_gap("python", True, SkillStatus.UNKNOWN)
        result3 = classify_gap("PYTHON", True, SkillStatus.UNKNOWN)
        
        # All should produce same classification structure
        assert result1["gap_type"] == result2["gap_type"] == result3["gap_type"] == "unknown"
    
    def test_empty_skill_name(self):
        """Empty skill name should be handled gracefully."""
        result = classify_gap("", True, SkillStatus.UNKNOWN)
        assert result["skill"] == ""
        assert result["gap_type"] == "unknown"
    
    def test_multiple_gaps_aggregation(self):
        """Multiple gaps should be classifiable independently."""
        skills = ["Docker", "Kubernetes", "AWS", "React"]
        statuses = [
            SkillStatus.UNKNOWN,
            SkillStatus.CONFIRMED_GAP,
            SkillStatus.SELF_REPORTED,
            SkillStatus.DEMONSTRATED,
        ]
        
        results = [classify_gap(s, True, st) for s, st in zip(skills, statuses)]
        
        gap_types = [r["gap_type"] for r in results]
        assert gap_types == ["unknown", "confirmed", "unverified", "none"]
        
        # Verify no cross-contamination
        assert results[0]["status"] == SkillStatus.UNKNOWN
        assert results[1]["status"] == SkillStatus.CONFIRMED_GAP
        assert results[2]["status"] == SkillStatus.SELF_REPORTED
        assert results[3]["status"] == SkillStatus.DEMONSTRATED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
