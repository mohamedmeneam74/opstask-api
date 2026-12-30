import app as app_module


class FakeCursor:
    def __init__(self, rows=None, row=None):
        self.rows = rows or []
        self.row = row
        self.lastrowid = 1
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return self._cursor


def make_client(monkeypatch, cursor):
    monkeypatch.setattr(app_module, "db", lambda: FakeConnection(cursor))
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_index(monkeypatch):
    client = make_client(monkeypatch, FakeCursor())
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json()["status"] == "running"


def test_health_ok(monkeypatch):
    client = make_client(monkeypatch, FakeCursor())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "ok"}


def test_create_task_requires_title(monkeypatch):
    client = make_client(monkeypatch, FakeCursor())
    response = client.post("/tasks", json={})
    assert response.status_code == 400


def test_create_task(monkeypatch):
    row = {"id": 1, "title": "test task", "status": "open", "created_at": "2026-12-30"}
    client = make_client(monkeypatch, FakeCursor(row=row))
    response = client.post("/tasks", json={"title": "test task"})
    assert response.status_code == 201
    assert response.get_json()["task"]["title"] == "test task"


def test_list_tasks(monkeypatch):
    rows = [{"id": 1, "title": "test task", "status": "open", "created_at": "2026-12-30"}]
    client = make_client(monkeypatch, FakeCursor(rows=rows))
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.get_json()["tasks"][0]["id"] == 1
