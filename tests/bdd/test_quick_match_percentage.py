from pathlib import Path

from pytest_bdd import parsers, scenarios, then

from conftest import as_list, names

scenarios(str(Path(__file__).parent / "features" / "quick_match_percentage.feature"))


@then(parsers.re(r'the missing hard skills are "(?P<skills>[^"]*)"'))
def missing_hard(response, skills):
    assert names(response.json()["missing_hard_skills"]) == as_list(skills)
