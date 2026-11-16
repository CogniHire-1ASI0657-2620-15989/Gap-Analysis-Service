Feature: Deep Skill Gap Analysis
    As a candidate
    I want the system to analyze the job text and list exactly which skills I am missing
    So that I know my blind spots

    # US12 - Análisis profundo de brechas (Sprint 1 y 2) - GAP-02..GAP-06

    Scenario: List the missing technical skills of a job
        Given the candidate has the hard skills "Python, AWS"
        And job 50 "Backend Developer" requires "Python, Docker y AWS"
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the missing hard skills are "Docker"
        And the matched hard skills are "Python, AWS"
        And a "gap_report.generated" event is published for job 50

    Scenario: Job without analyzable requirements is flagged instead of showing a misleading 0%
        Given the candidate has the hard skills "Python"
        And job 60 "Especialista" requires "Una posición con requisitos no estructurados"
        When a POST request is sent to "/api/v1/gap-reports" for job 60
        Then the response status is 201 Created
        And the analysis status is "insufficient_job_data"
        And the match percentage is 0%

    Scenario: Attempt to analyze a job that does not exist
        Given the candidate has the hard skills "Python"
        When a POST request is sent to "/api/v1/gap-reports" for job 999
        Then the response status is 404 Not Found
        And the response body contains the message "Job offer not found."

    Scenario: LLM provider timeout falls back to the rule-based strategy
        Given the candidate has the hard skills "Python"
        And job 50 "Backend Developer" requires "Python y Docker"
        And the LLM provider is unavailable
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the analysis engine is "rule_based_fallback"
        And the missing hard skills are "Docker"

    Scenario: Regenerating the analysis updates the existing report instead of duplicating it
        Given job 50 "Backend Developer" requires "Python y Docker"
        And the candidate has the hard skills "Python"
        And the gap report for job 50 was already generated
        And the candidate has the hard skills "Python, Docker"
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the match percentage is 100%
        And the candidate has exactly 1 gap report
        And a GET request to "/api/v1/gap-reports/50" returns a match percentage of 100%
