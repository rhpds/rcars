"""Routing: pattern check, router LLM call (Task 9), resolve & verify ladder."""
from __future__ import annotations

import json as _json
import re
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import parse_qs, urlparse

import structlog
from pydantic import ValidationError

from rcars.api.middleware.auth import _user_has_db_role
from rcars.config import Settings, call_llm
from rcars.db.database import Database, _prefix_overlap
from rcars.services.analyzer import generate_embedding
from rcars.services.catalog_identity import lift_to_covering
from rcars.services.chat.models import Chip, Clarify, RouterOutput
from rcars.services.recommender.pipeline import extract_urls
from rcars.services.recommender.vector_search import STOP_WORDS
from rcars.services.vocabulary.loader import load_vocabulary
from rcars.services.vocabulary.models import DIMENSIONS

logger = structlog.get_logger(component="chat")

_LB_RE = re.compile(r"\bLB(\d{3,4})\b", re.IGNORECASE)
# "Similar to X" / "like X" / "an alternative to X" / "instead of X" asks for other
# content, so it goes to recommend with args.similar_to (RHDPCD-2298). Overlap words
# ask whether X duplicates something, so they go to overlap.
_SIMILAR_RE = re.compile(r"\b(similar|alternatives?\s+to|instead\s+of|like)\b", re.IGNORECASE)
_OVERLAP_RE = re.compile(r"\b(overlaps?|overlapping|duplicates?|redundant|compare|versus|vs)\b", re.IGNORECASE)
_PERFORMANCE_RE = re.compile(r"\b(performance|provisions?|usage|sales|cost|retirement|how is .+ doing)\b", re.IGNORECASE)


def _parse_catalog_url(url: str) -> str | None:
    """Extract ci_name from a demo.redhat.com catalog URL, or None."""
    parsed = urlparse(url)
    if not parsed.hostname or not parsed.hostname.endswith("demo.redhat.com"):
        return None
    item = parse_qs(parsed.query).get("item", [None])[0]
    if not item:
        return None
    # ?item=namespace/ci_name — strip the namespace
    return item.split("/", 1)[-1] if "/" in item else item


def pattern_check(message: str) -> RouterOutput | None:
    """Deterministic pre-router. Narrow by design — the LLM router is the main path.

    A "similar to X" message is routed to recommend with similar_to only where X is a
    catalog URL: the URL is the exact reference. For a lab number or a name the LLM
    router already reads the reference and sets similar_to (see the registry examples),
    so those fall through instead of being parsed here.
    """
    urls, remaining = extract_urls(message)
    if urls:
        ci_name = _parse_catalog_url(urls[0])
        if ci_name:
            ref = f"content_id:babylon:{ci_name}"
            if _OVERLAP_RE.search(remaining):
                return RouterOutput(intent="overlap", args={"item_ref": ref},
                                    item_refs=[ref], confidence=1.0)
            if _PERFORMANCE_RE.search(remaining):
                return RouterOutput(intent="performance",
                                    args={"item_refs": [ref]},
                                    item_refs=[ref], confidence=1.0)
            if _SIMILAR_RE.search(remaining):
                # The reference is resolved once, by similar_to (item_refs stays empty).
                return RouterOutput(intent="recommend",
                                    args={"search_query": message, "similar_to": urls[0]},
                                    confidence=1.0)
            return RouterOutput(intent="item_facts", args={"item_ref": ref},
                                item_refs=[ref], confidence=1.0)
        return RouterOutput(intent="recommend", args={"search_query": message}, confidence=1.0)
    m = _LB_RE.search(message)
    if m and len(message.split()) <= 4 and "?" not in message:
        ref = m.group(0).upper()
        if _OVERLAP_RE.search(message):
            return RouterOutput(intent="overlap", args={"item_ref": ref},
                                item_refs=[ref], confidence=1.0)
        if _SIMILAR_RE.search(message):
            return None  # "similar to LB1237": the LLM router sets similar_to
        return RouterOutput(intent="item_facts", args={"item_ref": ref},
                            item_refs=[ref], confidence=1.0)
    return None


def _expand_vocab_aliases(words: set[str], min_overlap: int = 3) -> set[str]:
    """Expand pure abbreviations/aliases to their canonical name's words.
    Only expands when the keyword set is too small to reach min_overlap on its
    own — avoids adding noisy generic words when we already have enough keywords.
    Also skips expansion when the word appears in its own canonical name."""
    if len(words) >= min_overlap:
        return words
    vocab = load_vocabulary()
    expanded = set(words)
    for word in words:
        for dim in DIMENSIONS:
            canonical = vocab.exact_lookup.get(dim, {}).get(word)
            if canonical and word not in canonical.lower():
                expanded |= {w.lower() for w in re.findall(r"[a-zA-Z]{3,}", canonical)} - STOP_WORDS
                break
    return expanded


def _find_keyword_ties(db: Database, keywords: set[str], best: dict, stages: list[str]) -> list[dict] | None:
    """If other items tie with `best` on keyword overlap, return all tied items."""
    stage_placeholders = ",".join(["%s"] * len(stages))
    best_name_words = {w.lower() for w in re.findall(r"[a-zA-Z]{3,}", best.get("display_name") or "")}
    best_overlap = _prefix_overlap(keywords, best_name_words)
    with db.pool.connection() as conn:
        rows = conn.execute(
            f"SELECT ce.content_id, ce.display_name, ce.status "
            f"FROM content_entities ce "
            f"LEFT JOIN babylon_items bi ON bi.content_id = ce.content_id "
            f"WHERE ce.status IN ({stage_placeholders}) AND ce.retired_at IS NULL",
            (*stages,)).fetchall()
    tied = []
    for row in rows:
        name_words = {w.lower() for w in re.findall(r"[a-zA-Z]{3,}", row["display_name"] or "")}
        if _prefix_overlap(keywords, name_words) == best_overlap:
            tied.append(row)
    return tied if len(tied) > 1 else None


def resolve_item(ref: str, db: Database, stages: list[str] | None = None,
                 embed_fn=None) -> dict:
    """Catalog resolution, then lift a family member to its virtual CI.

    A component (member) is not what the user means: they mean the card the Advisor
    shows. One eligible covering virtual CI -> that one. Several (the two field-asset
    virtual CIs) -> ``guesses``, so the existing clarify flow asks. None eligible, or
    not a member -> the item itself. Same rule as the Advisor (``lift_to_covering``).
    """
    stages = stages or ["prod"]
    resolved = _resolve_item_by_name(ref, db, stages, embed_fn)
    item = resolved.get("item")
    if not item:
        return resolved
    covers = db.get_family_covers([item["content_id"]])
    if not covers:
        return resolved
    # A hidden virtual CI never takes a member's reference (RHDPCD-2300).
    eligible = db.get_eligible_card_rows(
        covers[item["content_id"]], stages=stages,
        exclude_content_ids=list(db.get_hidden_advisor_content_ids()))
    lifted = lift_to_covering(item["content_id"], covers, set(eligible))
    if lifted == [item["content_id"]]:
        return resolved
    if len(lifted) == 1:
        return {"item": db.get_babylon_item(lifted[0]) or db.get_content_entity(lifted[0])}
    return {"guesses": [eligible[cid] for cid in lifted]}


def _resolve_item_by_name(ref: str, db: Database, stages: list[str],
                          embed_fn=None) -> dict:
    """LB regex → name keyword overlap → embedding guesses.
    The router's belief that an item exists is never trusted."""
    # A hidden item is never resolved or offered, on any path (RHDPCD-2300).
    hidden = db.get_hidden_advisor_content_ids()
    stale_chip = False  # a pre-routed chip whose item is now hidden
    if ref.startswith("content_id:"):  # pre-routed chip fast-path
        cid = ref.removeprefix("content_id:")
        item = db.get_babylon_item(cid) or db.get_content_entity(cid)
        if item and item["content_id"] not in hidden:
            return {"item": item}
        stale_chip = bool(item)
    # Name matching on a "content_id:" ref would match other items by word
    # overlap, so a stale chip goes straight to the filtered suggestions.
    if not stale_chip:
        m = _LB_RE.search(ref)
        if m:
            item = db.find_catalog_item_by_display_name_prefix(f"LB{m.group(1)}%", stages=stages)
            if item and item["content_id"] not in hidden:
                return {"item": item}
        exact = db.find_catalog_item_by_name(ref, stages=stages)
        if exact and exact["content_id"] not in hidden:
            return {"item": exact}
        words = _expand_vocab_aliases({w.lower() for w in re.findall(r"[a-zA-Z]{3,}", ref)} - STOP_WORDS)
        if len(words) >= 2:
            item = db.find_catalog_item_by_keyword_overlap(words, stages=stages, min_overlap=3)
            if item:
                item_name = (item.get("display_name") or "").lower()
                if item_name and (item_name in ref.lower() or ref.lower() in item_name):
                    # Keyword resolution never resolves to a hidden item; fall
                    # through to the filtered embedding suggestions instead.
                    if item["content_id"] not in hidden:
                        return {"item": item}
                else:
                    ties = [t for t in (_find_keyword_ties(db, words, item, stages) or [])
                            if t["content_id"] not in hidden]
                    if ties:
                        return {"guesses": ties}
                    if item["content_id"] not in hidden:
                        return {"item": item}
    embed = embed_fn or generate_embedding
    # Fetch past the hidden items, then cut to the 3 suggestions, so they never
    # use up a clarification slot (RHDPCD-2300).
    candidates = db.search_embeddings(embed(ref, prefix="search_query"),
                                      limit=3 + len(hidden), stages=stages,
                                      exclude_retiring=False)
    guesses = [g for g in candidates if g["content_id"] not in hidden][:3]
    ref_lower = ref.lower()
    for g in guesses:
        g_name = (g.get("display_name") or "").lower()
        if g_name and (g_name in ref_lower or ref_lower in g_name):
            return {"item": g}
    return {"guesses": guesses}


@dataclass
class Resolution:
    kind: Literal["execute", "clarify", "redirect"]
    output: RouterOutput
    message: str = ""
    scope_ids: list[str] = field(default_factory=list)
    scope_turn: int | None = None
    items: list[dict] = field(default_factory=list)
    clarify: Clarify | None = None
    chips: list[Chip] = field(default_factory=list)
    redirect_message: str = ""
    reference_ids: list[str] = field(default_factory=list)  # recommend: the named item(s) the user wants similar content to


def _result_turns(context: list[dict]) -> list[dict]:
    """Turns that produced results — clarification turns are skipped when resolving."""
    return [t for t in context if t.get("results") and t.get("intent") != "clarify"]


def _turn_chips(context: list[dict], output: RouterOutput) -> list[Chip]:
    return [Chip(label=f'Use results from "{t["query"][:40]}" ({len(t["results"])} items)',
                 intent=output.intent, args=output.args,
                 scope={"type": "prior_results", "turn": t["n"]})
            for t in _result_turns(context)[-3:]]


def _guess_clarification(output: RouterOutput, ref: str, guesses: list[dict], arg: str) -> Resolution:
    """"Did you mean…" for a ref that did not resolve to one item. ``arg`` is the args key a chip sets."""
    chips = [Chip(label=g.get("display_name", g["content_id"]), intent=output.intent,
                  args={**output.args, arg: f"content_id:{g['content_id']}"})
             for g in guesses[:5]]
    n = len(guesses)
    if n == 0:
        question = f'No items found matching "{ref}".'
    elif n == 1:
        question = f'Did you mean "{guesses[0].get("display_name", ref)}"?'
    else:
        question = f'Multiple items match "{ref}". Which did you mean:'
    return Resolution(kind="clarify", output=output, clarify=Clarify(question=question), chips=chips)


async def resolve_and_verify(output: RouterOutput, context: list[dict], db: Database,
                             settings: Settings, user_email: str,
                             message: str = "", stages: list[str] | None = None) -> Resolution:
    # Ladder 2: symbolic scope → content_ids from session turns
    scope_ids: list[str] = []
    scope_turn: int | None = None
    items: list[dict] = []
    if output.scope is not None:
        turn = next((t for t in _result_turns(context) if t["n"] == output.scope.turn), None)
        if turn is None:
            return Resolution(kind="clarify", output=output,
                              clarify=Clarify(question="Which results should I use?"),
                              chips=_turn_chips(context, output))
        scope_turn = turn["n"]
        if output.scope.type == "ordinal":
            idx = (output.scope.index or 1) - 1
            if not (0 <= idx < len(turn["results"])):
                return Resolution(kind="clarify", output=output,
                                  clarify=Clarify(question=f"That turn has {len(turn['results'])} items — which one?"),
                                  chips=[Chip(label=r["name"], intent=output.intent, args=output.args,
                                              scope={"type": "ordinal", "turn": turn["n"], "index": i + 1})
                                         for i, r in enumerate(turn["results"][:5])])
            picked = turn["results"][idx]
            item = db.get_babylon_item(picked["id"]) or db.get_content_entity(picked["id"]) or {
                "content_id": picked["id"], "display_name": picked["name"]}
            items = [item]
            scope_ids = [picked["id"]]
        else:
            scope_ids = [r["id"] for r in turn["results"]]

    # Ladder 3: item refs → catalog resolution ("did you mean…" on miss)
    # Skip when scope already resolved content_ids — re-resolving by name is
    # lossy and can pick the wrong variant (e.g. "Roadshow" vs "Roadshow (2026)").
    # A ref that is also args.similar_to is resolved (and clarified) only by the
    # similar_to step below, so one ambiguous name never asks twice.
    similar_to = output.args.get("similar_to") if output.intent == "recommend" else None
    for ref in (output.item_refs if not scope_ids else []):
        if similar_to and ref == similar_to:
            continue
        resolved = resolve_item(ref, db, stages)
        if "item" in resolved:
            items.append(resolved["item"])
        else:
            return _guess_clarification(output, ref, resolved["guesses"], "item_ref")

    # A named reference ("similar to X"): same resolver, same clarify flow. It stays
    # unresolved, and nothing is excluded, until the user picks the item.
    reference_ids: list[str] = []
    if similar_to:
        ref = similar_to
        urls, _ = extract_urls(similar_to)
        ci_name = _parse_catalog_url(urls[0]) if urls else None
        if ci_name:  # a catalog URL names a CI; same lookup as a chip
            ref = f"content_id:babylon:{ci_name}"
        resolved = resolve_item(ref, db, stages)
        if "item" not in resolved:
            return _guess_clarification(output, similar_to, resolved["guesses"], "similar_to")
        reference_ids.append(resolved["item"]["content_id"])

    # Ladder 4: confidence gate → router's own clarify question
    if output.confidence < settings.chat_router_confidence_threshold and output.clarify:
        chips = [Chip(label=opt, intent=output.intent, args={**output.args, "search_query": opt})
                 for opt in output.clarify.options[:4]]
        return Resolution(kind="clarify", output=output, clarify=output.clarify, chips=chips)

    # Ladder 5: role check on the resolved intent (demand is logged before opening up)
    required = settings.chat_intent_roles.get(output.intent, "any")
    allowed = (required == "any"
               or (required == "curator" and (settings.is_curator(user_email) or settings.is_admin(user_email)
                                              or await _user_has_db_role(db, user_email, {"curator", "admin"})))
               or (required == "admin" and (settings.is_admin(user_email)
                                            or await _user_has_db_role(db, user_email, {"admin"}))))
    if not allowed:
        logger.info("chat_role_redirect", component="chat", intent=output.intent,
                    required_role=required, user=user_email)
        return Resolution(kind="redirect", output=output,
                          redirect_message=(f"Performance and usage questions are currently "
                                            f"available to {required}s. Ask a curator, or use the "
                                            f"Browse page for catalog details."))

    return Resolution(kind="execute", output=output, message=message,
                      scope_ids=scope_ids, scope_turn=scope_turn, items=items,
                      reference_ids=reference_ids)


def _extract_json(text: str) -> dict:
    """Strip code fences / leading prose, then parse. Raises on failure."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1].removeprefix("json").strip()
    start = text.find("{")
    if start == -1:
        raise ValueError("no JSON object in router output")
    return _json.loads(text[start:text.rfind("}") + 1])


def route(message: str, context: list[dict], settings: Settings,
          llm_call=call_llm) -> tuple[RouterOutput, bool, dict | None]:
    patt = pattern_check(message)
    if patt is not None:
        return patt, False, None

    from rcars.services.chat.registry import build_router_prompt
    system, user_template = build_router_prompt(context)
    usage: dict | None = None
    for attempt in (1, 2):
        try:
            result = llm_call(settings, settings.chat_router_model,
                              [{"role": "user", "content": user_template.format(message=message)}],
                              max_tokens=2048, temperature=0, system=system)
            usage = {"input": result.input_tokens, "output": result.output_tokens,
                     "provider": result.provider}
            return RouterOutput.model_validate(_extract_json(result.text)), False, usage
        except (ValidationError, ValueError, _json.JSONDecodeError, Exception) as e:
            logger.warning("chat_router_attempt_failed", component="chat",
                           attempt=attempt, error=str(e)[:300])
    return (RouterOutput(intent="recommend", args={"search_query": message}, confidence=0.0),
            True, usage)
