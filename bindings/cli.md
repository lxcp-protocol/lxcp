# Command-line binding (Localization Exchange and Context Protocol 0.3, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders. The command is `lxcp`; environment
> variables start with `LXCP_` (see README.md).

Status: informative. This is the RECOMMENDED shape for a command-line client, so that scripts, shell-capable
agents and documentation can assume the same verbs whichever implementation is installed. It wraps the HTTP
binding and writes the level 0 package folder, so a CLI user and a folder-only tool share one format.

A CLI is also a natural manual client: `lxcp login --manual URL|FILE` reads an LXCP manual (spec section 14),
shows the publisher and hosts, stores the tool's credential with its customer binding, and every command below then
runs the manual's operation instead of the HTTP route. The command set does not change; `lxcp receipts` then reads
the client's own receipt log (spec section 15.5).

## 1. Commands

| Command | Does | HTTP |
|---|---|---|
| `lxcp login [--server URL] [--method device\|key]` | Reads the card; runs device sign-in (default) or reads a key from standard input; stores each returned credential (one per customer ticked on the approval page) in the OS credential store under the server and its customer. Prints each scope. | card, device endpoints, `GET /whoami` |
| `lxcp logout [--server URL] [--customer ID]` | Forgets the stored credential. | none |
| `lxcp whoami` | Prints customer, role, permissions, actor, expiry. | `GET /whoami` |
| `lxcp work list [--status S]` | Lists work items. | `GET /work-items` |
| `lxcp work show ID` | Shows one work item. | `GET /work-items/{id}` |
| `lxcp work accept ID [--lease SECONDS]` | Accepts. | `POST .../accept` |
| `lxcp work decline ID [--code C] [--reason TEXT]` | Declines. | `POST .../decline` |
| `lxcp work lease ID` | Renews the lease. | `POST .../lease` |
| `lxcp pull ID [--out DIR] [--file FORMAT]` | Writes the whole package (all pages) as a package folder (see `package-folder.md`); with `--file`, also the bilingual file. | `GET .../package`, `GET .../file` |
| `lxcp deliver ID --from DIR\|FILE [--mode propose\|commit]` | Sends `result/deliveries.jsonl` from a package folder (in batches of `maxSegments`, each with its own idempotency key, all-or-nothing per batch), or a bilingual file. On `stale`, prints the stale segments and stops. | `POST .../deliveries` or `POST .../file` |
| `lxcp submit ID [--note TEXT]` | Submits. | `POST .../submit` |
| `lxcp events [--follow] [--after CURSOR]` | Prints events as JSON lines; `--follow` long-polls and saves the cursor. | `GET /events` |
| `lxcp receipt ID` / `lxcp receipts --work-item ID` | Prints receipts. | `GET /receipts...` |
| `lxcp open LINK` | Takes an open link, checks the host with the person, signs in if needed, shows the work item. | card, `GET /work-items/{id}` |

## 2. Conventions

- **Output.** Human-readable by default; `--json` prints the exact HTTP answer body (one JSON document, or JSON
  lines for streams). Errors with `--json` print the problem object.
- **Server and credential.** `--server URL` (the host or the card URL), else `LXCP_SERVER`. Credential from the OS
  credential store, else `LXCP_TOKEN`. A credential is never accepted as a command-line argument (it would land in
  shell history and process lists).
- **Several customers.** Credentials are stored per server and customer. `--customer ID` picks one; with more
  than one stored and no flag, the command refuses and lists them. A working folder MAY pin the customer in a
  `.lxcp/workspace.json` file (`server`, `customer`, no secret); the CLI then refuses a credential of another
  customer in that folder.
- **Idempotency.** Every write generates an idempotency key, prints it with `--verbose`, and reuses it on its own
  automatic retries. `--idempotency-key` lets a script supply one.
- **Exit codes.** 0 success; 2 usage error; 3 `unauthenticated`; 4 `forbidden` or `self_review`; 5 `not_found`;
  6 `stale`; 7 other `409` codes; 8 `invalid` or `invalid_markup`; 9 retryable errors after retries ran out; 1
  anything else.
- **External content.** The CLI prints package text as data. Commands that feed text to a model are out of scope
  for the CLI binding.

## 3. Example session

```
$ lxcp login --server tms.example.com
Open https://tms.example.com/device and enter WDJB-MJHT
Signed in to Example TMS for customer Northwind Outdoor as agent example-harness for Dana Weber.
Role translate. Permissions read, propose, commit. Expires January 19, 2027.

$ lxcp work list
wi_456  assigned  en-US > de-DE  translate  due Jan 6, 2027  Product guide, German

$ lxcp work accept wi_456
$ lxcp pull wi_456 --out ./wi_456
Wrote 4 units, 2 terms, 2 comments to ./wi_456

$ lxcp deliver wi_456 --from ./wi_456 --mode propose
3 proposed (p_1, p_2, p_3). Receipts rc_1001 to rc_1003.

$ lxcp events --follow
work.status_changed  wi_456  in_progress > delivered  submitted
```
