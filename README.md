# Localization Exchange and Context Protocol

> **NAME note.** Name chosen 2026-12-20: LXCP, Localization Exchange and Context Protocol. Home: lxcp.org.
> Every occurrence is driven from four places: the NAME note at the top of each file, the JSON Schema `$id` base
> `https://lxcp.org/schema/0.4/`, the media type `application/lxcp+json`, and the well-known path
> `/.well-known/lxcp`. To rename, find and replace the full name and `lxcp` in any letter case (`lxcp`, `LXCP`,
> including file names such as `lxcp-0.4.md`, `lxcp-manifest.json`, `lxcp-result.json`), and the domain `lxcp.org`.

**Status: 0.4 draft (2026-12-20), "manual tested".** Not stable. Anything may change before 1.0. 0.3 folded in
what the first live runs of a manual client against real tools showed; 0.4 adds a compact manual form that makes
manuals 25 to 45 percent shorter with no change in what a client does (spec sections 14.17 and 23).

## What it is

An open protocol for the live exchange of translation work between a translation management system (TMS) or
CAT server and any tool that does the work: a translator's CAT tool, an agent harness, a script, a dashboard.

File formats for translation (XLIFF, TMX, TBX) are standard. The conversation around them is not. Every vendor
has its own API and, lately, its own MCP server, and most of them are reachable only by administrators. This
protocol covers that one missing layer:

- **find the tool** (a manual or a discovery card at a well-known URL, or a manual from a registry),
- **sign in** (a menu: API key, personal token, device code, OAuth), always ending in the same scope: one
  customer, optionally one work item, a role, and permissions to read, propose or commit,
- **find my work** (a work list, offers, accept, decline, lease),
- **pull the work** (segments aligned with XLIFF 2.2, terms shaped like TBX, TM matches shaped like TMX, style,
  notes, comments),
- **deliver** (per segment or as a returned bilingual file; stale writes refused; safe retries),
- **hear about changes** (events, by polling or from a native feed),
- **record who or what produced each text** (a provenance receipt),
- with **safety rules**: client text is data, never instructions; an agent never accepts its own proposal; one
  credential never mixes customers.

It does not standardize workflows, QA taxonomies, TM policy, pricing or how tools learn. Those are where tools
compete.

## No server required

LXCP works like a set of directions an agent follows, not like a server someone has to run.

The core is the **LXCP manual**: a JSON document that says, for one tool, how each LXCP operation maps onto the
tool's **existing** native API. URL templates, method, sign-in, request fields, how the answer becomes LXCP
objects, tables that map the tool's status values to LXCP values, paging, a recipe for tools that take work back
only as a bilingual file, and which operations the tool cannot do. An LXCP client reads the manual and calls the
native API directly. A tool vendor publishes a manual and changes nothing else; anyone can publish one for a tool
whose vendor never does. Each call in a manual is a UTCP HTTP call template, so UTCP clients can use it too.

Because the tool does not know LXCP, the safety rules become duties of the client in manual mode: they are
**trusted, not enforced**, and the spec says exactly which guarantees are weaker (spec section 15.8). A tool that
wants the rules enforced by the server can implement **LXCP native**, the HTTP binding (OpenAPI 3.1 with an
Arazzo workflow), and earn the "LXCP compatible" mark. A tool with no API at all can use the **package folder**: a
folder of files, no network.

| Way | The tool provides | Rules |
|---|---|---|
| Manual (core) | Its existing API, plus a published manual (by the vendor or anyone) | Kept by the client: trusted, not enforced |
| Native (optional) | The LXCP HTTP binding, a discovery card, OpenAPI | Enforced by the server |
| Package folder | A folder of files in and out | Checked by the importer |

## Who it is for

- **Translators and agent builders** who run their own tools and want to pull work and deliver back without
  downloading and uploading files by hand.
- **Small agencies** with their own pipelines.
- **CAT tool makers**, open source and commercial, who want one connector instead of one per TMS.
- **TMS makers** who want any harness or agent to work with them without a custom integration: publish a manual
  today, go native later if you want enforced rules.
- **Manual authors** who describe an existing product's API so that LXCP clients can use it, with no adapter
  server in between.

## Adoption levels

| Level | What an implementer does | Who it suits | Mark |
|---|---|---|---|
| 0 | Package folder: the work package and the result as files with a manifest | Tools with no API, desktop CAT tools, watched folders | implements level 0 |
| M | Manual: a published manual validates, and a reference client completed the core workflow against the live tool | Any tool with an API, with no change to the tool | works with LXCP |
| N1 | Native read: discovery card, sign-in, work list, work package over the LXCP HTTP binding | Tools that want LXCP endpoints | implements native level 1 |
| N2 | Native write: accept and decline, deliver with stale refusal and idempotency, submit, event feed | Full server-side support | implements native level 2 |
| N3 | Native verified: provenance receipts and the safety rules, enforced and tested by the conformance suite | | **LXCP compatible** |

## What is in this folder

| Path | Contents |
|---|---|
| `spec/lxcp-0.4.md` | The normative specification. |
| `schema/` | JSON Schema 2020-12 for every object: the source of truth for shapes. `schema/manual.json` defines the manual. |
| `examples/manuals/` | Example manuals: a string-based tool, a file-based CAT server, a self-hosted review tool showing the 0.3 constructs, and a native server's identity manual, all in the compact form. |
| `openapi/lxcp-0.4.openapi.yaml` | The native HTTP binding (OpenAPI 3.1). |
| `openapi/lxcp-0.4.arazzo.yaml` | The native core workflow: discover, sign in, list work, accept, pull, deliver, submit, poll events (Arazzo 1.0.1). |
| `bindings/` | UTCP (an LXCP manual as a UTCP manual profile), MCP, command line, and the level 0 package folder. |
| `mappings/` | XLIFF 2.2, TBX and TMX, and vendor status and object mappings from public documentation. |
| `examples/exchange/` | A full worked native exchange as request and response pairs, from the card to the receipt. |
| `examples/package-folder/` | A level 0 package folder with a result. |
| `conformance/README.md` | The test list per level, for manuals, servers and clients. |
| `extensions/REGISTRY.md` | Reserved and assigned extension prefixes. |
| `OPEN-QUESTIONS.md` | Everything undecided, with recommended answers. |
| `tools/check.py` | Validates the schemas, every example and manual (expanded from the compact form, with consistency checks), the folder hashes, the OpenAPI and Arazzo files. |
| `tools/expand.py` | Reference expander: compact manual to long form (spec 14.17). `tools/compact.py` goes the other way and refuses output that does not expand back. |

Run the checks with Python 3.11 or newer and `pip install pyyaml jsonschema`:

```
python tools/check.py
```

## Implementations

| Implementation | Kind | Level | Status |
|---|---|---|---|
| Localization OS (Patois Labs) | TMS, reference implementation | aiming at native 3 | in progress |

Add a row by pull request with a published conformance report.

## Licence (intent)

- Specification text and other prose: Creative Commons Attribution 4.0 (CC BY 4.0).
- Schemas, OpenAPI and Arazzo files, examples and code: Apache License 2.0.
- No fee for the specification, ever. Contributors keep their copyright.
- A legal review of the final texts is planned before the first public release.
- Licence texts: [LICENSE](LICENSE) (Apache 2.0) and [LICENSE-DOCS](LICENSE-DOCS) (CC BY 4.0).

## Governance (intent)

The protocol is meant to be neutral from day one: its own name, repository and site, no product names in the
specification, and an implementations table where every product is one row. Once two independent outside
implementations pass the conformance suite, the name, repository and specification will be handed to a neutral
home (a Linux Foundation project or a W3C Community Group). Until then, changes go through public proposals that
need a working prototype before acceptance and a conformance test before they are final.

Versioning: 0.x until two independent implementations pass the conformance suite, then 1.0. From 1.0, minor
versions only add optional things.
