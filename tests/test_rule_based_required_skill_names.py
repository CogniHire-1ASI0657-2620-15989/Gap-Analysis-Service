from app.application.ports.identity_profile_client import CandidateProfile
from app.application.ports.job_offer_client import JobOffer
from app.domain.model.entities.skill_definition import SkillDefinition
from app.domain.model.value_objects.skill_gap import SkillGap
from app.infrastructure.matching.rule_based_skill_strategy import RuleBasedSkillStrategy


def test_uses_required_skill_names_when_provided() -> None:
    catalog = [
        SkillDefinition(1, "Python", "hard", ["python"]),
        SkillDefinition(2, "FastAPI", "hard", ["fastapi"]),
        SkillDefinition(3, "AWS", "hard", ["aws"]),
    ]
    profile = CandidateProfile(user_id=1, hard_skills=[{"name": "Python"}], soft_skills=[])
    job = JobOffer(1, "Data Analyst", "Excel y reportes")

    result = RuleBasedSkillStrategy().calculate(profile, job, catalog, ["Python", "AWS"])

    assert result.match_percentage == 50
    assert result.matched_hard_skills == [SkillGap(name="Python", skill_type="hard")]
    assert result.missing_hard_skills == [SkillGap(name="AWS", skill_type="hard")]
    assert result.analysis_status == "completed"
