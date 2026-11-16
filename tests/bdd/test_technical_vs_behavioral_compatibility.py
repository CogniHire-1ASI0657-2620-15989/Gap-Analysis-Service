from pathlib import Path

from pytest_bdd import parsers, scenarios, then

from conftest import as_list, names

scenarios(str(Path(__file__).parent / "features" / "technical_vs_behavioral_compatibility.feature"))


@then(parsers.re(r'the (?P<kind>hard|soft) skills section shows matched "(?P<matched>[^"]*)" and missing "(?P<missing>[^"]*)"'))
def section(response, kind, matched, missing):
    body = response.json()
    assert names(body[f"matched_{kind}_skills"]) == as_list(matched)
    assert names(body[f"missing_{kind}_skills"]) == as_list(missing)


@then("the soft skills section is empty")
def soft_empty(response):
    body = response.json()
    assert body["matched_soft_skills"] == [] and body["missing_soft_skills"] == []
