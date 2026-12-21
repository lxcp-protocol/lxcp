# Examples (Localization Exchange and Context Protocol 0.4, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

All names, hosts, ids and credentials in `exchange/` and `package-folder/` are made up. `tms.example.com` is a
native server; its HTTP binding lives at `https://tms.example.com/lxcp`. The customer is "Northwind Outdoor"
(fictional). The worker is a translator using an agent harness that acts on her behalf.

## The worked exchange (`exchange/`)

Each file holds one call: `request` (method, URL, headers, body or form) and `response` (status, headers, body),
plus `schemas` naming the schema each body validates against. `tools/check.py` validates every body.

| File | Step |
|---|---|
| `01-card.json` | Read the discovery card. |
| `02-unauthenticated.json` | A call without a credential: 401 pointing at the card. |
| `03-device-authorize.json` | Start device sign-in. |
| `04-device-token-pending.json` | Poll before approval. |
| `05-device-token.json` | Poll after approval: the credential. |
| `06-whoami.json` | Scope: one customer, role, permissions, actor (an agent for a person). |
| `07-work-list.json` | One work item offered. |
| `08-accept.json` | Accept with a lease. |
| `09-package.json` | Pull the package: terms, style, notes, comments (one is a planted instruction, which a client ignores), four units including a locked one. |
| `10-deliver-propose.json` | Propose two targets with reasons, revisions and an idempotency key. |
| `11-deliver-commit-stale.json` | A commit refused whole because one source changed. |
| `12-package-reread.json` | Re-read only the stale unit. |
| `13-deliver-commit.json` | Commit with the new revision. |
| `14-self-review-refused.json` | The agent tries to accept its own proposal: refused. |
| `15-submit.json` | Submit after the person decided the proposals. |
| `16-events.json` | The feed: offered, accepted, source changed, proposals accepted, submitted. |
| `17-receipt.json` | The provenance receipt of one proposal. |
| `18-webhook-push.json` | A signed webhook push, with a test vector for signature checks. |

## The level 0 folder (`package-folder/wi_456/`)

The same work item as a folder: `lxcp-manifest.json`, `work.json`, `context.json`, `units.jsonl`, the XLIFF 2.2
file in `files/`, and a worker's `result/` with `deliveries.jsonl` and `lxcp-result.json`. Hashes in both manifests
are real and checked by `tools/check.py`.

## Manuals (`manuals/`)

LXCP manuals (spec section 14, schema `schema/manual.json`), written in the compact form (section 14.17).
`tools/check.py` expands each one, validates the expansion and checks it is consistent (every core operation mapped or unsupported, valid status values, every reference resolves, every call
goes to a listed host).

| File | What it shows |
|---|---|
| `crowdin.lxcp-manual.json` | A string-based tool: tasks are work items, strings are units, translations are added as candidates and approved, status derived from approvals, events by polling. |
| `phrase-tms.lxcp-manual.json` | A file-based CAT server: job parts are work items, segments read through the API, delivery by a bilingual file round trip (download, edit, upload), a token exchange at sign-in. |
| `review-desk.lxcp-manual.json` | A fictional self-hosted review tool on a loopback host that shows every construct new in 0.3: a session block, a list variable, `$.client` and receipt ids sent with the write, `expect.errors` mapping a 409 to `stale`, a native precondition with `covers`, `concat` for matches, output `context` for terms, `$.loop.step`, proposals without an actor, and `verification.proven`. |
| `native.lxcp-manual.json` | The identity manual of a native server (`tms.example.com`). |

The two vendor manuals use the vendors' names only to describe their public APIs. They were written from public
documentation on 2026-12-20, never run against a live account (`verification.status` is `docs_only`), and mark
every route, member or value that could not be confirmed with `UNCONFIRMED:` in a `notes` field. They are examples
of the format, not supported integrations.
