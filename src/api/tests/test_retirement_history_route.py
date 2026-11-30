"""GET retirement workflow returns the family's revived history (RHDPCD-2331).

The drawer needs the past retirements of an item even when the item is active
again and has no current workflow.
"""

import os
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from rcars.api.app import create_app
from rcars.config import Settings
from rcars.db.database import Database

BASE_NAME = "test-history-route.item"
PROD = f"babylon:{BASE_NAME}.prod"
CONTENT_IDS = (PROD,)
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


def _insert_history_row(db, *, jira_key="RHDPCD-9002"):
    """Insert a revived row directly, as the refresh would have left it."""
    with db.pool.connection() as conn:
        row = conn.execute(
            "INSERT INTO retirement_workflow "
            "(content_id, status, step_retired_at, jira_key, agv_retire_pr_url, "
            " revived_at, revived_reason) "
            "VALUES (%s, 'retired', NOW() - INTERVAL '20 days', %s, %s, "
            "        NOW() - INTERVAL '10 days', 'CatalogItem returned (catalog refresh)') "
            "RETURNING *",
            (PROD, jira_key, "https://example.com/pull/1"),
        ).fetchone()
        conn.commit()
        return row


@pytest.fixture
def client(db):
    app = create_app(Settings(
        database_url=TEST_DB_URL, dev_user="admin@example.com",
        admin_emails_str="admin@example.com",
    ))
    app.state.db = db
    return TestClient(app)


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
