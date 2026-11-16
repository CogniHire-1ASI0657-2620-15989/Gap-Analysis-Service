Feature: Quick Match Percentage
    As a candidate
    I want to see a compatibility percentage for each job
    So that I can quickly identify the most viable ones

    # US11 - Ver porcentaje de Match rápido (Sprint 1) - GAP-01

    Scenario: Calculate the match percentage between the profile and a job
        Given the candidate has the hard skills "Python"
        And job 50 "Backend Developer" requires "Python, Docker, AWS y trabajo en equipo"
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the match percentage is 25%
        And the analysis status is "completed"

    Scenario: Candidate without registered skills gets 0% and every requirement as a gap
        Given the candidate has not registered any skills
        And job 50 "Backend Developer" requires "Python y Docker"
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the match percentage is 0%
        And the missing hard skills are "Python, Docker"
