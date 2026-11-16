"""Soporte común de los tests BDD del Gap Analysis Service (ningún archivo de app/ se modifica).

El microservicio se prueba por su API HTTP real (/api/v1/gap-reports) con el servicio de aplicación,
la estrategia por reglas (RuleBasedSkillStrategy) y el dominio reales. Se sustituyen por fakes en
memoria los puertos que salen del proceso: Identity, Job Discovery, LLM (Groq), PostgreSQL,
Redis y RabbitMQ. settings.py ejecuta load_dotenv(): por eso se fuerzan aquí las variables y se
anula GROQ_API_KEY, para que ningún escenario llame a servicios reales.
"""
import os
from datetime import datetime, timezone
from types import SimpleNamespace

for key, value in {"DATABASE_URL": "postgresql+asyncpg://test", "IDENTITY_SERVICE_URL": "http://identity.test",
                   "JOB_DISCOVERY_SERVICE_URL": "http://jobs.test", "GATEWAY_USER_ID_HEADER": "X-User-Id",
                   "INTERNAL_API_KEY": "test-key", "GROQ_API_KEY": "", "REDIS_URL": "", "RABBITMQ_URL": ""}.items():
    os.environ[key] = value

import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, then, when

from app.application.internal.command_services.default_gap_analysis_command_service import DefaultGapAnalysisCommandService
from app.application.internal.query_service.default_gap_analysis_query_service import DefaultGapAnalysisQueryService
from app.application.ports.identity_profile_client import CandidateProfile
from app.application.ports.job_offer_client import JobOffer
from app.application.ports.llm_skill_extractor import LlmUnavailable
from app.dependencies import get_db_session, get_gap_report_publisher, get_redis_cache
from app.domain.model.entities.skill_definition import SkillDefinition
from app.infrastructure.matching.rule_based_skill_strategy import RuleBasedSkillStrategy
from app.interfaces.rest.controller import gap_analysis_controller as controller
from app.main import app

USER_ID = 1

# Subconjunto del catálogo sembrado por la migración 20260929_02.
CATALOG = [
    SkillDefinition(1, "Python", "hard", ["python"]),
    SkillDefinition(2, "Docker", "hard", ["docker", "contenedores"]),
    SkillDefinition(3, "AWS", "hard", ["aws", "amazon web services"]),
    SkillDefinition(4, "C#", "hard", ["c#", "csharp", ".net"]),
    SkillDefinition(5, "Comunicación", "soft", ["comunicación", "comunicacion", "communication"]),
    SkillDefinition(6, "Trabajo en equipo", "soft", ["trabajo en equipo", "teamwork"]),
]


def headers(user_id: int = USER_ID) -> dict:
    return {"X-User-Id": str(user_id), "X-Internal-Api-Key": "test-key"}


# ---------- Fakes de los puertos externos ----------
class FakeIdentity:
    def __init__(self):
        self.hard_skills: list[str] = []
        self.soft_skills: list[str] = []

    async def get_job_profile(self, user_id):
        return CandidateProfile(user_id, [{"name": s} for s in self.hard_skills], [{"name": s} for s in self.soft_skills])


class FakeJobs:
    def __init__(self):
        self.jobs: dict[int, JobOffer] = {}

    async def get_job(self, user_id, job_id):
        if job_id not in self.jobs:
            raise ValueError("Job offer not found.")
        return self.jobs[job_id]


class FakeLlm:
    """Simula Groq: por defecto devuelve None para que decida la estrategia por reglas."""

    def __init__(self):
        self.down = False

    async def extract_required_skills(self, job, catalog):
        if self.down:
            raise LlmUnavailable("timeout")
        text = f"{job.title} {job.description_snippet or ''}".lower()
        return [skill.name for skill in catalog if any(alias in text for alias in skill.aliases)]


class FakeCatalog:
    async def list_active(self):
        return CATALOG


class FakeReportRepo:
    """Indexa por id como la tabla real: si el servicio no reutiliza el id existente, se duplica el reporte."""

    def __init__(self):
        self.reports = {}

    async def upsert(self, report):
        if report.id is None:
            report.id = len(self.reports) + 1
        self.reports[report.id] = report
        return report

    async def find_by_user_and_job(self, user_id, job_id):
        return next((r for r in self.reports.values() if (r.user_id, r.job_id) == (user_id, job_id)), None)

    async def find_by_user(self, user_id):
        return [r for r in self.reports.values() if r.user_id == user_id]


class InMemoryJsonCache:
    def __init__(self):
        self.store = {}

    async def get(self, key):
        return self.store.get(key)

    async def set(self, key, value, ttl_seconds):
        self.store[key] = value

    async def delete(self, key):
        self.store.pop(key, None)

    async def close(self): ...


class FakePublisher:
    """Simula el publicador RabbitMQ del evento gap_report.generated."""

    def __init__(self):
        self.published = []

    async def publish(self, report):
        self.published.append(report)

    async def close(self): ...


@pytest.fixture
def world():
    return SimpleNamespace(identity=FakeIdentity(), jobs=FakeJobs(), llm=FakeLlm(), reports=FakeReportRepo(),
                           cache=InMemoryJsonCache(), publisher=FakePublisher())


@pytest.fixture
def client(world, monkeypatch):
    from app.infrastructure.configuration.settings import get_settings
    get_settings.cache_clear()

    async def commit(): ...

    async def fake_session():
        yield None

    app.dependency_overrides[get_db_session] = fake_session
    app.dependency_overrides[get_redis_cache] = lambda: world.cache
    app.dependency_overrides[get_gap_report_publisher] = lambda: world.publisher
    monkeypatch.setattr(controller, "get_gap_analysis_command_service",
                        lambda s: DefaultGapAnalysisCommandService(world.identity, world.jobs, RuleBasedSkillStrategy(),
                                                                   world.reports, FakeCatalog(), commit, world.llm))
    monkeypatch.setattr(controller, "get_gap_analysis_query_service",
                        lambda s: DefaultGapAnalysisQueryService(world.reports))
    yield TestClient(app)
    app.dependency_overrides.clear()
    get_settings.cache_clear()


# ---------- Steps compartidos ----------
@given(parsers.re(r'the candidate has the hard skills "(?P<skills>[^"]*)"'))
def candidate_hard_skills(world, skills):
    world.identity.hard_skills = [s.strip() for s in skills.split(",") if s.strip()]


@given(parsers.re(r'the candidate has the soft skills "(?P<skills>[^"]*)"'))
def candidate_soft_skills(world, skills):
    world.identity.soft_skills = [s.strip() for s in skills.split(",") if s.strip()]


@given("the candidate has not registered any skills")
def candidate_without_skills(world):
    world.identity.hard_skills, world.identity.soft_skills = [], []


@given(parsers.re(r'job (?P<job>\d+) "(?P<title>[^"]+)" requires "(?P<description>[^"]*)"'))
def job_requires(world, job, title, description):
    world.jobs.jobs[int(job)] = JobOffer(int(job), title, description)


@when(parsers.re(r'a POST request is sent to "/api/v1/gap-reports" for job (?P<job>\d+)'), target_fixture="response")
def generate(client, job):
    return client.post("/api/v1/gap-reports", json={"job_id": int(job)}, headers=headers())


@then(parsers.re(r"the response status is (?P<code>\d+) .+"))
def status_is(response, code):
    assert response.status_code == int(code), response.text


@then(parsers.re(r'the response body contains the message "(?P<message>[^"]+)"'))
def message_is(response, message):
    assert message in str(response.json().get("detail"))


@then(parsers.re(r"the match percentage is (?P<pct>\d+)%"))
def match_is(response, pct):
    assert response.json()["match_percentage"] == int(pct)


@then(parsers.re(r'the analysis status is "(?P<status>[^"]+)"'))
def analysis_status(response, status):
    assert response.json()["analysis_status"] == status


def names(items: list[dict]) -> list[str]:
    return [item["name"] for item in items]


def as_list(value: str) -> list[str]:
    return [s.strip() for s in value.split(",") if s.strip()]
