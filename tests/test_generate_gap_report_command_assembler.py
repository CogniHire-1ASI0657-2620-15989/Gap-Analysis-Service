from app.domain.model.commands.generate_gap_report_command import GenerateGapReportCommand
from app.interfaces.rest.resources.generate_gap_report_resource import GenerateGapReportResource
from app.interfaces.rest.transform.generate_gap_report_command_from_resource_assembler import (
    GenerateGapReportCommandFromResourceAssembler,
)


def test_generate_gap_report_command_from_resource_maps_user_and_job() -> None:
    command = GenerateGapReportCommandFromResourceAssembler.to_command(
        7,
        GenerateGapReportResource(job_id=42),
    )

    assert command == GenerateGapReportCommand(user_id=7, job_id=42)
