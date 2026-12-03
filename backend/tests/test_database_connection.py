from pymongo.errors import ServerSelectionTimeoutError

from app.database import connection


class FakeMongoClient:
    def __init__(self, fail_ping=False):
        self.admin = self
        self.fail_ping = fail_ping
        self.closed = False

    def command(self, name):
        if self.fail_ping:
            raise ServerSelectionTimeoutError("server unavailable")
        return {"ok": 1}

    def __getitem__(self, name):
        return self

    def close(self):
        self.closed = True


def test_connection_failure_closes_client_and_leaves_database_unavailable(
    monkeypatch,
):
    mongo_client = FakeMongoClient(fail_ping=True)
    monkeypatch.setattr(connection.settings, "MONGODB_URI", "mongodb://test")
    monkeypatch.setattr(connection, "MongoClient", lambda *args, **kwargs: mongo_client)

    assert connection.connect_database() is False
    assert mongo_client.closed is True
    assert connection.client is None
    assert connection.database is None


def test_successful_connection_is_ready_and_closed_cleanly(monkeypatch):
    mongo_client = FakeMongoClient()
    monkeypatch.setattr(connection.settings, "MONGODB_URI", "mongodb://test")
    monkeypatch.setattr(connection, "MongoClient", lambda *args, **kwargs: mongo_client)

    assert connection.connect_database() is True
    assert connection.is_database_ready() is True

    connection.close_database()

    assert mongo_client.closed is True
    assert connection.client is None
    assert connection.database is None


def test_build_client_kwargs_uses_certifi_only_for_tls_uris():
    local_kwargs = connection._build_client_kwargs("mongodb://localhost:27017")
    assert "tlsCAFile" not in local_kwargs

    atlas_kwargs = connection._build_client_kwargs("mongodb+srv://cluster.example.net/db")
    assert "tlsCAFile" in atlas_kwargs
