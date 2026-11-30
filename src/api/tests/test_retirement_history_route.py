"""GET retirement workflow returns the family's revived history (RHDPCD-2331).

The drawer needs the past retirements of an item even when the item is active
again and has no current workflow.
"""

import os
import threading
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from rcars.api.app import create_app
from rcars.config import Settings
from rcars.db.database import Database

BASE_NAME = "test-history-route.item"
PROD = f"babylon:{BASE_NAME}.prod"
EVENT = f"babylon:{BASE_NAME}.event"
CONTENT_IDS = (PROD, EVENT)
TEST_DB_URL = os.environ.get(
    "RCARS_TEST_DATABASE_URL", "postgresql://rcars:dev@localhost:5432/rcars_test",
)


@pytest.fixture
def db():
    if "test" not in urlparse(TEST_DB_URL).path:
        raise RuntimeError("Retirement history tests require a test database")
    database = Database(TEST_DB_URL)
    database.create_schema()
    _clean(database)
    database.upsert_babylon_catalog_item({"ci_name": f"{BASE_NAME}.prod", "stage": "prod"})
    yield database
    _clean(database)
    database.close()


def _clean(db):
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM retirement_jira_events WHERE content_id = ANY(%s)",
                     (list(CONTENT_IDS),))
        conn.execute("DELETE FROM retirement_workflow WHERE content_id = ANY(%s)",
                     (list(CONTENT_IDS),))
        conn.execute("DELETE FROM analysis_log WHERE ci_name LIKE %s", (f"%{BASE_NAME}%",))
        conn.execute("DELETE FROM content_entities WHERE content_id = ANY(%s)",
                     (list(CONTENT_IDS),))
        conn.commit()


def _insert_history_row(db, content_id=PROD, *, jira_key="RHDPCD-9002"):
    """Insert a revived row directly, as the refresh would have left it."""
    with db.pool.connection() as conn:
        row = conn.execute(
            "INSERT INTO retirement_workflow "
            "(content_id, status, step_retired_at, jira_key, agv_retire_pr_url, "
            " revived_at, revived_reason) "
            "VALUES (%s, 'retired', NOW() - INTERVAL '20 days', %s, %s, "
            "        NOW() - INTERVAL '10 days', 'CatalogItem returned (catalog refresh)') "
            "RETURNING *",
            (content_id, jira_key, "https://example.com/pull/1"),
        ).fetchone()
        conn.commit()
        return row


def _make_client(db, user, **settings_kwargs):
    app = create_app(Settings(database_url=TEST_DB_URL, dev_user=user, **settings_kwargs))
    app.state.db = db
    return TestClient(app)


@pytest.fixture
def client(db):
    return _make_client(db, "admin@example.com", admin_emails_str="admin@example.com")


@pytest.fixture
def curator_client(db):
    return _make_client(db, "curator@example.com", curator_emails_str="curator@example.com")


@pytest.fixture
def user_client(db):
    return _make_client(db, "user@example.com")


def test_get_workflow_returns_current_and_history(client, db):
    current = db.upsert_retirement_workflow(PROD, {
        "status": "started", "step_approved_at": "NOW()", "step_started_at": "NOW()",
    })
    history = _insert_history_row(db)

    response = client.get(f"/api/v1/analysis/retirement/workflow/{BASE_NAME}")

    assert response.status_code == 200
    body = response.json()
    assert body["workflow"]["id"] == current["id"]
    assert body["workflow"]["revived_at"] is None
    assert [row["id"] for row in body["history"]] == [history["id"]]
    past = body["history"][0]
    assert past["jira_key"] == "RHDPCD-9002"
    assert past["revived_at"]
    assert past["revived_reason"] == "CatalogItem returned (catalog refresh)"
    assert past["agv_retire_pr_url"] == "https://example.com/pull/1"


def test_get_workflow_returns_empty_history_without_revives(client, db):
    db.upsert_retirement_workflow(PROD, {"status": "reviewed"})

    response = client.get(f"/api/v1/analysis/retirement/workflow/{BASE_NAME}")

    assert response.status_code == 200
    assert response.json()["history"] == []


def test_get_workflow_returns_history_when_the_item_is_active_again(client, db):
    """A revived item has no current workflow, but its drawer still needs history."""
    history = _insert_history_row(db)

    response = client.get(f"/api/v1/analysis/retirement/workflow/{BASE_NAME}")

    assert response.status_code == 200
    body = response.json()
    assert body["workflow"] is None
    assert [row["id"] for row in body["history"]] == [history["id"]]


def test_sibling_stage_history_shows_in_the_other_stage_drawer(client, db):
    """A workflow lives on the stage it started from; the drawer shows the family."""
    db.upsert_babylon_catalog_item({"ci_name": f"{BASE_NAME}.event", "stage": "event"})
    history = _insert_history_row(db, EVENT, jira_key="RHDPCD-9003")

    # The base name resolves to the .prod stage; the history row is on .event.
    response = client.get(f"/api/v1/analysis/retirement/workflow/{BASE_NAME}")

    assert response.status_code == 200
    rows = response.json()["history"]
    assert [row["id"] for row in rows] == [history["id"]]
    assert rows[0]["content_id"] == EVENT


def test_curator_and_admin_read_history(curator_client, client, db):
    _insert_history_row(db)

    for api_client in (curator_client, client):
        response = api_client.get(f"/api/v1/analysis/retirement/workflow/{BASE_NAME}")
        assert response.status_code == 200
        assert len(response.json()["history"]) == 1


def test_ordinary_user_cannot_read_history(user_client, db):
    _insert_history_row(db)

    response = user_client.get(f"/api/v1/analysis/retirement/workflow/{BASE_NAME}")

    assert response.status_code == 403


def test_concurrent_revive_never_puts_a_workflow_in_both_lists(db):
    """Regression for two separate reads: a revive between them duplicated a row."""
    current = db.upsert_retirement_workflow(PROD, {
        "status": "retired", "step_retired_at": "NOW()",
    })
    stop = threading.Event()

    def flip_revived():
        while not stop.is_set():
            with db.pool.connection() as conn:
                conn.execute("UPDATE retirement_workflow SET revived_at = NOW() WHERE id = %s",
                             (current["id"],))
                conn.commit()
            with db.pool.connection() as conn:
                conn.execute("UPDATE retirement_workflow SET revived_at = NULL WHERE id = %s",
                             (current["id"],))
                conn.commit()

    thread = threading.Thread(target=flip_revived, daemon=True)
    thread.start()
    try:
        for _ in range(200):
            wf, history = db.get_retirement_workflow_with_history(PROD)
            current_ids = {wf["id"]} if wf else set()
            history_ids = {row["id"] for row in history}
            assert current_ids.isdisjoint(history_ids)
            # The row is either current or history, never both and never neither.
            assert (current["id"] in current_ids) ^ (current["id"] in history_ids)
    finally:
        stop.set()
        thread.join(timeout=5)
