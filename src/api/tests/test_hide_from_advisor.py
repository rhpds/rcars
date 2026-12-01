"""Hide from Advisor (RHDPCD-2300).

A hidden item leaves Advisor results together with every member of its
catalog family (RHDPCD-2297 identity). Browse keeps showing it. Curators set
and clear the flag; every change is written to the action log with their email.
"""
import os
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from rcars.api.app import create_app
from rcars.config import Settings
from rcars.services.recommender import vector_search
from tests.showroom_helpers import db  # noqa: F401  (fixture)

TEST_DB_URL = os.environ.get(
    "RCARS_TEST_DATABASE_URL", "postgresql://rcars:dev@localhost:5432/rcars_test")

P = "isolation-test."


def cid(name):
    return f"babylon:{P}{name}"


def item(db, name, *, stage=None, display=None):
    stage = stage or name.rsplit(".", 1)[-1]
    return db.upsert_babylon_catalog_item({
        "ci_name": f"{P}{name}", "stage": stage, "display_name": display or name,
        "showroom_url": "https://github.com/example/content", "showroom_ref": "main"})


def link(db, virtual, member, role="anchor", depth=1):
    with db.pool.connection() as conn:
        conn.execute(
            "INSERT INTO catalog_family_members (virtual_content_id, member_content_id, role, depth) "
            "VALUES (%s, %s, %s, %s)", (virtual, member, role, depth))


def item_with_analysis(db, name, *, stage=None, content_hash="hash"):
    cid = item(db, name, stage=stage)
    db.upsert_showroom_analysis({
        "content_id": cid, "summary": f"About {name}", "modules_json": [],
        "content_hash": content_hash})
    db.set_scan_status(cid, "success")
    return cid


def embed(db, content_id):
    vec = "[" + ",".join(["0.01"] * 768) + "]"
    with db.pool.connection() as conn:
        conn.execute(
            "INSERT INTO embeddings (content_id, content_type, source, embed_type, module_title, "
            "content_text, embedding) VALUES (%s, 'lab', 'babylon', 'summary', NULL, 'x', %s::vector)",
            (content_id, vec))


def eligible(db, content_ids):
    """The eligible-card lookup as the Advisor calls it: hidden families excluded."""
    return db.get_eligible_card_rows(
        list(content_ids), exclude_content_ids=list(db.get_hidden_advisor_content_ids()))


def run_search(db, monkeypatch, focus_ids, stages=("prod",)):
    """Advisor vector phase for these items, with a real search and a fake embedding."""
    monkeypatch.setattr(vector_search, "generate_embedding", lambda *a, **k: [0.01] * 768)
    return vector_search.search("query", db, stages=list(stages), include_zt=True,
                                scope_content_ids=list(focus_ids)).candidates


def log_rows(db, ci_name):
    with db.pool.connection() as conn:
        return conn.execute(
            "SELECT * FROM analysis_log WHERE ci_name = %s ORDER BY id", (ci_name,)).fetchall()


# ── Advisor retrieval filter ──

def test_hidden_item_is_not_eligible(db):
    lab = item(db, "hidden-lab.prod")
    db.set_hidden_from_advisor(lab, True)
    assert db.get_hidden_advisor_content_ids() == {lab}
    assert eligible(db, [lab]) == {}


def test_vector_search_drops_the_hidden_item_and_its_family(db, monkeypatch):
    vci = item(db, "search-vci.prod")
    anchor = item(db, "search-anchor.prod")
    link(db, vci, anchor)
    embed(db, vci)
    embed(db, anchor)

    assert [c.content_id for c in run_search(db, monkeypatch, [vci, anchor])] == [vci]

    db.set_hidden_from_advisor(anchor, True)

    assert run_search(db, monkeypatch, [vci, anchor]) == []


def test_hidden_virtual_ci_keeps_a_shared_anchor_for_another_family(db, monkeypatch):
    """Hide V1; V2 shares V1's anchor. The anchor still scores V2, so V2 shows."""
    v1 = item(db, "shared-v1.prod")
    v2 = item(db, "shared-v2.prod")
    anchor = item(db, "shared-anchor.prod")
    link(db, v1, anchor)
    link(db, v2, anchor)
    embed(db, anchor)

    db.set_hidden_from_advisor(v1, True)

    cards = run_search(db, monkeypatch, [v1, v2, anchor])
    assert [c.content_id for c in cards] == [v2]


def test_hidden_family_anchor_is_never_a_standalone_card(db, monkeypatch):
    """The shared anchor stays a scoring hit but not a card when no family may take it."""
    v1 = item(db, "solo-v1.prod")
    v2 = item(db, "solo-v2.prod", stage="dev")
    anchor = item(db, "solo-anchor.prod")
    link(db, v1, anchor)
    link(db, v2, anchor)
    embed(db, anchor)

    db.set_hidden_from_advisor(v1, True)

    assert run_search(db, monkeypatch, [v1, v2, anchor]) == []


def test_hidden_prod_copy_does_not_suppress_a_visible_event_copy(db, monkeypatch):
    """Same stage_key and content: hiding the prod copy must leave the event copy."""
    prod = item_with_analysis(db, "dup.prod", stage="prod", content_hash="same")
    event = item_with_analysis(db, "dup.event", stage="event", content_hash="same")
    embed(db, prod)
    embed(db, event)

    db.set_hidden_from_advisor(prod, True)

    cards = run_search(db, monkeypatch, [prod, event], stages=("prod", "event"))
    assert [c.content_id for c in cards] == [event]


def test_hiding_one_member_hides_the_whole_family(db):
    vci = item(db, "hidden-vci.prod")
    anchor = item(db, "hidden-anchor.prod")
    sibling = item(db, "hidden-sibling.prod")
    link(db, vci, anchor)
    link(db, vci, sibling)

    db.set_hidden_from_advisor(anchor, True)

    assert db.get_hidden_advisor_content_ids() >= {vci, anchor, sibling}
    assert eligible(db, [vci, anchor, sibling]) == {}


def test_hiding_a_virtual_ci_hides_its_members(db):
    vci = item(db, "hidden-vci2.prod")
    anchor = item(db, "hidden-anchor2.prod")
    link(db, vci, anchor)

    db.set_hidden_from_advisor(vci, True)

    assert db.get_hidden_advisor_content_ids() == {vci, anchor}
    assert eligible(db, [vci, anchor]) == {}


def test_other_families_stay_eligible(db):
    hidden_vci = item(db, "hidden-a.prod")
    hidden_member = item(db, "hidden-a-member.prod")
    link(db, hidden_vci, hidden_member)

    other_vci = item(db, "other-b.prod")
    other_member = item(db, "other-b-member.prod")
    link(db, other_vci, other_member)

    db.set_hidden_from_advisor(hidden_member, True)

    assert set(eligible(db, [hidden_vci, hidden_member, other_vci, other_member])) == {
        other_vci, other_member}


def test_effective_hidden_names_the_item_that_hides_it(db):
    vci = item(db, "source-vci.prod")
    anchor = item(db, "source-anchor.prod")
    link(db, vci, anchor)

    db.set_hidden_from_advisor(vci, True)

    assert db.get_advisor_hidden_sources([anchor]) == {anchor: "source-vci.prod"}


def test_clearing_one_hide_keeps_another_active_hide(db):
    v1 = item(db, "two-v1.prod")
    v2 = item(db, "two-v2.prod")
    anchor = item(db, "two-anchor.prod")
    link(db, v1, anchor)
    link(db, v2, anchor)
    db.set_hidden_from_advisor(v1, True)
    db.set_hidden_from_advisor(v2, True)

    db.set_hidden_from_advisor(v1, False)

    assert anchor in db.get_hidden_advisor_content_ids()


def test_clearing_the_flag_restores_eligibility(db):
    lab = item(db, "hidden-restore.prod")
    db.set_hidden_from_advisor(lab, True)
    db.set_hidden_from_advisor(lab, False)
    assert db.get_hidden_advisor_content_ids() == set()
    assert set(eligible(db, [lab])) == {lab}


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
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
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
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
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


def test_failed_action_log_rolls_back_the_flag(curator_client, db, monkeypatch):
    lab = item(db, "endpoint-rollback.prod")
    monkeypatch.setattr(curator_client.app.state.db, "log_action",
                        Mock(side_effect=RuntimeError("boom")))

    resp = curator_client.put(
        f"/api/v1/catalog/{P}endpoint-rollback.prod/hide-from-advisor", json={"hidden": True})

    assert resp.status_code == 500
    assert db.get_content_entity(lab)["hidden_from_advisor"] is False


def test_browse_list_marks_an_item_hidden_by_its_family(curator_client, db):
    vci = item(db, "list-vci.prod")
    anchor = item(db, "list-anchor.prod")
    link(db, vci, anchor)
    db.set_hidden_from_advisor(vci, True)

    resp = curator_client.get("/api/v1/catalog", params={"limit": 2000})

    assert resp.status_code == 200
    items = {i["content_id"]: i for i in resp.json()["items"]}
    assert items[anchor]["advisor_hidden"] is True
    assert items[anchor]["advisor_hidden_by"] == "list-vci.prod"


def test_unmatched_reference_suggestions_skip_hidden_items(db):
    from rcars.services.chat.router import _resolve_item_by_name
    visible = item(db, "router-visible.prod", display="Zorblax Quuxinator Frobnicate Alpha")
    hidden = item(db, "router-hidden.prod", display="Zorblax Quuxinator Frobnicate Beta")
    db.set_hidden_from_advisor(hidden, True)

    resolved = _resolve_item_by_name("Zorblax Frobnicate Quuxinator", db, ["prod"])

    assert {g["content_id"] for g in resolved["guesses"]} == {visible}


def test_all_hidden_keyword_ties_do_not_resolve_to_a_hidden_item(db, monkeypatch):
    from rcars.services.chat.router import _resolve_item_by_name
    first = item(db, "tie-hidden-a.prod", display="Zorblax Quuxinator Frobnicate Alpha")
    second = item(db, "tie-hidden-b.prod", display="Zorblax Quuxinator Frobnicate Beta")
    db.set_hidden_from_advisor(first, True)
    db.set_hidden_from_advisor(second, True)
    monkeypatch.setattr(db, "search_embeddings", lambda *a, **k: [])

    resolved = _resolve_item_by_name(
        "Zorblax Frobnicate Quuxinator", db, ["prod"], embed_fn=lambda *a, **k: [0.01] * 768)

    assert "item" not in resolved
    assert resolved["guesses"] == []


def test_single_hidden_keyword_match_does_not_resolve(db, monkeypatch):
    from rcars.services.chat.router import _resolve_item_by_name
    only = item(db, "single-hidden.prod", display="Zorblax Quuxinator Frobnicate Alpha")
    db.set_hidden_from_advisor(only, True)
    monkeypatch.setattr(db, "search_embeddings", lambda *a, **k: [])

    resolved = _resolve_item_by_name(
        "Zorblax Frobnicate Quuxinator", db, ["prod"], embed_fn=lambda *a, **k: [0.01] * 768)

    assert "item" not in resolved
    assert resolved["guesses"] == []


def test_single_keyword_match_does_not_crash(db):
    from rcars.services.chat.router import _resolve_item_by_name
    only = item(db, "router-only.prod", display="Zorblax Quuxinator Frobnicate Alpha")

    resolved = _resolve_item_by_name("Zorblax Frobnicate Quuxinator", db, ["prod"])

    assert resolved["item"]["content_id"] == only


def test_hidden_items_do_not_take_the_suggestion_slots(db, monkeypatch):
    from rcars.services.chat import router
    rows = [{"content_id": f"babylon:{P}slot-{i}.prod", "display_name": f"Slot {i}"}
            for i in range(4)]
    hidden = {r["content_id"] for r in rows[:3]}
    monkeypatch.setattr(db, "get_hidden_advisor_content_ids", lambda: hidden)
    monkeypatch.setattr(db, "search_embeddings", lambda *a, limit=None, **k: rows[:limit])

    resolved = router._resolve_item_by_name(
        "Zorblax", db, ["prod"], embed_fn=lambda *a, **k: [0.01] * 768)

    assert [g["content_id"] for g in resolved["guesses"]] == [rows[3]["content_id"]]


def test_hidden_item_does_not_resolve_by_exact_name_lb_or_content_id(db, monkeypatch):
    from rcars.services.chat.router import _resolve_item_by_name
    hidden = item(db, "early-hidden.prod", display="LB9917 Zorblax Early Hidden")
    db.set_hidden_from_advisor(hidden, True)
    monkeypatch.setattr(db, "search_embeddings", lambda *a, **k: [])
    embed = lambda *a, **k: [0.01] * 768

    for ref in ("LB9917 Zorblax Early Hidden", "LB9917", f"content_id:{hidden}"):
        resolved = _resolve_item_by_name(ref, db, ["prod"], embed_fn=embed)
        assert "item" not in resolved, ref


def test_stale_chip_for_hidden_item_does_not_match_other_items_by_name(db, monkeypatch):
    from rcars.services.chat.router import _resolve_item_by_name
    visible = item(db, "stale-visible.prod", display="Zorblax Stalechip Workshop")
    hidden = item(db, "stale-hidden.prod", display="Quuxinator Stalechip Hidden")
    db.set_hidden_from_advisor(hidden, True)
    monkeypatch.setattr(db, "search_embeddings", lambda *a, **k: [])
    seen = []
    monkeypatch.setattr(db, "find_catalog_item_by_keyword_overlap",
                        lambda *a, **k: seen.append(1) or {"content_id": visible, "display_name": "x"})

    resolved = _resolve_item_by_name(
        f"content_id:{hidden}", db, ["prod"], embed_fn=lambda *a, **k: [0.01] * 768)

    assert "item" not in resolved
    assert resolved["guesses"] == []
    assert not seen


def test_detail_reports_the_item_that_hides_it(curator_client, db):
    vci = item(db, "detail-vci.prod")
    anchor = item(db, "detail-anchor.prod")
    link(db, vci, anchor)
    db.set_hidden_from_advisor(vci, True)

    resp = curator_client.get(f"/api/v1/catalog/{P}detail-anchor.prod")

    assert resp.status_code == 200
    assert resp.json()["advisor_hidden"] is True
    assert resp.json()["advisor_hidden_by"] == "detail-vci.prod"
