from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then

from conftest import as_list, headers, names

scenarios(str(Path(__file__).parent / "features" / "skill_gap_analysis.feature"))


@given("the LLM provider is unavailable")
def llm_down(world):
    world.llm.down = True


@given(parsers.re(r"the gap report for job (?P<job>\d+) was already generated"))
def report_generated(client, job):
    assert client.post("/api/v1/gap-reports", json={"job_id": int(job)}, headers=headers()).status_code == 201


@then(parsers.re(r'the missing hard skills are "(?P<skills>[^"]*)"'))
def missing_hard(response, skills):
    assert names(response.json()["missing_hard_skills"]) == as_list(skills)


@then(parsers.re(r'the matched hard skills are "(?P<skills>[^"]*)"'))
def matched_hard(response, skills):
    assert names(response.json()["matched_hard_skills"]) == as_list(skills)


@then(parsers.re(r'a "gap_report.generated" event is published for job (?P<job>\d+)'))
def event_published(world, job):
    assert [report.job_id for report in world.publisher.published] == [int(job)]


@then(parsers.re(r'the analysis engine is "(?P<engine>[^"]+)"'))
def engine_is(response, engine):
    assert response.json()["analysis_engine"] == engine


@then(parsers.re(r"the candidate has exactly (?P<count>\d+) gap report"))
def report_count(client, count):
    assert len(client.get("/api/v1/gap-reports", headers=headers()).json()) == int(count)


@then(parsers.re(r'a GET request to "(?P<path>[^"]+)" returns a match percentage of (?P<pct>\d+)%'))
def cached_report_updated(client, path, pct):
    # El GET lee primero de Redis: verifica que el cache se invalidó tras regenerar.
    assert client.get(path, headers=headers()).json()["match_percentage"] == int(pct)
