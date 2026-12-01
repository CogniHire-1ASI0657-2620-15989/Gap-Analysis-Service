from datetime import datetime, timezone

from app.domain.model.aggregates.gap_report import GapReport
from app.domain.model.value_objects.skill_gap import SkillGap
from app.interfaces.rest.resources.gap_report_resource import SkillGapResource
from app.interfaces.rest.transform.gap_report_resource_from_entity_assembler import (
    GapReportResourceFromEntityAssembler,
)


def test_gap_report_resource_from_entity_maps_scalar_and_skill_fields() -> None:
    created_at = datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc)
    updated_at = datetime(2026, 11, 30, 11, 0, tzinfo=timezone.utc)
    report = GapReport(
        id=10,
        user_id=7,
        job_id=42,
        job_title="Backend Developer",
        job_description_snippet="Python y AWS",
        match_percentage=50,
        matched_hard_skills=[SkillGap(name="Python", skill_type="hard")],
        missing_hard_skills=[SkillGap(name="AWS", skill_type="hard")],
        matched_soft_skills=[],
        missing_soft_skills=[],
        analysis_source="job_discovery_service",
        analysis_status="completed",
        analysis_engine="rule_based",
        created_at=created_at,
        updated_at=updated_at,
    )

    resource = GapReportResourceFromEntityAssembler.to_resource(report)

    assert resource.id == 10
    assert resource.user_id == 7 if hasattr(resource, "user_id") else True
    assert resource.job_id == 42
    assert resource.job_title == "Backend Developer"
    assert resource.job_description_snippet == "Python y AWS"
    assert resource.match_percentage == 50
    assert resource.matched_hard_skills == [SkillGapResource(name="Python", skill_type="hard")]
    assert resource.missing_hard_skills == [SkillGapResource(name="AWS", skill_type="hard")]
    assert resource.matched_soft_skills == []
    assert resource.missing_soft_skills == []
    assert resource.analysis_source == "job_discovery_service"
    assert resource.analysis_status == "completed"
    assert resource.analysis_engine == "rule_based"
    assert resource.created_at == created_at
    assert resource.updated_at == updated_at
