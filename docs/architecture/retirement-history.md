---
title: Retirement History
description: Keeping a retired workflow as history when the catalog item returns, and how RCARS detects a revive
---

# Retirement History

A catalog item can come back after it was retired. RCARS keeps the old retirement as history instead of overwriting or deleting it. This page describes the stored model, how a revive is detected, and what the UI shows.

The retirement workflow itself is described in [Retirement System](retirement-system.md).

## Why history exists

The retirement workflow records a decision and its evidence. If the same content returns, the old rows are still useful: they explain when the item was retired, which Jira ticket tracked it, and which PR removed it.

Without history, a returning item would reuse its single workflow row. The next retirement would then overwrite the previous one, and the earlier Jira link would be lost.

The current behavior is the outcome of RHDPCD-2331.

## Current workflow and history rows

A `content_id` can hold:

- **One current workflow**: the row with `revived_at IS NULL`.
- **Any number of history rows**: rows with `revived_at` set.

A partial unique index enforces the limit:

```sql
CREATE UNIQUE INDEX uq_rw_current_content
    ON retirement_workflow(content_id) WHERE revived_at IS NULL;
```

The table primary key is `id`, not `content_id`, so several rows can share a `content_id`.

A history row keeps its original `status`, `step_retired_at`, `jira_key`, PR URLs, and snapshot. It also gets:

| Column | Meaning |
|---|---|
| `revived_at` | When the workflow was closed because the item came back |
| `revived_reason` | Why it was closed, for example `CatalogItem returned (catalog refresh)` |

A revive is a closed flag, not a new `status` value. Status derivation and every `status = 'retired'` check continue to work. A returned item shows again as active, with no retirement badge.

**Every reader and writer uses the current row only** (`revived_at IS NULL`). This rule keeps a history row from adding a badge, hiding an item, duplicating a list row, or being swept again. The one exception is the drawer history read: `GET /api/v1/analysis/retirement/workflow/{base_name}` also returns the family's revived rows, so curators can see past retirements. That read gets the current row and the history rows in one statement, so both halves share one database snapshot and a concurrent revive cannot put a workflow in both lists. The Jira event stream is unchanged: its identity is `(content_id, workflow_created_at)`, so a later workflow starts a separate stream.

## How a revive is detected

A revive is not a read-side calculation. The database cannot tell "the item came back" from "the item was never removed" after the fact. RCARS records the revive at the moment the returning item is seen.

### Two ways a workflow becomes retired

1. **The CatalogItem disappeared** from the Babylon catalog scan. `retire_missing_babylon` soft-deletes the entity with `content_entities.retired_at`. When no active stage remains, it completes the workflow.
2. **A removal PR was merged.** The sweep or `check-prs` completes the workflow while the CatalogItem can still exist. Babylon removes a CatalogItem only after running instances finish, so this state is normal and is not a revive.

### The signal

The catalog refresh upserts items that are still present. If the previous stored row had `retired_at` set and the item is now present again, the item returned. In that same transaction, RCARS closes the family's current retired workflow as revived.

Only a returned item triggers this. A workflow completed by a merged removal PR does not, because its entity was never soft-deleted. That workflow stays current and hidden.

### Family, not stage

A retirement workflow lives on the stage it was started from. Stages of one logical item share `content_entities.stage_key`. Any returning stage revives the whole family, because retiring one stage retires every stage of the same AgV folder.

The update also requires that the target workflow is actually retired:

```sql
AND rw.revived_at IS NULL
AND (rw.status = 'retired' OR rw.step_retired_at IS NOT NULL)
```

A workflow that is only reviewed, approved, or started is left alone when its item returns.

### What is not a revive

- **Removal PR merged, CatalogItem still present.** The entity was never soft-deleted, so nothing fires. Correct.
- **A cancelled workflow.** Cancellation deletes the current row, as before. Cancelled workflows are not kept as history. The cancel delete uses the row `id`, so it can never delete a history row.
- **A late discovery.** If an item returned before revive tracking existed, RCARS has no marker for it. Record it with the backfill command below.

A refresh that misses a family for one run can retire and then revive it. RCARS accepts this edge case; the exposure is the same as a stale retired row before this feature.

## UI

The shared workflow drawer shows a collapsed **Past retirements (N)** section when the item has history. Each entry shows:

- The retirement date.
- A link to the Jira ticket that retired the item.
- The revive date.
- Expanded detail: revive reason, replacement item, and notice, removal, and revert PR links.

The section is read-only. The data comes from the `history` field of `GET /api/v1/analysis/retirement/workflow/{base_name}`.

The Retirement page does **not** have a *Revived* filter. A returned item has no current workflow and is active, so it leaves the report. Its history is available from the item detail drawer.

## Backfill for untracked revives

Use the CLI when an item returned before revive tracking existed. The command is a dry run unless `--apply` is given.

```bash
rcars retirement mark-revived --content-id babylon:example.item.prod
rcars retirement mark-revived --content-id babylon:example.item.prod --apply --reason "backfill: CatalogItem returned"
```

The command refuses an item that is still retired, refuses a family with no retired current workflow, and does not touch a workflow with a removal PR URL unless `--force` is given. A removal PR URL normally means the retirement was intentional and the CatalogItem is still present.

Do not backfill the batch of items that were retired by a merged removal PR while their AgnosticV components still existed. Those were not revives.

## Related

- [Retirement System](retirement-system.md): workflow steps, Jira, and AgnosticV integration.
- [Data Design](data-design.md): schema ownership and migration rules.
- [CLI Reference](../admin/cli-guide.md): `rcars retirement` commands.
