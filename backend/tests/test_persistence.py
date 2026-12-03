from fastapi.testclient import TestClient
import pytest
from pymongo.errors import DuplicateKeyError, PyMongoError

from app import main
from app.auth.security import create_access_token
from app.database import repository


class FakeCursor:
    def __init__(self, records):
        self.records = records

    def sort(self, field, direction):
        self.records.sort(
            key=lambda item: item.get(field),
            reverse=(direction == -1),
        )
        return self

    def limit(self, count):
        self.records = self.records[:count]
        return self

    def __iter__(self):
        return iter(self.records)


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeCollection:
    def __init__(self, fail_insert=False, fail_find=False, duplicate_on_insert=False):
        self.records = []
        self.indexes = []
        self.fail_insert = fail_insert
        self.fail_find = fail_find
        self.duplicate_on_insert = duplicate_on_insert

    def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))

    def insert_one(self, document):
        if self.duplicate_on_insert:
            raise DuplicateKeyError("duplicate key")
        if self.fail_insert:
            raise PyMongoError("insert failure")
        saved_document = document.copy()
        saved_document["_id"] = f"fake-mongodb-id-{len(self.records) + 1}"
        self.records.append(saved_document)
        return FakeInsertResult(saved_document["_id"])

    def find(self, query):
        if self.fail_find:
            raise PyMongoError("find failure")
        records = [
            record.copy()
            for record in self.records
            if all(record.get(k) == v for k, v in query.items())
        ]
        return FakeCursor(records)

    def find_one(self, query):
        if self.fail_find:
            raise PyMongoError("find_one failure")
        for record in self.records:
            if all(record.get(k) == v for k, v in query.items()):
                return record.copy()
        return None


def sample_research(research_id="test-123"):
    return {
        "research_id": research_id,
        "question": "Impact of AI in healthcare",
        "status": "completed",
        "research_plan": {"objective": "Assess AI impact"},
        "sources": [{"title": "Source 1", "url": "https://example.com"}],
        "verified_sources": [{"title": "Source 1", "url": "https://example.com"}],
        "verification_notes": [],
        "analysis": {"content": "AI improves healthcare."},
        "final_report": "Sample research report",
        "errors": [],
    }


def test_save_research_run_and_creates_indexes(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": collection})

    result = repository.save_research_run(
        sample_research(),
        "Analyst@Example.com",
        "Analyst",
    )

    assert result["research_id"] == "test-123"
    assert result["user_email"] == "analyst@example.com"
    assert result["user_role"] == "analyst"
    assert len(collection.records) == 1
    assert len(collection.indexes) == 2
    assert collection.indexes[0][1].get("unique") is True


def test_get_user_research_and_single_run(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": collection})

    repository.save_research_run(sample_research("run-1"), "analyst@example.com", "analyst")

    records = repository.get_user_research("analyst@example.com")
    assert len(records) == 1
    assert records[0]["question"] == "Impact of AI in healthcare"

    single = repository.get_research_run_by_id("run-1", "analyst@example.com")
    assert single is not None
    assert single["research_id"] == "run-1"


def test_research_history_and_detail_are_user_isolated(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": collection})

    repository.save_research_run(sample_research("run-owner"), "analyst@example.com", "analyst")

    assert repository.get_user_research("other@example.com") == []
    assert repository.get_research_run_by_id("run-owner", "other@example.com") is None
    assert repository.get_research_run_by_id("run-owner", "admin@example.com", allow_all=True) is not None


def test_save_fails_without_database(monkeypatch):
    monkeypatch.setattr(repository, "get_database", lambda: None)

    with pytest.raises(RuntimeError):
        repository.save_research_run(sample_research(), "analyst@example.com", "analyst")


def test_save_fails_without_research_id(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": collection})

    research = sample_research()
    research.pop("research_id")

    with pytest.raises(ValueError):
        repository.save_research_run(research, "analyst@example.com", "analyst")


@pytest.mark.parametrize("bad_id", ["", "   ", "ab", "bad id!", "../etc/passwd"])
def test_invalid_research_id_rejected(monkeypatch, bad_id):
    collection = FakeCollection()
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": collection})

    with pytest.raises(ValueError, match="Invalid research ID"):
        repository.get_research_run_by_id(bad_id, "analyst@example.com")


def test_persistence_failures_raise_runtime_or_value_error(monkeypatch):
    failing_insert = FakeCollection(fail_insert=True)
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": failing_insert})
    with pytest.raises(RuntimeError, match="Unable to save research"):
        repository.save_research_run(sample_research(), "analyst@example.com", "analyst")

    duplicate_insert = FakeCollection(duplicate_on_insert=True)
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": duplicate_insert})
    with pytest.raises(ValueError, match="already exists"):
        repository.save_research_run(sample_research(), "analyst@example.com", "analyst")

    failing_find = FakeCollection(fail_find=True)
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": failing_find})
    with pytest.raises(RuntimeError, match="Unable to retrieve research history"):
        repository.get_user_research("analyst@example.com")
    with pytest.raises(RuntimeError, match="Unable to retrieve research run"):
        repository.get_research_run_by_id("run-1", "analyst@example.com")


def test_research_api_persists_and_isolates_runs(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(main, "connect_database", lambda: True)
    monkeypatch.setattr(main, "close_database", lambda: None)
    monkeypatch.setattr(repository, "get_database", lambda: {"research_runs": collection})

    from app.routes import research as research_route

    monkeypatch.setattr(
        research_route,
        "run_research",
        lambda q: sample_research("run-api-1") | {"question": q},
    )

    analyst_token = create_access_token({"sub": "analyst@example.com", "role": "analyst"})
    other_analyst_token = create_access_token({"sub": "other@example.com", "role": "analyst"})
    admin_token = create_access_token({"sub": "admin@example.com", "role": "admin"})

    with TestClient(main.app) as client:
        run_resp = client.post(
            "/api/research/run",
            json={"question": "Impact of solar storage on grid reliability"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert run_resp.status_code == 200
        body = run_resp.json()
        assert body["saved"] is True
        assert body["research_id"] == "run-api-1"

        hist_resp = client.get(
            "/api/research/history",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert hist_resp.status_code == 200
        assert hist_resp.json()["total"] == 1

        detail_owner = client.get(
            "/api/research/run-api-1",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert detail_owner.status_code == 200

        detail_other = client.get(
            "/api/research/run-api-1",
            headers={"Authorization": f"Bearer {other_analyst_token}"},
        )
        assert detail_other.status_code == 404

        detail_admin = client.get(
            "/api/research/run-api-1",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert detail_admin.status_code == 200

        bad_id_resp = client.get(
            "/api/research/!!",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert bad_id_resp.status_code == 400


def test_research_api_returns_503_when_database_unavailable(monkeypatch):
    monkeypatch.setattr(main, "connect_database", lambda: False)
    monkeypatch.setattr(main, "close_database", lambda: None)
    monkeypatch.setattr(repository, "get_database", lambda: None)

    analyst_token = create_access_token({"sub": "analyst@example.com", "role": "analyst"})

    with TestClient(main.app) as client:
        hist_resp = client.get(
            "/api/research/history",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert hist_resp.status_code == 503
