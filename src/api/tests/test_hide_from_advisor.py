"""Hide from Advisor (RHDPCD-2300).

A hidden item leaves Advisor results together with every member of its
catalog family (RHDPCD-2297 identity). Browse keeps showing it. Curators set
and clear the flag; every change is written to the action log with their email.
"""
import os

import pytest
from fastapi.testclient import TestClient

from rcars.api.app import create_app
from rcars.config import Settings
from tests.showroom_helpers import db  # noqa: F401  (fixture)

TEST_DB_URL = os.environ.get(
    "RCARS_TEST_DATABASE_URL", "postgresql://rcars:dev@localhost:5432/rcars_test")

P = "isolation-test."


def cid(name):
    return f"babylon:{P}{name}"


def item(db, name, *, stage=None):
    stage = stage or name.rsplit(".", 1)[-1]
    return db.upsert_babylon_catalog_item({
        "ci_name": f"{P}{name}", "stage": stage, "display_name": name,
        "showroom_url": "https://github.com/example/content", "showroom_ref": "main"})


def link(db, virtual, member, role="anchor", depth=1):
    with db.pool.connection() as conn:
        conn.execute(
            "INSERT INTO catalog_family_members (virtual_content_id, member_content_id, role, depth) "
            "VALUES (%s, %s, %s, %s)", (virtual, member, role, depth))


def embed(db, content_id):
    vec = "[" + ",".join(["0.01"] * 768) + "]"
    with db.pool.connection() as conn:
        conn.execute(
            "INSERT INTO embeddings (content_id, content_type, source, embed_type, module_title, "
            "content_text, embedding) VALUES (%s, 'lab', 'babylon', 'summary', NULL, 'x', %s::vector)",
            (content_id, vec))


def search_ids(db):
    hits = db.search_embeddings([0.01] * 768, limit=None, stages=["prod"],
                                quality_threshold=0.0)
    return {row["content_id"] for row in hits if row["content_id"].startswith(cid("search-"))}


def log_rows(db, ci_name):
    with db.pool.connection() as conn:
        return conn.execute(
            "SELECT * FROM analysis_log WHERE ci_name = %s ORDER BY id", (ci_name,)).fetchall()


# ── Advisor retrieval filter ──

def test_hidden_item_is_not_eligible(db):
    lab = item(db, "hidden-lab.prod")
    db.set_hidden_from_advisor(lab, True)
    assert db.get_eligible_card_rows([lab]) == {}


def test_vector_search_drops_the_hidden_item_and_its_family(db):
    vci = item(db, "search-vci.prod")
    anchor = item(db, "search-anchor.prod")
    link(db, vci, anchor)
    embed(db, vci)
    embed(db, anchor)

    assert search_ids(db) == {vci, anchor}

    db.set_hidden_from_advisor(anchor, True)

    assert search_ids(db) == set()


def test_hiding_one_member_hides_the_whole_family(db):
    vci = item(db, "hidden-vci.prod")
    anchor = item(db, "hidden-anchor.prod")
    sibling = item(db, "hidden-sibling.prod")
    link(db, vci, anchor)
    link(db, vci, sibling)

    db.set_hidden_from_advisor(anchor, True)

    assert db.get_eligible_card_rows([vci, anchor, sibling]) == {}


def test_hiding_a_virtual_ci_hides_its_members(db):
    vci = item(db, "hidden-vci2.prod")
    anchor = item(db, "hidden-anchor2.prod")
    link(db, vci, anchor)

    db.set_hidden_from_advisor(vci, True)

    assert db.get_eligible_card_rows([vci, anchor]) == {}


def test_other_families_stay_eligible(db):
    hidden_vci = item(db, "hidden-a.prod")
    hidden_member = item(db, "hidden-a-member.prod")
    link(db, hidden_vci, hidden_member)

    other_vci = item(db, "other-b.prod")
    other_member = item(db, "other-b-member.prod")
    link(db, other_vci, other_member)

    db.set_hidden_from_advisor(hidden_member, True)

    assert set(db.get_eligible_card_rows(
        [hidden_vci, hidden_member, other_vci, other_member])) == {other_vci, other_member}


def test_clearing_the_flag_restores_eligibility(db):
    lab = item(db, "hidden-restore.prod")
    db.set_hidden_from_advisor(lab, True)
    db.set_hidden_from_advisor(lab, False)
    assert set(db.get_eligible_card_rows([lab])) == {lab}


# ── Curator endpoint: role gate and action log ──

@pytest.fixture
def curator_client(db):  # noqa: F811  (depends on the isolation db fixture)
    settings = Settings(
        database_url=TEST_DB_URL,
        redis_url="redis://localhost:6379",
        dev_user="curator@redhat.com",
        curator_emails_str="curator@redhat.com",
        admin_emails_str="",
    )
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def user_client(db):  # noqa: F811
    settings = Settings(
        database_url=TEST_DB_URL,
        redis_url="redis://localhost:6379",
        dev_user="user@redhat.com",
        curator_emails_str="curator@redhat.com",
        admin_emails_str="",
    )
    with TestClient(create_app(settings)) as client:
        yield client


def test_curator_can_hide_and_the_action_is_logged(curator_client, db):
    lab = item(db, "endpoint-hide.prod")
    ci_name = f"{P}endpoint-hide.prod"

    resp = curator_client.put(
        f"/api/v1/catalog/{ci_name}/hide-from-advisor", json={"hidden": True})

    assert resp.status_code == 200
    assert db.get_content_entity(lab)["hidden_from_advisor"] is True
    rows = log_rows(db, ci_name)
    assert any(r["action"] == "advisor_hidden" and r["user_id"] == "curator@redhat.com"
               for r in rows)


def test_curator_can_clear_and_the_action_is_logged(curator_client, db):
    lab = item(db, "endpoint-show.prod")
    ci_name = f"{P}endpoint-show.prod"
    db.set_hidden_from_advisor(lab, True)

    resp = curator_client.put(
        f"/api/v1/catalog/{ci_name}/hide-from-advisor", json={"hidden": False})

    assert resp.status_code == 200
    assert db.get_content_entity(lab)["hidden_from_advisor"] is False
    rows = log_rows(db, ci_name)
    assert any(r["action"] == "advisor_shown" and r["user_id"] == "curator@redhat.com"
               for r in rows)


def test_non_curator_cannot_change_the_flag(user_client, db):
    lab = item(db, "endpoint-denied.prod")

    resp = user_client.put(
        f"/api/v1/catalog/{P}endpoint-denied.prod/hide-from-advisor", json={"hidden": True})

    assert resp.status_code == 403
    assert db.get_content_entity(lab)["hidden_from_advisor"] is False
    assert log_rows(db, f"{P}endpoint-denied.prod") == []
