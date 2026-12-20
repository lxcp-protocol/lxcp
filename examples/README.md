# Examples (Localization Exchange and Context Protocol 0.1, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

All names, hosts, ids and credentials are made up. `tms.example.com` is the server; its HTTP binding lives at
`https://tms.example.com/lxcp`. The customer is "Northwind Outdoor" (fictional). The worker is a translator using an
agent harness that acts on her behalf.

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
