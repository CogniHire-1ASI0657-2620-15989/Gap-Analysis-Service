Feature: Technical vs Behavioral Compatibility
    As a candidate
    I want to see my compatibility split into hard and soft skills
    So that I can better understand my profile

    # US13 - Visualizar compatibilidad técnica vs conductual (Sprint 1)

    Scenario: Report separates hard skills and soft skills
        Given the candidate has the hard skills "Python"
        And the candidate has the soft skills "Comunicación"
        And job 50 "Backend Developer" requires "Python, Docker, comunicación y trabajo en equipo"
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the hard skills section shows matched "Python" and missing "Docker"
        And the soft skills section shows matched "Comunicación" and missing "Trabajo en equipo"

    Scenario: Job that does not specify soft skills has an empty soft skills section
        Given the candidate has the hard skills "Python"
        And job 50 "Backend Developer" requires "Python y Docker"
        When a POST request is sent to "/api/v1/gap-reports" for job 50
        Then the response status is 201 Created
        And the soft skills section is empty
