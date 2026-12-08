import os
import tempfile

os.environ.pop("DATABASE_URL", None)
os.environ["SQLITE_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

from app import app  # noqa: E402

client = app.test_client()


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_task_lifecycle():
    r = client.post("/api/tasks", json={"title": "Write README"})
    assert r.status_code == 201
    task = r.get_json()
    assert task["title"] == "Write README" and task["done"] is False

    r = client.patch(f"/api/tasks/{task['id']}")
    assert r.get_json()["done"] is True

    assert any(t["id"] == task["id"] for t in client.get("/api/tasks").get_json())

    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert all(t["id"] != task["id"] for t in client.get("/api/tasks").get_json())


def test_empty_title_rejected():
    assert client.post("/api/tasks", json={"title": "  "}).status_code == 400
