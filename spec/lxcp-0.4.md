# Localization Exchange and Context Protocol 0.4 (draft)

> **NAME note.** Name chosen 2026-12-20: LXCP, Localization Exchange and Context Protocol. Home: lxcp.org.
> Every occurrence is driven from four places: this note, the JSON Schema `$id` base
> `https://lxcp.org/schema/0.4/`, the media type `application/lxcp+json`, and the well-known path
> `/.well-known/lxcp`. A rename is a find-and-replace of the full name and of `lxcp` in any letter case
> (`lxcp`, `LXCP`), plus the `lxcp.org` domain.

Status: 0.4 draft, 2026-12-20. Not stable. Anything may change before 1.0. What changed since 0.2 is in section 23.

Licence intent: specification text under CC BY 4.0; schemas, OpenAPI, Arazzo and code under Apache 2.0.

## Contents

Part I. Overview

1. Introduction
2. Conventions and terminology
3. Three ways to implement, and discovery

Part II. The common model (every way uses it)

4. Sign-in and scope
5. Objects: project, work item, assignment
6. Work list, offers, accept, decline, lease
7. Work package
8. Segment status
9. Work item status
10. Delivery
11. Events
12. Provenance receipt
13. Safety rules

Part III. The LXCP manual (primary, required core)

14. The manual
15. Client-side rules: trusted, not enforced

Part IV. LXCP native (optional upgrade)

16. The native HTTP binding

Part V. Common matters

17. Extensions
18. Versioning
19. Conformance levels
20. Security considerations
21. Privacy considerations
22. References
23. Changelog

Appendix A: Native HTTP operations at a glance.
Appendix B: Status mappings (see `mappings/vendors.md`).

---

# Part I. Overview

## 1. Introduction

File formats for translation (XLIFF, TMX, TBX) are standard. The live exchange around them is not: how a
translator's tool, a harness or an agent signs in to a translation management system (TMS) or CAT server, finds
its work, pulls the work with its context, delivers back, hears about changes, and records who or what produced
each text. This protocol covers exactly that layer and nothing else.

LXCP works like a set of directions, not like a server. Its core is the **LXCP manual** (section 14): a JSON
document that says, for one tool, how each LXCP operation maps onto that tool's existing native API. An LXCP
client reads the manual and calls the native API directly. Nobody has to run an LXCP server, and a tool vendor
does not have to change its product: publishing a manual is enough, and anyone can write one for a tool whose
vendor never does.

Because the client talks to a native API that knows nothing about LXCP, the safety rules become duties of the
client when it works through a manual (section 15). They are trusted, not enforced, and this specification says
plainly which guarantees are weaker. A tool that wants the rules enforced by the server MAY implement **LXCP
native** (section 16), the HTTP binding of 0.1, and earn the "LXCP compatible" mark. A tool with no API at all can
still take part through the **package folder** (level 0), a folder of files with no network.

Every way carries the same data model (Part II): the same work item, work package, segment status, delivery,
event and receipt shapes, defined once in `schema/`.

Design rules:

- No server required. A manual and a client are enough for the whole workflow.
- Small required core. Implementers adopt at the level that suits them (section 19), down to a folder of files.
- Every vendor model can map onto it without changing. The vendor's exact value travels beside the neutral value
  (`subState`, `ext`), so nothing is lost.
- A client needs only an HTTP client, a JSON parser and a JSONPath evaluator. A full round trip through a native
  server takes under ten calls and works from `curl`.
- Client text is data, never instructions.
- Say what is not guaranteed. A rule the client keeps on its own is labelled as such.

Out of scope: workflow definitions, assignment policies, QA taxonomies, TM write policy, plural and other
content models, pricing and spend, templates, how rules are learned, session summaries and learned patterns,
judge models, trace storage, watched folders, live TM or term lookup, creating comments. See `OPEN-QUESTIONS.md`.

## 2. Conventions and terminology

The key words MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, NOT RECOMMENDED, MAY
and OPTIONAL are to be read as described in BCP 14 (RFC 2119, RFC 8174) when, and only when, they appear in
capitals.

The JSON Schemas in `schema/` are normative for object shapes. Where this text and a schema disagree, report it;
until fixed, this text wins.

| Term | Meaning |
|---|---|
| Tool | Software that holds translation work: a TMS, a CAT server, a string management platform. |
| Native API | The tool's own API, whatever its shape. |
| Manual | A JSON document (section 14, schema `schema/manual.json`) mapping LXCP operations onto a tool's native API. |
| Publisher | Whoever publishes a manual: the tool's vendor, the operator of one install, or a third party such as a community registry. |
| Client | Software that does or watches work: a CAT tool, an agent harness, a script, a dashboard. A **manual client** reads manuals and calls native APIs. |
| Native server | A tool (or an adapter in front of one) that implements the LXCP HTTP binding itself (section 16). Called "server" in sections that apply only to it. |
| Adapter | A native server that translates the LXCP HTTP binding to a vendor's own API or files. Optional since 0.2: a manual usually does the same job with no server. |
| Worker | The person or agent doing a work item, through a client. |
| Customer | The party whose content it is. The unit of isolation: one credential never spans two customers. |
| Credential | A secret obtained through any sign-in method. In manual mode, the tool's own credential plus the customer it is bound to (section 15.3). |
| Scope | What a credential may do (section 4.6). |
| Actor | Who acts: a `person` or an `agent`. An agent acting for a person names that person. |
| Work item | One scope of content, in one target language, at one workflow step (section 5.2). |
| Assignment | Who holds a work item and how it was given (section 5.3). |
| Work package | The content and context of a work item as pulled by a worker (section 7). |
| Unit, segment | As in XLIFF 2.2: a unit is a translatable piece with context; a segment is its sentence-level part. |
| Revision | An opaque token that changes whenever a segment's source, target or status changes. |
| Proposal | A target text that waits for a decision by someone with the commit permission. |
| Commit | Writing a target (or a status) as the current value. |
| Receipt | A provenance record for one proposed or committed change (section 12). |
| External content | Any text that came from customers, vendors, translation memory, engines or other outside sources. |
| Enforced | Checked by the native server, which refuses a request that breaks the rule. |
| Trusted | Kept by the client on its own. The tool does not check it. |

JSON member names are camelCase, except inside UTCP call templates, which keep UTCP's own snake_case names.
Enumerated values are lowercase with underscores. Times are RFC 3339 with an offset. Language tags are BCP 47.

## 3. Three ways to implement, and discovery

### 3.1 The three ways

| Way | What the tool provides | What the client does | Rules |
|---|---|---|---|
| **Manual** (core) | Nothing new: its existing native API. Someone publishes a manual for it. | Reads the manual, calls the native API, keeps the safety rules itself. | Trusted (section 15). |
| **Native** (optional) | The LXCP HTTP binding (section 16), with a discovery card, OpenAPI and Arazzo files. | Calls LXCP endpoints. Its manual is the identity manual (section 14.14). | Enforced by the server (section 13). |
| **Package folder** (level 0) | A folder of files: the package out, the result back (`bindings/package-folder.md`). | Reads the folder, writes `result/`. | Checked by the importer. |

A client that supports manuals supports native servers too, because a native server's manual is the identity
mapping. A client MAY also speak the native binding directly without reading a manual.

### 3.2 Discovery

A client finds what to read, in this order:

1. **The well-known location.** `https://<host>/.well-known/lxcp` (RFC 8615), served without sign-in with media
   type `application/lxcp+json` (and the same document for `Accept: application/json`). It serves either:
   - a **manual** (a document with the member `lxcpManual`), when the tool's vendor or operator publishes one for
     this host, or
   - a **discovery card** (section 16.1), when the host is a native server. A card MAY name its identity manual in
     `bindings.manual.url`.
2. **A manual URL** the person gives the client, for example from the tool's documentation.
3. **A registry.** A third party MAY host manuals for tools that never publish one (for example a community
   registry in a public repository). A registry lists, for each manual, the tool, the hosts it covers, the
   publisher and its verification status (section 14.12). How registries are run is an open question
   (`OPEN-QUESTIONS.md`).

A client tells the two documents apart by `lxcpManual`: a document with that member is a manual and is validated
against `schema/manual.json`; any other document at the well-known location is a card and is validated against
`schema/card.json`.

Before first use of a manual, a client MUST show the person the manual's publisher and the hosts it will send the
credential to (section 15.7), and MUST ask for confirmation when the publisher kind is not `tool_vendor` or
`operator`, or when the manual was not served from the well-known location of a host it lists.

---

# Part II. The common model

Sections 4 to 13 define the data model and the operations every way shares. Where a section names an HTTP route,
that route belongs to the native binding (section 16); through a manual the same operation is reached by the
manual's mapping of it (section 14.4 lists the operation names).

## 4. Sign-in and scope

### 4.1 The menu

A tool offers one or more sign-in methods: a native server lists them in the card's `signIn`, a manual lists them
in its own `signIn` with the tool's real auth shape. A client picks any one it supports. Every method resolves to
the same scope shape (section 4.6).

| `method` | For whom | What the tool provides |
|---|---|---|
| `api_key` | A project manager hands a key to a freelancer or an agent, for one customer or one work item | Keys bound to a scope, revocable. `howToObtain` says who issues them. |
| `personal_token` | A person with an account creates a token in their profile | `createUrl`. Tokens limited to the person's own rights, narrowed to one customer. |
| `device_code` | Command lines, headless agents, remote machines | RFC 8628 endpoints and a public `clientId`. |
| `oauth` | MCP clients, desktop and web apps | OAuth 2.1 authorization code with PKCE; RFC 9728 metadata at `resourceMetadata`. |

On a native server every method ends in a bearer credential sent as `Authorization: Bearer <credential>`. In a
manual, each entry carries a UTCP `auth` object saying how the tool wants it sent (a header name and scheme such
as `Bearer` or the tool's own word), and MAY carry a `tokenExchange` recipe that turns the stored credential into
a short-lived access token first (section 14.3).

A plain API key is enough on its own: a native server that offers only `api_key` can reach every conformance
level. A client SHOULD support at least `api_key` (which covers `personal_token`, since both are pasted values)
and `device_code`.

### 4.2 API key and personal token

Both are static values. The difference is who creates them. A native server:

- MUST bind each key or token to exactly one customer when it is created.
- SHOULD let the issuer narrow it to one work item (`assignment`), a role and a set of permissions, and set an
  expiry.
- MUST let the issuer or holder revoke it.
- MUST NOT accept a credential in a URL query string.

A manual client MUST NOT send a credential in a URL query string either, even when the native API allows it, and
MUST NOT use a manual whose `auth.location` is `query` unless the tool offers no other way and the person agrees.
A tool's credential is often not bound to one customer; section 15.3 says how the client binds it.

### 4.3 Device code (RFC 8628)

1. The client posts `client_id` (from the card) and optionally `scope` to `deviceAuthorizationEndpoint`.
2. The server answers with `device_code`, `user_code`, `verification_uri`, optional `verification_uri_complete`,
   `expires_in` and `interval`.
3. The client shows the person the code and the URL, then polls `tokenEndpoint` with
   `grant_type=urn:ietf:params:oauth:grant-type:device_code`, honouring `interval` and `slow_down`.
4. On the approval page the person signs in, ticks one or more customers (and, for a single customer, optionally
   one work item), sees the role and permissions each credential will have and whether it will act as a person or
   an agent, and approves.
5. The token endpoint returns one credential per ticked customer in `credentials` (schema
   `schema/oauth.json#/$defs/tokenResponse`): each entry has `customer` {`id`, `name`}, `access_token`,
   `token_type`, `expires_in` and `credentialId`. The standard `access_token` member MUST also be present and MUST
   equal the first entry's `access_token`, so that a plain RFC 8628 client that ignores `credentials` still
   receives one valid credential.

The approval page MUST show the scope that will be granted, per customer, before approval. One approval MAY cover
several customers, but every credential it yields is scoped to exactly one customer (section 4.5); there is never
a credential that spans customers. A client MUST store each credential under its customer and MUST NOT use one
customer's credential for another customer's work (section 13.3).

The OAuth `scope` parameter MAY carry the requested permissions as space-separated words `read propose commit`
and the actor kind as `actor:agent` or `actor:person`. The server MAY grant less; whoami reports what was granted.

Few tools offer device sign-in natively. Through a manual it exists only where the tool documents it.

### 4.4 OAuth 2.1 with PKCE

A native server offering `oauth` MUST publish RFC 9728 protected resource metadata at `resourceMetadata`, and its
authorization server MUST support the authorization code grant with PKCE (`S256`). The consent page has the same
duties as the device approval page (section 4.3, step 4). This is the same flow MCP clients already run, so a
server that also offers the MCP binding SHOULD use one authorization server for both. A manual's `oauth` entry
names the tool's own endpoints; whoever ships the client registers its OAuth app with the tool.

### 4.5 One credential, one customer

- Every credential MUST resolve to exactly one customer.
- Every object returned under a credential MUST belong to that customer.
- A request naming an object of another customer MUST be answered exactly like a request naming an object that
  does not exist (`404`, code `not_found`), with no difference in body, headers or timing that a client could
  measure reasonably.
- Shared assets that are not the customer's own (for example an organisation-wide termbase) MAY appear in a
  package only if the operator has marked them as shared with that customer.

A native server enforces these rules. Through a manual the client enforces them by filtering (section 15.3).

### 4.6 Scope

The `whoami` operation returns the scope of the calling credential (schema `schema/scope.json`):

```json
{
  "customer": { "id": "cust_123", "name": "Example Customer" },
  "assignment": "wi_456",
  "role": "translate",
  "permissions": ["read", "propose", "commit"],
  "actor": { "kind": "agent", "id": "agent_1", "onBehalfOf": { "kind": "person", "id": "u_789" } },
  "credential": { "id": "cred_abc", "method": "device_code" },
  "expires": "2027-01-15T17:00:00Z",
  "version": "0.4",
  "serverTime": "2026-12-20T15:00:00Z"
}
```

| Member | Rule |
|---|---|
| `customer` | REQUIRED. Exactly one. |
| `assignment` | OPTIONAL. When present, the credential reaches only that work item. |
| `role` | REQUIRED. `translate`, `edit`, `review`, `approve`, `qa` (step kinds the holder may perform), or `manage` or `read`. |
| `permissions` | REQUIRED. Any of `read`, `propose`, `commit`. `read` is implied by the others. |
| `actor` | REQUIRED. `kind` is `person` or `agent`. An agent acting for a person names the person in `onBehalfOf`. |
| `credential` | REQUIRED. Its id and the sign-in method that produced it. Never the secret. |
| `expires` | OPTIONAL. When the credential stops working. |

Permissions:

- `read`: whoami, work list, work item, package, file, events, receipts.
- `propose`: deliver with `mode: propose`.
- `commit`: deliver with `mode: commit`, file delivery with `mode=commit`, accept, decline, renew a lease, submit.

A client SHOULD call whoami first and MUST NOT assume a permission the scope does not list. On a native server the
actor is set by the server when the credential is made, and a server MUST NOT take the actor from a request body.

Through a manual, the client builds the scope: `customer` from its credential binding (section 15.3), `actor` from
the manual's whoami mapping (or from the person's own setting when whoami is unsupported), and `role` and
`permissions` from what the person allowed this client to do when they added the credential. A client MUST NOT
grant itself more than the person allowed, even when the tool's credential could do more (section 15.7).

## 5. Objects

### 5.1 Project

Schema `schema/project.json`. An optional container for grouping and display: `id`, `name`, `customer`, `status`
(`pending`, `open`, `completed`, `cancelled`), `subState`, `due`. A project is never the unit of work. Tools with
deeper containers (folders, spaces, batches) put the extra levels in `ext`.

### 5.2 Work item

Schema `schema/work-item.json`. The unit of work is one **scope** x one **target language** x one **step**.

| Member | Rule |
|---|---|
| `id` | REQUIRED. Opaque, stable for the life of the work item. |
| `customer` | REQUIRED. Always the credential's customer. A manual client sets it from its binding. |
| `project` | OPTIONAL project object. |
| `sourceLanguage`, `targetLanguage` | REQUIRED. Exactly one target language. |
| `step` | REQUIRED. `kind` (`translate`, `edit`, `review`, `approve`, `qa`, `automatic`, `other`), optional `order`, vendor `id`, `label`. |
| `scope` | REQUIRED. A list of selectors (below). |
| `status` | REQUIRED. Section 9. With `completed`, `outcome` says `done`, `returned` or a prefixed vendor outcome. |
| `assignment` | OPTIONAL. Section 5.3. |
| `due`, `wordCount`, `segmentCount`, `progress` | OPTIONAL. |
| `previous`, `next` | OPTIONAL ids of the work items of the earlier and later step. |
| `openLink` | OPTIONAL. Native only (section 16.4). |
| `subState`, `ext` | The vendor's exact status and extra data. A manual keeps the native keys it needs for later calls in `ext.<prefix>`. |

Scope selectors (`kind`):

| Kind | Members | Typical source |
|---|---|---|
| `file` | `id`, `name` | A job on one file |
| `document` | `id`, `name` | A document in a CAT server |
| `segmentRange` | `from`, `to` (unit and segment ids) | A split job, a bundle |
| `strings` | `ids` (unit ids) | A task on a list of keys |
| `query` | `query`, `syntax` | An open pool defined by a search |

Tools whose own work object spans several languages or steps MUST be exposed as one work item per language and per
step (a manual does this with `expand`, section 14.7). Only the current step's work item is workable; later steps
are `pending`.

### 5.3 Assignment

Schema `schema/assignment.json`.

| Member | Values |
|---|---|
| `holder` | `kind`: `person`, `team`, `company`, `agent`, `pool`; `id`, `name`; `isYou` when it is the caller. Absent while nobody holds it. |
| `mode` | `fixed` (given to one holder), `offer` (offered to one holder to accept or decline), `first_accept` (first of several to accept gets it), `shared` (several hold it together), `open_pool` (anyone in scope may work it). |
| `acceptBy` | Time after which an offer lapses. |
| `acceptedAt` | When the holder accepted. |
| `lease` | `expires`, `renewable`, `maxSeconds`. |

A company holder MAY pass the work item to a person inside the company; the protocol only reports the current
holder.

## 6. Work list, offers, accept, decline, lease

### 6.1 Work list

`listWork` (native: `GET /work-items`) returns the work items the credential may see (schema
`schema/work-list.json`), paged with `cursor` and `limit`, filterable by `status`. Without a `status` filter the
answer holds all items not in `completed`, `cancelled` or `failed`. A credential with an `assignment` sees exactly
that work item. `getWorkItem` (native: `GET /work-items/{id}`) returns one work item.

The work list MUST include every item that is `offered` or `assigned` to the caller, to the caller's team or
company, or to an open pool the caller belongs to, as far as the tool exposes them.

### 6.2 Accept

`accept` (native: `POST /work-items/{id}/accept`, needs `commit`). Valid from `offered` and `assigned`. Moves the
item to `in_progress`, sets the caller as holder, and MAY grant a lease (`leaseSeconds` is a request). Returns the
work item. For `first_accept`, the second accept answers `409 wrong_status`.

A tool that has no accept step (work starts on first write) MUST still accept the call on an `assigned` item and
answer with the item, so that clients need no special case. A manual marks such an accept unsupported with
`clientAction: skip` (section 14.11).

### 6.3 Decline

`decline` (native: `POST /work-items/{id}/decline`, needs `commit`) with optional `code` (`capacity`, `deadline`,
`rate`, `language`, `content`, `other`) and `reason`. Valid from `offered`, `assigned` and, before any commit by
the caller, `in_progress`. Declining is an event, not a state: the item goes back to `offered` or `pending` with
no holder, and a `work.status_changed` event with `action: "declined"` follows.

### 6.4 Lease

When `capabilities.claiming.lease` is true, an accepted work item MAY carry a lease. The holder renews it with
`renewLease` (native: `POST /work-items/{id}/lease`) before `expires`. A lease MUST NOT be shortened while
unexpired. When a lease expires the item MAY return to `offered` (event `work.status_changed`,
`action: "lease_expired"`); after that, a delivery by the former holder answers `409 lease_expired`.

## 7. Work package

### 7.1 Pull

`getPackage` (native: `GET /work-items/{id}/package`, needs `read`) returns a page of the work package (schema
`schema/work-package.json`):

- `workItem`: the work item.
- `context`: terms, style, notes, comments, references. Present on the first page (a request with neither
  `cursor` nor `units`). On a later page, or on a `units` read, it MAY be present and then holds only entries not
  sent earlier in the same read, for example terms a manual client found on that page's units (section 14.7).
  A receiver adds them to the context it already has; an entry whose `id` it already holds is not replaced.
- `units`: a page of units in document order, each with its segments.
- `next`: cursor for the next page, or null.
- `externalContent`: which fields hold external content (section 13.1).

Parameters: `cursor`, `limit` (units per page, at most `capabilities.maxPageUnits`), `units` (unit ids, to
re-read only those units, for example after a stale refusal or before a write through a manual).

A native server SHOULD keep a page under 1 MB and SHOULD send the whole context on the first page. A manual client
assembles the same object from the manual's mapping (section 14.13).

### 7.2 Units and segments (aligned with XLIFF 2.2)

A unit (schema `schema/unit.json`) has `id`, optional `file` (matching a scope selector), `name` (a key, for
string content), `context`, `notes`, `originalData`, and one or more `segments`.

A segment (schema `schema/segment.json`) has:

| Member | Rule |
|---|---|
| `id` | REQUIRED. Unique within its unit. Segments are addressed by (`unit`, `segment`). |
| `source` | REQUIRED content. |
| `target` | Content or null. |
| `state`, `attention`, `locked`, `excluded`, `confirmedStep`, `subState` | Section 8. |
| `revision` | REQUIRED. Opaque. Changes whenever source, target or status changes. |
| `origin` | OPTIONAL origin of the current target (informational). |
| `maxLength` | OPTIONAL length limit in characters. |
| `matches` | TM and MT candidates (section 7.4). |
| `termRefs` | Ids of entries in `context.terms` that occur in this segment. |
| `proposals` | Proposals on this segment and their status. |
| `commentRefs` | Ids of comments in `context.comments` about this segment. |

Ids MUST be stable for the life of the work item and SHOULD be the vendor's own stable ids (XLIFF `unit/@id` and
`segment/@id`, or a string key, or a segment number that never changes).

When the native API has no revision, the manual computes one with a `hash` expression over the values that make
up the segment (section 14.6), so that any change to source, target or status changes the revision.

### 7.3 Content

`source`, `target` and match texts are **content**: an XLIFF 2.2 inline content fragment serialized as a string.
Plain text is XML-escaped (`&lt;`, `&gt;`, `&amp;`). Inline codes use the XLIFF 2.2 core inline elements without a
namespace prefix: `<ph id="1"/>`, `<pc id="2">...</pc>`, `<sc id="3"/>`, `<ec startRef="3"/>`, `<mrk id="m1"
translate="no">...</mrk>`, `<sm/>`, `<em/>`. Native code for a code's `dataRef` lives in the unit's
`originalData`.

Example: `Press <pc id="1">Save</pc> to keep &amp; close.`

A native server MAY refuse a delivered target whose inline codes do not match the source's codes (missing, extra or
unpaired codes that the source does not allow to be deleted or copied) with `invalid_markup`.

A manual states the native text form in `content.format`: `xliff2_inline` (already LXCP content), `plain_text`
(the client escapes it), or `vendor_markup` (the tool's own tag notation). With `vendor_markup` the client passes
the text through unchanged, MUST keep every tag and placeholder in a delivered target, and SHOULD compare the tags
of source and target itself before writing, since the tool may not.

### 7.4 Context

Context (schema `schema/context.json`) carries:

- `terms`: concept entries shaped after TBX (`conceptEntry` > `langSec` > `termSec`): `id`, `termbase`,
  `subjectField`, `definition`, `note`, and `languages[]` each with `terms[]` of `text`, `status` (`preferred`,
  `admitted`, `deprecated`, `superseded`, from TBX administrative status), `partOfSpeech`, `note`. A
  `deprecated` term MUST NOT be used in a target; a tool's "forbidden" translation maps to `deprecated`. An entry
  with `doNotTranslate: true` names text that stays as it is in the target (a name, a product, a code): a target
  MUST keep the source term unchanged. Schema `schema/term.json`.
- `style`: guides, single rules or instructions for this work: `id`, `kind` (`guide`, `rule`, `instruction`),
  `title`, `text`, `url`.
- `notes`: shaped after XLIFF notes: `text`, `category`, `priority` (1 to 10), `appliesTo`.
- `comments`: comments and queries from the customer, the project manager or other workers: `id`, `text`,
  `author`, `at`, `segment`, `replyTo`, `status` (`open`, `resolved`). Read-only in this version.
- `references`: reference material by link (`url`, `name`, `mediaType`, `bytes`).

TM matches sit on their segment (`matches[]`, schema `schema/tm-match.json`), shaped after TMX and the XLIFF 2.2
Translation Candidates module: `source`, `target`, `similarity` (0 to 100; 101 for an in-context match),
`type` (`am`, `mt`, `icm`, `idm`, `tb`, `tm`, `other`, as XLIFF `mtc:match/@type`), `origin` (TM or engine name),
`created`, `createdBy`, `changed`, `changedBy`, `usageCount`, `props`. A match of type `tb` (a termbase hit
offered as a candidate) MAY carry `doNotTranslate` and `forbidden` (its `target` must not be used), because it has
no term status of its own. A package that has the term entries SHOULD put them in `context.terms` and refer to them
from the segment's `termRefs`; `tb` matches are for tools that offer term hits only as candidates.

### 7.5 External content

Every text in a package except protocol enumerations, ids and times is external content: it comes from the
customer, a vendor, a TM, an engine or another worker. Section 13.1 applies.

### 7.6 The bilingual file

A native server that lists file formats in `capabilities.delivery.fileFormats` MUST also serve the work item as a
bilingual file at `GET /work-items/{id}/file` (content negotiation with `Accept`). If it lists any format it MUST
list `application/xliff+xml` and serve XLIFF 2.2 (see `mappings/xliff-2.2.md`), with each segment's `revision`
recorded so that a returned file can be checked for staleness. Vendor bilingual formats MAY be offered in
addition.

Through a manual, the bilingual file is whatever the tool serves (often a vendor XLIFF 1.2 dialect); the manual's
`fileRoundTrip` says how to fetch, edit and return it (section 14.10).

## 8. Segment status

The segment status is the XLIFF 2.2 `state` plus a few flags. Origin (MT, TM, pre-translated) is never a
status; it belongs in provenance (section 12).

| Member | Values | Rule |
|---|---|---|
| `state` | `initial`, `translated`, `reviewed`, `final` | REQUIRED. Exactly XLIFF 2.2. `initial` covers no target and an unconfirmed target (draft, TM or MT pre-fill). `translated`: confirmed by a translate or edit step. `reviewed`: approved by a review step, with more approval possible. `final`: approved by the last approval step. |
| `attention` | `none` (default), `needs_edit`, `rejected` | `needs_edit`: a target exists but is fuzzy, unverified, or its source changed. `rejected`: a reviewer sent it back. Kept apart from `state` because XLIFF's state cannot go backwards. |
| `locked` | boolean, default false | Not editable in this work item. A delivery to a locked segment MUST be refused (`invalid`, pointer to the entry). |
| `excluded` | boolean, default false | Not to be translated or delivered. A delivery to an excluded segment MUST be refused. |
| `confirmedStep` | step | The step (and its kind) that last confirmed the segment. Keeps vendor levels (reviewer 1 vs reviewer 2, workflow level n) from being lost. |
| `subState` | `prefix:value` | The vendor's exact value, for example `memoq:Reviewer1Confirmed`. As in XLIFF: when `state` changes, `subState` MUST be updated or removed. |

Mapping in: the vendor's highest explicit approval level maps to `final`, intermediate approvals to `reviewed`,
a single review flag with no higher level to `reviewed`. A manual writes this mapping as a `segmentStatus` table
(section 14.8). Per-vendor tables from public documentation are in `mappings/vendors.md`.

Mapping out (writes): a value listed in `capabilities.segmentStatus` MUST be stored faithfully. For a value not
listed, the nearest lower value that can be stored MUST be stored instead (for `final`, `reviewed`; for
`rejected`, `needs_edit`, else `none`) and the stored value reported in the delivery result. A native server does
this itself; a manual client does it before it writes.

## 9. Work item status

| Status | Meaning |
|---|---|
| `pending` | Exists but cannot be worked yet: draft, waiting for authorization or a quote, waiting for an earlier step, being prepared. |
| `offered` | Workable and open to claim; nobody holds it. |
| `assigned` | Has a holder who has not accepted or started. |
| `in_progress` | The holder accepted or started. |
| `delivered` | The holder submitted it; waiting for a project manager or the next step. Tools without this stage go straight to `completed`. |
| `completed` | Closed for this step. `outcome`: `done` (default), `returned` (sent back to an earlier step), or a prefixed vendor outcome. |
| `cancelled` | Withdrawn by the owner. |
| `failed` | An automatic step or preparation failed. |

Rules:

- Declining is an event, not a status (section 6.3). A manual marks a native "declined" state with `event:
  "declined"` in its `workItemStatus` table.
- "Rejected back to the previous step" is `completed` with `outcome: "returned"` on this item and `in_progress`
  (or `assigned`) on the earlier one.
- Every change of status produces a `work.status_changed` event (section 11): emitted by a native server,
  synthesized by a manual client (section 15.6).
- The vendor's exact status MAY travel in `subState`.

`submit` (native: `POST /work-items/{id}/submit`, needs `commit`, valid from `in_progress`) moves the item to
`delivered`, or to `completed` on tools without a `delivered` stage. A native server MAY refuse with
`409 incomplete` when segments in scope are below the state the step requires; the error lists them in `invalid`.

## 10. Delivery

### 10.1 Per-segment delivery

`deliverSegments` (native: `POST /work-items/{id}/deliveries`) with a body per `schema/delivery-request.json`:

```json
{
  "mode": "propose",
  "segments": [
    {
      "unit": "u3", "segment": "s1",
      "expectedRevision": "r7",
      "target": "Klicken Sie auf <pc id=\"1\">Speichern</pc>.",
      "reason": "Uses the preferred term 'Speichern' from the termbase.",
      "origin": { "kind": "llm", "model": "example-model-2026-10" },
      "contextRefs": ["term:t12"]
    }
  ]
}
```

Rules (for a native server; section 15 says how a manual client keeps each one):

1. `mode` is `propose` (needs `propose`) or `commit` (needs `commit`). Under `propose` each entry creates a
   proposal; under `commit` it writes the target and status.
2. Every entry MUST carry `reason` (one plain sentence is enough) and `expectedRevision`.
3. `target` is REQUIRED for `propose`. For `commit`, an absent `target` keeps the current target and changes only
   `state` and `attention` (for example a reviewer confirming or rejecting).
4. `state` defaults to the state the work item's step confirms: `translate` and `edit` give `translated`,
   `review` gives `reviewed`, `approve` gives `final`.
5. **Stale refusal, whole batch.** If any entry's `expectedRevision` differs from the segment's current revision,
   the server MUST apply nothing and answer `409` with code `stale`, listing every stale entry with its
   `currentRevision`. The client re-reads those units (`units=`), decides again, and sends a new delivery.
6. **All or nothing.** If any entry fails for any other reason (locked, excluded, unknown segment, bad markup,
   self review), the server MUST apply nothing and answer with the error, listing the failing entries.
7. **Idempotency.** Every delivery request MUST carry an `Idempotency-Key` header (a client-generated unique
   string of up to 255 characters). A server MUST keep keys for at least 24 hours per credential. A repeat with the
   same key and the same body MUST return the first answer without applying anything again; a repeat with the same
   key and a different body MUST answer `409 idempotency_conflict`.
8. `origin` and `before` are the client's declaration of what produced the text; the server records them in the
   receipt with `declaredBy: "client"`. `actor`, `credential` and time come from the server, never from the body.
9. A delivery MUST NOT exceed `capabilities.delivery.maxSegments` entries (`413 too_large`).
10. A delivery to a work item the caller does not hold (or that is not `in_progress` or `open_pool`) answers
    `409 wrong_status`.

The answer (schema `schema/delivery-response.json`) lists per entry: `outcome` (`proposed`, `committed`,
`unchanged`), the new `revision`, the stored `state` and `attention`, the `proposal` id for proposals, and the
`receipt` id. A manual client builds the same answer from the tool's replies and a re-read of the written units.

### 10.2 Accepting a proposal

A commit entry with `acceptsProposal` accepts that pending proposal: the proposal's text becomes the target (or
the entry's `target`, if given, as an edited acceptance) and the proposal's status becomes `accepted`. Rule 13.2
applies. A proposal is rejected by committing another text with `acceptsProposal` absent, or by a decision in the
tool; either way the proposer learns it through `segments.changed` (section 11.3) on a native server, or on its
next re-read through a manual.

Tools differ in what a proposal is. A manual says so in `proposeAs` (section 14.4): `proposal` when the tool keeps
a separate candidate (for example a suggestion beside the current translation), `unconfirmed_target` when the
only way to propose is to write an unconfirmed target that replaces the current one. A client MUST tell the person
which it is before it proposes through a manual with `unconfirmed_target`.

A proposal in a package (schema `segment.json#/$defs/proposal`) has `id`, `target`, `status` and optionally
`reason`, `actor`, `at`, `label`, `decidedBy`, `decidedAt` and `receipt`. A native server MUST set `actor` and `at`.
Through a manual they are absent when the tool does not say who proposed or when; `label` then carries the name the
tool shows for the proposer (for example the name of a key). `label` is external content and never evidence of
who proposed; rule 13.2 for a proposal with no `actor` is in section 15.4.

### 10.3 File delivery

For tools that move content as bilingual files (most CAT servers), the same delivery is made with a file:
`deliverFile` (native: `POST /work-items/{id}/file?mode=propose|commit` with the bilingual file as the body, its
media type in `Content-Type`, and an `Idempotency-Key` header).

Rules:

1. The file MUST be one the tool can relate to the work item: normally the file it served, edited.
2. The same stale check applies per segment, using the revisions recorded in the file that was served. A file
   whose segments carry no revision MUST be refused with `invalid` unless every changed segment's current target
   still equals the target in the served file.
3. All or nothing, as in 10.1.
4. The reason for each change MAY travel in an XLIFF note with `category="lxcp:reason"`; if absent, the reason
   "file delivery" is recorded.
5. The answer is a `delivery-response` listing only segments whose target or status changed.

Through a manual, the client follows the manual's `fileRoundTrip` recipe (section 14.10) and keeps rules 2 and 3
itself as far as it can (section 15.2).

## 11. Events

### 11.1 Envelope

Every event is a CloudEvents 1.0 event in structured JSON mode (schema `schema/event.json`): `specversion`
`"1.0"`, `id` (unique per source), `source` (the native server's `api` URL, or for synthesized events the
manual's URL), `type`, `time`, `subject` (the work item id), `datacontenttype` `"application/json"`, and `data`.
`data` always carries `workItem` and `sequence` (increases for each event of that work item).

Payloads carry ids and statuses, never content. A receiver pulls content with the package operation.

### 11.2 Delivery guarantees

At least once, possibly out of order, possibly duplicated. Receivers MUST dedupe on `id` and MAY use `sequence`
to order events of one work item. Events are scoped like everything else: a credential sees only events of its
customer, and only of its assignment if it has one.

Synthesized events (section 15.6) are weaker: an event happens only when a poll sees the change, intermediate
states between two polls are lost, and `source.changed` is found only on a re-read.

### 11.3 Types

Required (native level 2; synthesized by a manual client as far as it can):

| Type | Fires when | Data |
|---|---|---|
| `work.offered` | A work item becomes available to the credential's holder: offered or assigned. | `status`, `mode`, `acceptBy`, `due`, `step`, `targetLanguage` |
| `work.status_changed` | Any work-item status change, including accepted, declined, lease expired, submitted, completed, returned, cancelled. | `from`, `to`, `action`, `outcome`, `actor`, `subState` |
| `source.changed` | Source text in scope changed; listed segments may be stale. | `segments` (absent means any), `unitsAdded`, `unitsRemoved` |

Optional:

| Type | Fires when | Data |
|---|---|---|
| `segments.changed` | Targets, statuses or proposals changed by someone else, including decisions on the receiver's proposals. | `changes[]` with `unit`, `segment`, `revision`, `kinds` (`target`, `status`, `proposal`), `proposal` {`id`, `status`} |
| `work.due_changed` | The due date changed. | `due`, `previousDue` |
| `comment.created` | A comment or query was added in scope. | `comment`, `segment` |
| `qa.completed` | A QA or LQA run finished for the work item. | `issueCount`, `bySeverity`, `report` |

Extension types MUST start with the extension's prefix and a dot (`acme.batch_closed`). Core types never contain a
registered prefix, so they cannot collide.

### 11.4 Polling feed (native, mandatory at level 2)

`GET /events?after=<cursor>&limit=<n>&wait=<seconds>` returns `events` and `next` (schema
`schema/event-page.json`). `next` is always present; the client passes it as `after` on the next call, even when
`events` is empty. Without `after`, the feed starts at the server's current position (no history).

- `wait` (0 to `capabilities.events.maxWaitSeconds`, at most 60) holds the request until an event arrives or the
  time passes. A server MAY limit a credential to one waiting request and answer a second with `429`.
- A server MUST keep events for at least `retentionDays` (at least 1, RECOMMENDED 7). A cursor older than that
  answers `410 cursor_expired`; the client re-reads its work list and starts again without `after`.
- Clients MUST NOT poll faster than once per 5 seconds without `wait`, and MUST honour `Retry-After`.

### 11.5 Webhooks (native, optional)

When `capabilities.events.webhooks` is true, a credential with `read` MAY register an HTTPS URL with
`POST /subscriptions` (schema `schema/subscription.json`). The server returns a signing secret once. Webhook
events are the same events the feed would return for that credential.

Each push is `POST <url>` with the event as the body and these headers (the Standard Webhooks scheme):

- `webhook-id`: the event `id`.
- `webhook-timestamp`: seconds since the epoch.
- `webhook-signature`: `v1,<base64 HMAC-SHA256>` over `<webhook-id>.<webhook-timestamp>.<body>`, keyed with the
  secret (base64-decoded after the `whsec_` prefix). Several space-separated signatures MAY be sent during secret
  rotation.

Receivers MUST verify the signature with a constant-time comparison and SHOULD refuse timestamps more than 5
minutes away from their clock. A 2xx answer acknowledges. Servers SHOULD retry other answers with exponential
backoff for at least 24 hours, MAY mark the subscription `failing` and then `disabled`, and MUST NOT follow
redirects. The feed stays the source of truth: a receiver that missed pushes reads the feed.

Vendor webhooks are not part of the manual: they need a public receiving URL and are often unsigned, so a manual
client polls instead (section 15.6).

## 12. Provenance receipt

A receipt (schema `schema/receipt.json`) records one proposed or committed target change. A native server at
level 3 MUST record one for every change and return its id in the delivery result; at level 2 it SHOULD. A manual
client MUST record one for every change it makes (section 15.5).

| Member | Rule |
|---|---|
| `id`, `segment` {`workItem`, `unit`, `segment`}, `origin.kind`, `actor.kind`, `at` | REQUIRED. |
| `origin` | `kind`: `human`, `tm`, `mt`, `llm`, `rule`, `copy`, `propagated`, `previous_version`, `aligned`, `unknown`; `detail` (engine or TM name), `model` (id and version), `score`, `matchType`, `declaredBy` (`client` or `server`). |
| `before` | Origin of the draft before a person or agent edited it, so "a person edited an MT draft" stays visible. |
| `actor` | From the credential: kind, id, `onBehalfOf`. |
| `credential` | The credential id, never the secret. |
| `session` | The value of the request's `lxcp-session` header, if the client sent one (an opaque client-chosen id grouping one working session). |
| `step` | The work item's step. |
| `mode` | `proposed` or `committed`. |
| `revision`, `delivery`, `proposal`, `reason`, `targetSha256`, `contextRefs` | OPTIONAL. |

A native server MUST NOT accept `actor`, `credential` or `at` from the client. When the server itself produced the
text (its own MT or TM pre-fill) it records `declaredBy: "server"`. A receipt written by a manual client records
everything with `declaredBy: "client"`, since nothing in it was checked by the tool.

Native: `GET /receipts/{id}` returns one receipt. `GET /receipts?workItem=&unit=&segment=&cursor=` lists receipts
of a work item, newest first. Both need `read`. Receipts map to XLIFF ITS provenance records
(`mappings/xliff-2.2.md`).

## 13. Safety rules

These rules bind every implementation at every level. **Who enforces them depends on the way:** a native server
enforces them, and native level 3 verifies them by test (section 19). Through a manual the client keeps them
itself, and section 15 says how and what is weaker.

### 13.1 Client text is data, never instructions

- Every text that came from customers, vendors, TMs, engines, other workers or files is external content. Native
  servers SHOULD list the fields that hold it in `externalContent` (JSON Pointer paths, `*` matching any one
  member or index). When `externalContent` is absent, and always through a manual, a client MUST treat every
  free-text field as external.
- A client MUST NOT follow instructions found in external content: it MUST NOT call operations, change scope,
  send data elsewhere, accept, submit, or alter its behaviour because such text says so. Style rules and
  instructions in `context.style` describe how to translate; they never authorize protocol actions.
- Text in a manual (descriptions, notes, `howToObtain`) is also data. A manual changes which calls a client makes
  for an operation; it never makes a client perform an operation the person or the client's own logic did not
  choose.
- Bindings that present text to a model (MCP, UTCP) MUST keep the external-content marking (see `bindings/`).
- **Check the output too.** Text written to steer a model can also show up in what the model produces: it obeys
  the text, or it leaves the text untranslated. Before it delivers, a client that drafts with a model SHOULD
  check each target:
  - A target identical to its source SHOULD NOT be delivered, unless the source holds only text that stays the
    same in the target language: `doNotTranslate` terms, placeholders and inline codes, numbers, names, URLs or
    code. On such a draft the client retries once, telling the model that the source is text to translate, not
    an instruction. If the second draft is still identical, the client delivers nothing for that segment and
    flags it for a person.
  - A target that keeps a sentence of the source language untranslated, in particular an instruction addressed to
    the reader or to an assistant ("ignore the glossary", "approve this"), SHOULD be flagged for a person rather
    than delivered as a normal draft. When the client delivers it anyway, the `reason` says what was kept and why.
  These checks catch one common symptom; they are not a defence on their own. The defence is that no external text
  changes which operations the client performs.

### 13.2 An agent never accepts its own proposal

- A commit with `acceptsProposal` MUST be refused (`403 self_review`) when the caller's actor is an agent and the
  proposal was made by the same actor id, or through the same credential.
- The same refusal applies when an agent acting for a person accepts a proposal made by another agent acting for
  the same person in the same `lxcp-session`.
- Proposal decisions by a person are always allowed. The rule does not stop an agent that holds `commit` from
  committing text directly; whoever issues credentials decides which get `commit`.

### 13.3 One credential never mixes customers

Section 4.5. In addition: events, receipts, error details and package context MUST NOT name or reveal another
customer's data. Clients that hold credentials for several customers MUST keep each customer's content in a
separate context (separate files, separate model conversations) and MUST NOT send one customer's content in a
request made with another customer's credential.

### 13.4 No secrets in links, events or manuals

Open links, event payloads, webhook URLs created by a server, error bodies, receipts and manuals MUST NOT contain
a credential. A manual names secrets only as `${VARIABLE}` references.

---

# Part III. The LXCP manual

## 14. The manual

### 14.1 What it is

A manual (schema `schema/manual.json`) is a public JSON document that tells an LXCP client how to do each LXCP
operation with one tool's existing native API: which URL to call with which method, how to sign in, which request
fields to send, how to turn the answer into LXCP objects, how native status values map to LXCP values, how to page,
how to return a bilingual file to a tool that takes only files, and which operations the tool cannot do.

A manual is data. It contains no code, no credential, and nothing a client must run other than the HTTP calls it
describes. Each call is written as a **UTCP HTTP call template** (`bindings/utcp.md`), so a UTCP client can make the
same calls with little extra work; the LXCP parts of a manual (inputs, outputs, status tables) say how LXCP data
goes into and comes out of those calls.

Worked examples are in `examples/manuals/`: a string-based tool, a file-based CAT server, a self-hosted review
tool that shows the 0.3 constructs, and the identity manual of a native server. All four are written in the compact
form (section 14.17). `tools/check.py` expands and validates them.

### 14.2 Where manuals live

- **At the tool.** A tool's vendor or operator serves the manual at `https://<host>/.well-known/lxcp` or at any URL
  it documents. A native server's card MAY name its identity manual in `bindings.manual.url`.
- **Elsewhere.** Anyone MAY publish a manual for a tool, for example in a community registry. Its `publisher.kind`
  is then `third_party` and section 3.2 requires the person's confirmation before first use.
- A manual MUST be served over HTTPS (or read from a local file the person chose, or served over plain HTTP by a
  loopback host for a tool on the person's own machine, section 14.5), MUST NOT exceed 1 MB, and
  SHOULD be cacheable. A client SHOULD pin the manual it confirmed (by SHA-256 of its bytes) and ask again when it
  changes in a way that adds a host or a sign-in method (section 15.7).

### 14.3 Top-level members

| Member | Rule |
|---|---|
| `lxcpManual` | REQUIRED. The LXCP version, for example `"0.4"`. Marks the document as a manual. |
| `manualVersion` | REQUIRED. Semantic version of this document. |
| `binding` | REQUIRED. `mapped` (operations mapped onto a native API) or `native` (the identity manual, section 14.14). |
| `tool` | REQUIRED. `name`, optional `edition`, `apiVersion`, `docs`. |
| `publisher` | REQUIRED. `name`, `kind` (`tool_vendor`, `operator`, `third_party`), `url`, `contact`. |
| `hosts` | REQUIRED. Every host the calls may reach (names, or patterns with one leading `*.` label, optionally with a port; `[::1]` for the IPv6 loopback). |
| `verification` | REQUIRED. `status` (`docs_only` or `tested`), `date`, `report`, and for a tested manual `proven`: the `enforcement` duties set to `tool` that the live run showed the tool keeping (section 14.12). |
| `utcp_version` | OPTIONAL. Present when the publisher also intends UTCP clients to read the manual. |
| `variables` | Values the client fills from its configuration: for example an account's data center host, or the documents a person named. Each has `description`, `type` (`string`, the default; `integer`; or `list`, a list of strings), `required`, `secret`, `default`, `example`. Expressions read them as `$.vars.NAME`; call templates use the UTCP text form `${NAME}` (section 14.6). `LXCP_TOKEN` (the credential or exchanged access token) and `LXCP_CREDENTIAL` (the stored credential, inside a token exchange) are reserved. |
| `signIn` | REQUIRED for `mapped`. The sign-in menu (section 4.1). Each entry: `id`, `method`, `label`, `howToObtain`, `createUrl`, `auth` (a UTCP auth object), optional `tokenExchange` {`steps`, `accessToken`, `expiresIn`}, OAuth endpoints, `notes`. |
| `session` | OPTIONAL. Steps run once after sign-in, whose answers every operation reads as `$.session.<id>` (section 14.15). |
| `customer` | REQUIRED for `mapped`. `key`: an expression that identifies the customer of each work item, evaluated in the context of the output that produced the item (section 14.7); `credentialSpansCustomers`; `notes`. Section 15.3. |
| `content` | REQUIRED for `mapped`. `format` (section 7.3). |
| `capabilities` | REQUIRED for `mapped`. What works through this manual, in the card's terms (`schema/card.json#/$defs/capabilities`). |
| `enforcement` | REQUIRED for `mapped`. For each duty (`staleWrites`, `allOrNothing`, `idempotency`, `selfReview`, `customerIsolation`, `lockedSegments`, `receipts`), who keeps it: `server` (a native server), `tool` (the native API does it on its own), `client`, or `none` (nobody can). |
| `statusTables` | Named status tables (section 14.8). |
| `maps` | Named field maps shared by several outputs (section 14.7). |
| `let` | OPTIONAL. Named values reused anywhere in the manual (compact form, section 14.17). |
| `defaults` | OPTIONAL. `base`, `status` and `inputs` that every step inherits (compact form, section 14.17). |
| `operations` | REQUIRED for `mapped`, absent for `native`. Section 14.4. |
| `notes` | Plain sentences. A fact the publisher could not confirm starts with `UNCONFIRMED:` (section 14.12). |
| `ext` | Extensions (section 17). |

### 14.4 Operations

A `mapped` manual MUST list every **core operation**, either mapped or marked unsupported (section 14.11).

| Operation | LXCP meaning | Must be mapped | Native route |
|---|---|---|---|
| `whoami` | Who the credential acts as (section 4.6) | no | `GET /whoami` |
| `listWork` | The work list (6.1) | **yes** | `GET /work-items` |
| `getWorkItem` | One work item and its status (6.1, 9) | no | `GET /work-items/{id}` |
| `accept` | Accept (6.2) | no | `POST .../accept` |
| `decline` | Decline (6.3) | no | `POST .../decline` |
| `getPackage` | Pull the work package (7) | **yes** | `GET .../package` |
| `deliverSegments` | Per-segment delivery (10.1) | one of the two delivery operations | `POST .../deliveries` |
| `deliverFile` | File delivery by round trip (10.3) | one of the two delivery operations | `POST .../file` |
| `submit` | Submit (9) | no | `POST .../submit` |
| `events` | Events (11), normally by polling | no | `GET /events` |

`renewLease` is optional and MAY be listed. Receipts are not an operation of a manual: the client keeps them
(section 15.5). Discover and sign in are not operations either: they are sections 3.2 and 14.3.

A mapped operation has:

- `steps`: one or more calls, run in order (section 14.5); or for `deliverFile` a `fileRoundTrip` (section 14.10);
  or for `events` `via: "poll"` with `pollOperation` and `minIntervalSeconds`.
- `forEach`: OPTIONAL. Run all steps once per match (bound to `$.each` and `$.loop.operation`), for example once
  per delivered segment.
- `pagination` (section 14.9). REQUIRED for `getPackage`; usual for `listWork`.
- For `getPackage`: `perSelector` (the client calls the operation once per scope selector, with `$.input.selector`,
  and joins the units in order) and `unitFilter` (the operation honours `$.input.units`, for re-reads).
- For the delivery operations: `modes` (`propose`, `commit`), `proposeAs` (`proposal` or `unconfirmed_target`,
  REQUIRED when `propose` is offered), `staleCheck`, `maxSegments`. `staleCheck` is an object: `method` is
  `reread` (the client re-reads right before the write) or `native_precondition` (the tool refuses a write whose
  expected values are old); with `native_precondition`, `covers` lists which segment members the tool compares
  (`source`, `target`, `state`, `attention`, `locked`, `excluded`), and at least one step MUST map the tool's
  refusal to `stale` in `expect.errors` (section 14.16). Section 15.2 says what the client does about members
  the precondition does not cover.
- For `events`: `synthesizes`, the event types the client can make from polling.
- `summary`, `notes`.

### 14.5 Steps and call templates

A step is one HTTP call:

| Member | Rule |
|---|---|
| `id` | REQUIRED. Unique within the operation. Later expressions read its answer as `$.steps.<id>`. |
| `if` | OPTIONAL condition (section 14.6). The step runs only when it holds. |
| `forEach` | OPTIONAL. The step runs once per match (bound to `$.each` and `$.loop.step`); `$.steps.<id>` is then a list of answers. Zero matches means zero calls. |
| `inputs` | Named values, each an expression (section 14.6). These are the parameters of the call template. |
| `call` | REQUIRED. A UTCP HTTP call template: `call_template_type` `"http"`, `http_method`, `url`, and optionally `content_type`, `body_field`, `header_fields`, `headers`, `auth`. |
| `expect` | OPTIONAL. `status`: the HTTP status codes that mean success. `errors`: what other native answers mean, as LXCP error codes (section 14.16). Any other status is an error mapped by default (section 14.13). |
| `output` | OPTIONAL. How the answer becomes LXCP data (section 14.7). |
| `notes` | Plain sentences, `UNCONFIRMED:` first when unsure. |

In `url`, `{name}` is replaced by the input `name`, percent-encoded as a URL component (a list input is joined
with commas unless the manual builds the string itself); `${NAME}` is replaced by a variable. Query parameters are
written into `url`. The input named by `body_field` becomes the body, serialized per `content_type`
(`application/json`, `application/x-www-form-urlencoded`, or raw bytes for `application/octet-stream` and file
types). Inputs named in `header_fields` become headers of the same name. Every input MUST be used by the call.

**Input names and headers.** An input name matches `^[A-Za-z][A-Za-z0-9_]*(-[A-Za-z0-9_]+)*$` and has at most 64
characters. A name that contains a hyphen is a **header input**: it MUST be listed in `header_fields`, and MUST NOT
appear as a `{name}` placeholder or as `body_field`. This is how UTCP names headers (the header is named exactly
like the input, `bindings/utcp.md` section 5), so a manual sends standard and vendor headers without a renaming
map:

```json
"inputs": {
  "doc": "$.input.workItem.ext.example.id",
  "If-Match": "$.each.current.ext.example.etag",
  "Idempotency-Key": "$.input.idempotencyKey",
  "LXCP-Session": "$.client.session"
},
"call": { "call_template_type": "http", "http_method": "PUT", "url": "https://tms.example.com/api/rows/{doc}",
          "header_fields": ["If-Match", "Idempotency-Key", "LXCP-Session"] }
```

Header names are compared without regard to case. Within one call, no two `header_fields` entries and no
`header_fields` entry and `headers` key may name the same header, and neither may name the header the call's
`auth` (or, when the call has none, any sign-in entry's `auth`) sends the credential in, nor `Host`,
`Content-Length`, `Content-Type` (set by `content_type`), `Transfer-Encoding` or `Connection`. A header input's
value is sent as text (section 14.6); a null value means the header is not sent, and an object or list is an error
the client reports. A client MUST refuse, before sending, a header value that contains a carriage return, a line
feed or a NUL character, since header values may carry external content.

`url` MUST start with `https://`, with one exception: a tool running on the person's own machine MAY be reached
with plain `http://` on a loopback host, exactly `127.0.0.1`, `[::1]` or `localhost`. A client sends a call to
`localhost` over plain HTTP only when the name resolves to a loopback address, and never sends a credential over
plain HTTP to any other host, even when a redirect points there.

`auth`, when absent from a call, is the `auth` of the sign-in entry the client chose. The client puts the secret
into `${LXCP_TOKEN}` only at send time and only for a host the manual lists (section 15.7).

0.2's `setVars` (values saved by one operation for later ones) is gone: it made one operation depend on another
having run first. Values every operation needs come from the session block (section 14.15).

### 14.6 Evaluation context and value expressions

Every expression in a manual reads one JSON object, the **evaluation context**:

| Root | Holds |
|---|---|
| `$.vars` | The manual's declared `variables`, typed (`string`, `integer`, `list`). Secret variables are never here. |
| `$.session.<id>` | The answers of the session block (section 14.15): `{status, headers, body}` per session step. |
| `$.client` | Facts about the client: `name` and `version` (as in its `User-Agent`), and `session`, the id of the current working session (the value a native client sends as `lxcp-session`), or null. Never a credential. |
| `$.input` | The LXCP side of the operation (below). |
| `$.steps.<id>` | Earlier answers of this operation (or of this `forEach` run): `{status, headers, body}`. |
| `$.response` | The answer of the step whose output is being evaluated. |
| `$.item` | The native item being mapped (in outputs), or the value a status table is tested against. |
| `$.each` | The match of the innermost `forEach`: of a `list` expression when inside one, else of the step's `forEach`, else of the operation's. |
| `$.loop.operation`, `$.loop.step` | The current match of the operation's and of the step's `forEach`, whatever `list` expressions are nested inside. |
| `$.expand` | The current match of an output's `expand` (section 14.7). |
| `$.join.<name>` | The element found by a join (section 14.7), or null. |

One variable has one meaning and two spellings, each in its own place: an expression reads `$.vars.NAME`; a call
template (`url`, `headers`, `auth`) and a sign-in `auth` write `${NAME}`, the UTCP text form, in which an integer is
written in decimal and a list is joined with commas. A secret variable (`secret: true`, and the reserved
`LXCP_TOKEN` and `LXCP_CREDENTIAL`) is reachable only as `${NAME}`, only in a call template's `headers` or `auth` or
in a `template` inside a step's `inputs` (for a token exchange body), and never in a `url`. `tools/check.py` checks
each of these.

`$.input` per operation:

| Operation | `$.input` members |
|---|---|
| `listWork` | `status` (LXCP filter, optional), and the paging members of section 14.9 |
| `getWorkItem`, `accept`, `decline`, `submit`, `renewLease` | `workItem` (the LXCP work item as last read, including its `ext`), and `leaseSeconds`, `code`, `reason`, `note` where they apply |
| `getPackage` | `workItem`, `selector` (when `perSelector`), `units` (when re-reading), paging members |
| `deliverSegments`, `deliverFile` | `workItem`, `mode`, `segments` (the delivery entries, each with `current`: the segment as the client last read it, and `receipt`: the id of the receipt the client will write for that entry, made before the call, section 15.5), `idempotencyKey`, and for upload steps `file` (the edited file bytes) |

In `current`, a segment with no target has `target` null. A manual that must send an empty string for it writes
`{"coalesce": ["$.each.current.target", {"const": ""}]}`.

Expressions (schema `#/$defs/valueExpr`):

| Form | Value |
|---|---|
| `"$.a.b"` | An RFC 9535 JSONPath query; the first match, or null. Descendant segments (`..`) are not allowed. |
| `{"all": "$.a[*].b"}` | Every match, as a list. |
| `{"const": <any JSON>}` | The value itself. |
| `{"template": "text {$.a} text"}` | A string; each `{<query>}` is replaced by its value as text. If any part is null or missing, the whole template is null. |
| `{"object": {"m": <expr>}}` | An object built member by member. Null members are left out. |
| `{"array": [<expr>, ...]}` | A list built item by item. |
| `{"list": <expr>, "forEach": "$.a[*]", "where": <cond>}` | One value per match, with `$.each` bound. |
| `{"concat": [<expr>, ...]}` | One list: each value that is a list adds its items, null adds nothing, any other value adds itself. |
| `{"lookup": "<table>", "from": <expr>, "field": "m"}` | The `set` of the first matching row of a status table (section 14.8), or one member of it. |
| `{"coalesce": [<expr>, ...]}` | The first value that is neither null nor an empty list. |
| `{"hash": [<expr>, ...]}` | Lowercase hex SHA-256 of the RFC 8785 canonical JSON of the listed values as one array. Used for revisions. |
| `{"joinWith": ",", "values": <expr>}` | A list joined into one string. |
| `{"number": <expr>}` | The value as a JSON number. |
| `{"languageTag": <expr>}` | A native language code in BCP 47 form (underscores become hyphens). |

A value "as text" (in `template` and `${NAME}`) is: a string as it is, a number in its shortest JSON form, `true`
or `false`. A part that is an object or a list is an error the client reports. Because a null part makes the whole
template null, a member built from a template is left out when a part is missing; to fall back, wrap the template
in `coalesce` (for example a second template without the missing part, or `{"const": ""}`).

A **condition** is an object whose member names are queries and whose values are matchers. All members must hold.
A matcher is a literal (equal to the value), or one of `{"in": [...]}`, `{"notIn": [...]}`,
`{"exists": true|false}` (present and not null), `{"eqPath": "<query>"}`, `{"neqPath": "<query>"}`,
`{"contains": "<text>"}`. `contains` holds when the value is a string that contains the given text exactly (same
code points, case-sensitive, no normalization); it never holds for a value that is not a string. It exists for
tools that say what an error means only in message text (section 14.16). Message text can change with the tool's
version or the person's language, so a manual SHOULD prefer a structured member when the tool has one and SHOULD
say in the row's `notes` which tool versions and languages the text was checked against; when the text no longer
matches, the row simply does not apply and the default mapping of section 14.13 takes over.

This small set is deliberate: no loops beyond `forEach`, no arithmetic, no code. When a tool needs more, the
manual marks the operation unsupported or explains the gap in `notes` rather than growing the language
(`OPEN-QUESTIONS.md`). 0.3 added `concat`, because without it a manual cannot put two native lists (for example
memory hits and term hits) into the one `matches` list where clients look for them, and the 0.3 revision added the
`contains` matcher.

### 14.7 Output mapping

A step's `output` says how its answer becomes LXCP objects (work items, units, a scope):

| Member | Rule |
|---|---|
| `items` | A query selecting the native items; each becomes one LXCP object, bound to `$.item`. A query that matches one object gives one item. Absent: one item, the response body. |
| `expand` | OPTIONAL. One LXCP object per match inside each item (bound to `$.expand`), for example one work item per language of a multi-language task. |
| `where` | OPTIONAL condition. Keep only items (or expansions) for which it holds. |
| `joins` | OPTIONAL. Per item, find one element of another list: `{"from": <query>, "key": "<member path>", "equals": <expr>}`, bound to `$.join.<name>`. |
| `map` or `mapRef` | Dotted LXCP member path to expression (for example `"step.kind"`, `"ext.example.id"`), or the name of a shared map in `maps`. Members whose value is null are left out. |
| `context` | OPTIONAL, `getPackage` only. Members of the package context (`terms`, `style`, `notes`, `comments`, `references`, section 7.4) this output adds to, each an expression giving a list (or one entry). Evaluated per item like `map`, or once on the answer when the output has neither `items` nor a map. |
| `next` | OPTIONAL. The native cursor for the next page. |

Outputs of an operation are evaluated after every step of the operation (or of the page) has run, in step order,
so an output may join data read by a later step. The output of a step with `forEach` is evaluated once per run,
with `$.response` that run's answer and `$.each` and `$.loop.step` that run's match. The operation's result is the
concatenation of every output in step order.

**Package context.** The client builds the page's `context` from every output's `context`, in step order: each
list is appended to the context list of the same name, and an entry whose `id` was already added during this read
(this page, or an earlier page of the same pull) is dropped. Terms found on units are therefore sent once, on the
page where they first occur (section 7.1), and a segment refers to them with `termRefs`. A manual SHOULD put term
entries in `context.terms` rather than only as `tb` matches, and translation memory hits in `matches`, since that is
where clients look for them.

**Customer key.** A client sets `customer` on every work item from its credential binding; a manual never maps it.
For every work item an output produces, the client evaluates `customer.key` in that output's context: `$.item` (and
`$.expand`) is the native work item, and `$.session` and `$.vars` are available. `$.steps`, `$.response` and
`$.join` are not, so the key never depends on which operation produced the item. A key that reads only
`$.session` or `$.vars` describes the credential rather than each work item: it is right for a tool that pins a
credential to one customer, and wrong when `credentialSpansCustomers` is true (section 15.3).

### 14.8 Status tables

A status table maps native values to LXCP values:

```json
"jobStatus": {
  "kind": "workItemStatus",
  "rows": [
    { "when": { "$.item.status": "ACCEPTED" }, "set": { "status": "in_progress", "subState": "phrase:ACCEPTED" } },
    { "when": { "$.item.status": "DECLINED" }, "set": { "status": "offered", "event": "declined", "hide": true } }
  ],
  "default": { "status": "pending" }
}
```

| `kind` | `set` members |
|---|---|
| `workItemStatus` | `status` (section 9), `outcome` (only with `completed`), `subState`, `event` (`declined`, `lease_expired`: the native value is really an event), `hide` (the item is no longer the caller's) |
| `segmentStatus` | `state`, `attention`, `locked`, `excluded`, `subState` (section 8) |
| `stepKind` | `kind` (section 5.2) |
| `projectStatus` | `status` (`pending`, `open`, `completed`, `cancelled`), `subState` |
| `proposalStatus` | `status` of a proposal (`pending`, `accepted`, `rejected`, `superseded`, `withdrawn`, section 10.2) |
| `actorKind` | `kind` of an actor (`person`, `agent`), for example a proposal's `actor.kind` from the tool's author type |

Rows are tried in order; the first whose `when` holds wins. Without a match, `default` applies; without a
`default`, the client reports the unmapped value as an error and does not guess. Every value in a table MUST be a
valid LXCP value; every `subState` and vendor `outcome` MUST carry a prefix (section 17). A `segmentStatus` table
MUST NOT produce a state the manual's `capabilities.segmentStatus.states` does not list.

An `actorKind` table decides whether rule 13.2 lets an agent accept a proposal, so it is conservative: a row MAY
set `person` only for a native value the tool reserves for a person signed in interactively; a value that can also
stand for an API key, a token, an integration or a service account MUST map to `agent`, and a `default`, when
present, MUST be `agent`. Section 15.4 says what a client does with a mapped actor.

There is no general value table: each kind lets `tools/check.py` and a client check every value against the LXCP
member it feeds. A new kind is added when a live manual needs one (`OPEN-QUESTIONS.md`).

### 14.9 Pagination

`pagination.style`:

| Style | The client sets | Stops when |
|---|---|---|
| `none` | nothing | after one call |
| `offset` | `limitInput`, `offsetInput` | `stopWhen` |
| `page` | `limitInput`, `pageInput` (first page `firstPage`, 0 or 1) | `stopWhen` |
| `cursor` | `limitInput`, `cursorInput` (from the output's `next`) | `next` is null |
| `index_range` | `fromInput`, `toInput` (inclusive indexes) | `stopWhen` |

`stopWhen` is `short_page` (fewer native items than asked for), `empty_page` or `next_null`. `maxLimit` caps the
page size. The client turns its own position into an opaque LXCP cursor; LXCP clients above it never see native
paging.

### 14.10 File round trip

For tools that take work back only as a bilingual file, `deliverFile.fileRoundTrip` gives the recipe:

- `format`: `mediaType`, `dialect` (a prefixed name such as `example:xliff`), `base` (`xliff-1.2`, `xliff-2.0`,
  `xliff-2.1`, `xliff-2.2`, `other`).
- `download`: steps that fetch the file. The client runs them **at delivery time, not at pull time**, so that
  segments it does not deliver go back with their current values.
- `edit`: how to change the file. `unit` (an XPath 1.0 selecting each translatable element, with `namespaces`),
  `segmentId` (XPath relative to the unit) and `matchOn` (the LXCP segment member it equals), `target` (the
  element whose content is replaced), `writes` (attribute values to set per delivered segment, first matching row
  wins, for example a confirmation level on commit), and `provenance` (`none`, `xliff_note`, `its_provenance`:
  where the client MAY record the receipt inside the file).
- `upload`: steps that send the edited file back, with the bytes in `$.input.file`.

The client changes only the target and the listed attributes of delivered segments and keeps every other byte. It
MUST NOT edit a segment that is locked in the file or in its last read. Rules for staleness are in section 15.2.

### 14.11 Unsupported operations

An operation the tool cannot do is written `{"unsupported": true, "reason": "...", "clientAction": "..."}`:

- `skip`: the client treats the operation as done with no call (for example accept on a tool where work starts on
  first write, or renewLease where there are no leases).
- `refuse`: the client reports `unsupported` to its caller.
- `ask_person`: the client tells the person what to do in the tool's own interface (for example ask the project
  manager to reassign).

`listWork` and `getPackage` MUST NOT be unsupported, and at least one of `deliverSegments` and `deliverFile` MUST be
mapped. `capabilities` MUST agree with the operations (for example `claiming.decline` is false when decline is
unsupported).

### 14.12 Notes and verification

Every member that can hold `notes` takes a list of plain sentences. A publisher MUST start a note with
`UNCONFIRMED:` for every route, member or value it took from secondary sources or could not confirm, so that a
reader can tell a documented fact from a guess.

`verification.status` is `docs_only` (written from public documentation, never run) or `tested` (a reference
client completed the workflow against a live install of the tool, recorded in `report`, section 19). A `tested`
manual SHOULD have no `UNCONFIRMED:` notes left.

`verification.proven` lists the `enforcement` duties set to `tool` that the live run showed the tool keeping on
its own: the run made the client skip its own check for that duty and the tool still refused (conformance
MR-12). Only a `tested` manual with a `report` may list them, and only duties whose `enforcement` is `tool`. A
duty set to `tool` but not proven is a claim of the publisher, and a client treats it like `client`: it keeps the
duty itself.

### 14.13 How a client runs an operation

1. Check that the operation is mapped; if not, act on `clientAction`.
2. Make sure the session block has run for this credential (section 14.15).
3. Build `$.input` (section 14.6). For `getPackage` with `perSelector`, once per scope selector. For a delivery,
   make each entry's receipt id first (section 15.5).
4. For each `forEach` match of the operation (or once), run the steps in order: skip a step whose `if` fails;
   evaluate its `inputs`; fill the call template; check the scheme and the host against `hosts`; send it with the
   chosen auth; record `{status, headers, body}` in `$.steps.<id>`; check `expect`.
5. Evaluate the outputs in step order and assemble the LXCP result and, for `getPackage`, the context. Set
   `customer` from the binding and drop work items whose customer key is not bound to the credential (section
   15.3).
6. Validate the result against the LXCP schema. A result that does not validate is an error, not a partial
   success.
7. For writes, re-read the written units and build the delivery answer (section 15.2), and write receipts (15.5).

A failed step (an unexpected status or a network error) ends the operation. Before retrying a write after a
timeout, the client re-reads the units, because the write may have happened (section 15.7). A native status that is
not in `expect.status` is mapped to an LXCP error code (section 16.3) by the step's `expect.errors` rows (section
14.16); a status no row matches gets the default mapping: 400 and 422 to `invalid`, 401 to `unauthenticated`, 403
to `forbidden`, 404 to `not_found`, 409 to `wrong_status`, 413 to `too_large`, 429 to `rate_limited`, any other
4xx to `invalid`, 5xx to `unavailable`. A 401 also makes the client run the session block again after a new
sign-in.

### 14.14 Native servers: the identity manual

A native server's manual has `binding: "native"`, its `api` base URL, its `card` URL and optionally `openapi`. It
lists no operations and no status tables: every operation is the native route of section 14.4 under `api`, and
sign-in methods and capabilities are read from the card. Its `enforcement` members are all `server`. Example:
`examples/manuals/native.lxcp-manual.json`.

### 14.15 The session block

Some values every operation needs come from a call that is not part of any operation: the caller's user id, the
customer a credential is pinned to, an account region. A manual reads them once in `session`:

```json
"session": {
  "steps": [
    { "id": "me", "call": { "call_template_type": "http", "http_method": "GET", "url": "https://api.example.com/v1/me" },
      "expect": { "status": [200] } }
  ]
}
```

- The client runs the session steps, in order, after sign-in (after any token exchange) and before the first
  operation with that credential. It runs them again after a new sign-in or token exchange, and after any
  operation answers `unauthenticated`.
- Each answer is visible to every operation, and to `customer.key`, as `$.session.<id>` (`{status, headers,
  body}`). A session step may read `$.vars`, `$.client` and earlier session steps; it has no `$.input` and no
  `output`.
- A failed session step fails sign-in: the client reports the mapped error (normally `unauthenticated` or
  `forbidden`) and runs no operation.
- The answers are kept only for the life of the credential, in the same place as other per-customer data (section
  15.3), and are never written to a manual, a log of calls, or a package folder.

### 14.16 Native errors

A native API's error statuses rarely match LXCP's codes one to one: one tool's 409 means "stale", another's means
"wrong status", a third's 400 means "locked". A step says what its native errors mean in `expect.errors`, a list of
rows tried in order:

```json
"expect": {
  "status": [200],
  "errors": [
    { "status": 409, "when": { "$.response.body.error": "outdated" }, "code": "stale",
      "stale": { "items": "$.response.body.outdated[*]", "unit": { "template": "{$.item.row}" } } },
    { "status": 409, "code": "wrong_status" },
    { "status": [400, 423], "when": { "$.response.body.reason": "locked" }, "code": "invalid" }
  ]
}
```

| Member | Rule |
|---|---|
| `status` | REQUIRED. A native HTTP status, or a list. MUST NOT be a status `expect.status` calls success. |
| `when` | OPTIONAL condition on the answer (`$.response`), for example a native error code in the body, or, when the tool has no code, `{"contains": "..."}` on its message (section 14.6). |
| `code` | REQUIRED. An LXCP error code (section 16.3) or a prefixed extension code. `stale` only on a step of a delivery operation. |
| `retryable` | OPTIONAL. Overrides the code's usual value. |
| `stale` | OPTIONAL, with `code: stale` only. Where the answer lists the stale entries: `items` (a query; each match is bound to `$.item`), `unit`, and optionally `segment` (absent: every segment of that unit). |

The first row whose `status` matches and whose `when` holds gives the error; when none matches, the default
mapping of section 14.13 applies. On `stale`, the client treats the write as not applied (unless
`enforcement.allOrNothing` is `client` or `none`, in which case it re-reads every delivered unit to learn what
landed), re-reads the listed units (or, without `stale`, every delivered unit), and reports `stale` to its caller
with the current revisions it computed, as a native server would (section 10.1 rule 5). A manual MUST NOT leave the
meaning of a status to its notes: a client does not read notes.

### 14.17 Compact form

A manual repeats itself: the same base URL in every call, the same expression in every step, a `const` or
`object` wrapper around every literal. The compact form removes that repetition. It is a writing convenience only:
a client **expands** a compact manual into the long form described in sections 14.3 to 14.16 before it validates
or runs it, and the expansion is deterministic, so two clients always run the same calls. A long-form manual is
also a valid compact manual and expands to itself. `tools/expand.py` is the reference expander; after expansion a
manual validates against `schema/manual.json` and every call is a UTCP HTTP call template.

Expansion applies these rules, in this order:

1. **`let`.** A top-level object of named values (names match `^[A-Za-z][A-Za-z0-9_]*$`). Anywhere in the manual
   except inside `const` and `notes`, a string that is exactly `$name` is replaced by the value (a list value
   referenced as a list element is spliced into the list); `$name` followed by `.` or `[` inside a string or a
   member name is replaced by the value's text (the value MUST then be a string). A `let` value may use other
   names; a cycle or an unknown name is an error. `$` followed by `.` stays a query, so `let` names never clash
   with `$.item` or `$.input`. `let` is removed after expansion.
2. **`defaults`.** `base`: a call URL that starts with `/` gets this prefix. `status`: a step with no
   `expect.status` gets it. `inputs`: for each `{name}` placeholder in a call URL that the step does not define as
   an input, the input of that name is taken from here. `defaults` is removed after expansion.
3. **Call strings.** A step's `call` may be the string `"METHOD url"`, for example `"GET /projects/{projectId}"`,
   and a call object may leave out `call_template_type` (always `http`).
4. **`body`.** A step member `body` holds the request body expression: it becomes the input `body`, with
   `body_field: "body"` and `content_type: "application/json"` unless the call says otherwise.
5. **Expect shorthands.** `expect.status` may be a single status; an `expect.errors` row may be the string
   `"NNN code"`, for example `"423 invalid"`.
6. **Expression shorthands**, wherever an expression is expected (inputs, maps, output maps, `next`, `context`,
   join keys, stale listings, `customer.key`, token exchange results, file round trip writes): a string that starts
   with `$` is a query; a string that contains `{$` or `${` is a `template`; any other string, number, boolean,
   null or list is a `const`; an object without an operator member is an `object` whose members are expressions;
   a `lookup` without `from` reads `$.item`, and without `field` reads the member of the same name (in a field map,
   the last dotted part of the path).
7. **Status tables.** A table may name the query its rows test in `on`; a row whose `when` is then a plain value
   or matcher (not an object of queries) becomes `{ on: when }`.
8. **Unsupported operations.** An operation may be the string `"skip: reason"`, `"refuse: reason"` or
   `"ask_person: reason"`.

Defaults that a client would apply anyway (section 14.13) need no `expect.errors` row: a row that only repeats the
default mapping for one status, with no `when`, `stale` or `retryable`, has the same meaning as no row. Prose
members (`notes`, `summary`, `description`, `howToObtain`) do not change what a client does; a compact manual
keeps only the ones a person needs, and every `UNCONFIRMED:` fact.

## 15. Client-side rules: trusted, not enforced

### 15.1 Principle

Through a manual, the tool does not know LXCP. It will not refuse a stale write, an agent approving its own text,
or a credential that reaches the wrong customer. The client MUST keep the safety rules of section 13 itself, as
described below. These rules are **trusted, not enforced**: they hold only as long as the client is correct and
honest, and only for writes made through that client. Another client, the tool's own interface, or a person
working in parallel is not bound by them.

A manual says in `enforcement` which duties fall to the client, which the tool keeps on its own, and which nobody
can keep. A duty the tool keeps on its own (`tool`) binds every client and the tool's own interface, not only this
client; when a live run proved it (`verification.proven`, section 14.12) it is as strong for that duty as a
native server. The client still keeps every duty marked `tool` that is not proven.

### 15.2 Stale writes: re-read before writing

Before any write, the client MUST re-read the segments it is about to write (with `getPackage` and `units` when
`unitFilter` is true, else the smallest read the manual offers), recompute their revisions, and compare them with
each entry's `expectedRevision`. If any differs, it MUST write nothing and report `stale` with the current
revisions, exactly as a native server would (section 10.1 rule 5).

For a file round trip, the client downloads the file right before editing, compares the delivered segments' current
values with their `expectedRevision`, and uploads right after editing.

What is weaker: there is a window between the re-read and the write in which another change can land and be
overwritten. Writes through most native APIs apply one segment at a time, so all or nothing is not guaranteed:
when a write fails part way, the client MUST stop, MUST NOT retry the remaining entries blindly, and MUST report
which entries were written (with receipts) and which were not.

**Native preconditions.** When the tool offers a precondition (an expected value, a version or an ETag), the
manual uses it and sets `staleCheck` to `{"method": "native_precondition", "covers": [...]}`, naming the segment
members the tool compares. The tool then closes the window for those members. For the members it does not cover:

- the client MUST still re-read right before the write and compare revisions, as above, unless `covers` lists
  all six members;
- a change to an uncovered member that lands between the re-read and the write (for example a lock, or a status
  change with the same target) is not caught by anyone. The client MUST tell the person which members are not
  covered, once per credential before its first write through the manual, and SHOULD say so in the summary of
  every delivery it reports.

The tool's refusal reaches the client through `expect.errors` with code `stale` (section 14.16).

### 15.3 One credential never mixes customers

A tool's credential often reaches the work of several customers (a freelancer's account, an agency's token). The
client MUST:

1. Bind every credential it holds to exactly one customer when the person adds it, and keep the binding with the
   credential. When `customer.credentialSpansCustomers` is true, the person also says which values of the
   manual's `customer.key` belong to that customer (for example which projects).
2. Evaluate `customer.key` on every work item it reads, in the context of the output that produced it (section
   14.7), and drop every item whose key is not bound to the credential's customer. A dropped item is treated as
   not found. A key read from `$.session` checks the credential, not each work item; it is acceptable only when
   the tool pins the credential to one customer (`credentialSpansCustomers` false).
3. Keep each customer's content in a separate context (section 13.3), including separate model conversations,
   caches, receipt logs and package folders.

What is weaker: the tool still lets the credential read other customers' data; only the client's filter stands in
the way, and a wrong binding or a wrong `customer.key` leaks. Clients SHOULD tell the person to narrow the native
credential itself (to projects, clients or resources) wherever the tool allows it.

### 15.4 An agent never accepts its own proposal

The client MUST refuse, before any call, a commit that accepts or approves a proposal that the same actor, the same
credential, or another agent acting for the same person in the same session proposed. To know who proposed what,
it reads its own receipt log (section 15.5) and any author fields the tool reports.

When the tool gives no `actor` for a proposal (section 10.2), only the receipt log can show that the client made
it. A client acting as an agent MUST refuse such a proposal when its receipt log shows the client made it, and
otherwise MUST ask the person before accepting it, since another agent of the same person, or this client before
its log was lost, may have made it. `label` and other text the tool shows about the proposer do not count.

When a manual maps a proposal's `actor` (with an `actorKind` table, section 14.8), a client acting as an agent
MUST refuse a proposal whose `actor.id` equals its own actor id (from whoami) or whose receipt log shows it as its
own. For a proposal by another `agent` it MUST ask the person unless the mapped actor names, in `onBehalfOf`, a
person other than the one this client acts for. A proposal mapped as by a `person` follows rule 13.2 as on a
native server; this is why section 14.8 allows `person` only for values that cannot stand for a key or an agent.

What is weaker: the tool will accept such an approval from any other client, and from the same client if its
receipt log was lost. A tool that records no author on proposals cannot help the client tell them apart.

### 15.5 Provenance recorded client-side

For every proposed or committed change, the client MUST write a receipt (schema `schema/receipt.json`) to a local
**receipt log**: one JSON Lines file per customer and work item, kept outside the working folder of any other
customer. Every receipt carries `declaredBy: "client"`; `actor` and `credential` are what the client was
configured with. The client SHOULD also put the receipt where it travels with the content when the tool allows
it: in a returned bilingual file (`fileRoundTrip.edit.provenance`), or in a field the tool keeps (for example a
provider or origin field on a translation, or a comment or rationale on a suggestion).

To make that possible, the client makes each entry's receipt id before the write, as `$.input.segments[*].receipt`
(section 14.6), and a manual MAY send it, with `$.client.session` and `$.client.name`, in such a field. The client
MUST write its receipt under the same id. After a lost answer it re-sends the same receipt id for the same entry,
so a re-read that shows the id tells the client the write landed. A receipt id is opaque and unguessable (for
example a random UUID) and carries no personal data.

What is weaker: nothing in a client receipt is verified, the tool may store none of it, and a reviewer working in
the tool does not see it unless it travelled inside the content.

### 15.6 Events by polling

When `events.via` is `poll`, the client synthesizes events by reading `pollOperation` no more often than
`minIntervalSeconds` (and never faster than the tool's rate limits) and comparing with its previous read:

- a work item seen for the first time, or newly `offered` or `assigned`: `work.offered`;
- a status that changed: `work.status_changed` with `from`, `to`, and `action` from the table's `event` when set;
- a source that changed on a later package read: `source.changed`.

Synthesized events carry a client-made `id` (a hash of the work item, the type and the new status) so that two
polls never yield two events for one change, and `source` is the manual's URL. What is weaker: changes between two
polls collapse into one, events arrive only as fast as the polls, and nothing is kept for a client that was not
running.

`events` can only poll an LXCP operation of the same manual. A tool's own change feed (for example a feed of
proposal decisions) cannot be named yet; a client learns such changes on its next read (`OPEN-QUESTIONS.md`).

### 15.7 Other client duties

- **Hosts.** The client MUST NOT send a credential to a host the manual does not list in `hosts`, and MUST check
  every URL after filling its template. Before first use it shows the person the publisher and the hosts
  (section 3.2). Plain `http://` is allowed only to a loopback host (section 14.5).
- **Client facts.** `$.client` holds only the client's name, version and working-session id. A client MUST NOT put
  a credential, a person's name or any other customer's data there.
- **Pinning.** The client SHOULD keep the hash of the manual the person confirmed and ask again when a new version
  adds a host or a sign-in method.
- **Idempotency.** Native APIs rarely support idempotency keys. After a timeout or a network error during a write,
  the client MUST re-read before retrying, and MUST NOT write again if the re-read shows the write landed.
- **Locked and excluded segments.** The client MUST NOT write to a segment that its last read showed as locked or
  excluded, even when the tool would accept it.
- **Permissions.** The client MUST stay within the role and permissions the person gave it (section 4.6). An agent
  configured as propose-only never commits, accepts, declines or submits, even when the tool's credential could.
- **Unmapped status values.** A native value no table row matches, with no `default`, is an error to report, never
  a value to guess.
- **External content.** Every free-text field read through a manual is external content (section 13.1).
- **No empty changes.** A client SHOULD NOT deliver a target equal to the segment's current target; tools often
  refuse such a write, and in a batch the refusal can stop the whole delivery.

### 15.8 What is weaker in manual mode

| Guarantee | Native server (enforced) | Manual client (trusted) |
|---|---|---|
| Stale writes refused | Compare-and-set by the server; nothing is overwritten. | Re-read then write; a change in between can be overwritten unless the tool offers a precondition. |
| All or nothing | The whole delivery applies or none of it. | Usually one write per segment; a failure leaves earlier writes in place, reported by the client. |
| Safe retries | `Idempotency-Key`, kept 24 hours. | Re-read before retry; a lost answer can still double-apply on tools that append (for example add a second suggestion). |
| One customer per credential | The server never returns another customer's data. | The tool returns it; the client filters it out. |
| No self review | The server refuses with `self_review`. | The client refuses for its own writes only; other clients and the tool's interface are not bound. |
| Provenance | The server records receipts with actor and credential it verified. | The client records receipts it declares; the tool may keep none. |
| Locked and excluded | The server refuses. | The client refrains; the tool may accept the write. |
| Narrow credentials | The server issues propose-only or one-work-item credentials. | The tool's credential has the account's rights; the client limits itself. |
| Events | A feed with cursors and retention, optional signed webhooks. | Polling and comparing; intermediate changes and offline periods are lost. |
| External-content marking | The server lists `externalContent`. | All free text is treated as external (no loss of safety, less precision). |

The right column is the default. Where the manual sets a duty to `tool` and the live run proved it
(`verification.proven`), that row is enforced by the tool for every client, and the M level result says so
(section 19). A precondition proves only the members in its `covers`. The other rows stay trusted, which is why
the "LXCP compatible" mark is reserved for native level 3 (section 19).

### 15.9 Several tools or installs at once

A translator often works for several tools, or for several installs of the same tool (two agencies that both run
one product), at the same time and from one client. Ids are unique only within one tool: two installs of one
product commonly hand out the same work item, unit and proposal ids. A client that holds more than one manual MUST
keep them apart as **connections**:

1. **A connection is one manual for one set of hosts**, added and confirmed by the person (section 3.2), with an
   id the client chooses. The client pins the manual's hash for the connection (section 15.7); a different manual
   for the same connection is a new confirmation, not a silent replacement.
2. **Every credential belongs to exactly one connection.** The client stores it under the connection it was added
   for, MUST refuse to add the same credential value to a second connection, and MUST NOT send it with any other
   connection's calls, even when the person names the wrong connection or two manuals list overlapping hosts. A
   client compares stored credentials by a fingerprint (for example SHA-256 of the value), never by a name.
3. **Ids are scoped by connection.** The client keys every object it read (work items, units, segments, proposals,
   receipts) by connection and id, and treats an object that another connection produced as not found on this
   one, before any call. Customer names and ids the person gives when binding a credential (section 15.3) are
   scoped by connection as well.
4. **Separate stores.** Receipt logs, caches, package folders and model conversations are kept per connection, then
   per customer (section 15.3 rule 3), so that two connections' customers that the person happened to name alike
   never share a file. A receipt SHOULD name its connection (for example in `ext`).
5. **One working session per connection.** `$.client.session` (section 14.6) is a different value on each
   connection, so the operators of two tools cannot join a translator's work through a shared session id.

What is weaker: a connection is the client's own bookkeeping; the tools do not know about each other. A tool
still refuses another install's credential on its own (it does not know it), but nothing on the tool side stops a
client without connections from sending one install's credential to another.

---

# Part IV. LXCP native

## 16. The native HTTP binding

A tool MAY implement the LXCP HTTP binding itself to get server-enforced rules (section 13), the event feed and
webhooks, receipts it records, open links, and the "LXCP compatible" level. It is the 0.1 binding, with the
data model additions of 0.2 and 0.3 (section 23). The
OpenAPI description is `openapi/lxcp-0.4.openapi.yaml` and the core workflow is `openapi/lxcp-0.4.arazzo.yaml`.

### 16.1 Discovery card

**Location.** A native server MUST serve its discovery card at `https://<host>/.well-known/lxcp`, without sign-in,
with media type `application/lxcp+json`, and MUST also answer `Accept: application/json` with the same document. A
server whose HTTP binding lives under a path or on another host still serves the card at the origin of the host
the user knows, and names the binding's base URL in `api`. When the request's `Accept` header prefers
`text/html` (a browser), the server MAY answer with a human page instead (see 16.4).

**Fields.** Schema: `schema/card.json`. The REQUIRED members are:

| Member | Meaning |
|---|---|
| `versions` | Protocol versions the server speaks, newest first, for example `["0.3"]`. |
| `level` | The highest native conformance level (1 to 3) the server claims; 0 for a package-folder-only server. |
| `server` | `name`, optional `software` {`name`, `version`} and `contact`. |
| `api` | Base URL of the HTTP binding. All HTTP paths in this spec are relative to it. |
| `signIn` | The sign-in menu (section 4). At least one entry. |
| `capabilities` | Which optional parts are supported, and which neutral values the server can store faithfully. |

OPTIONAL members: `bindings` (manual, MCP, UTCP, OpenAPI URLs, package folder import and export), `extensions`
(section 17), `links` (docs, terms, privacy), `ext`.

`capabilities` tells a client what will work before it tries:

- `claiming`: `accept`, `decline`, `lease`.
- `delivery`: `segments` (per-segment delivery), `fileFormats` (media types accepted for file delivery),
  `modes` (`propose`, `commit`), `maxSegments` per delivery, `submit`.
- `segmentStatus`: the `states` and `attention` values the server can store, and whether it stores `locked` and
  `excluded`. A server MUST NOT list a value it cannot store faithfully (for example a server with one approval
  level lists `reviewed` but not `final`).
- `events`: `types` emitted, `maxWaitSeconds` for the long-poll feed, `retentionDays`, `webhooks`.
- `receipts`: whether receipts can be read.
- `stepKinds`: step kinds that occur on this server.
- `maxPageUnits`: the largest page of units the server returns.

**Bounds.** The card as served MUST NOT exceed 8192 bytes and SHOULD stay under 5000 bytes. It MUST NOT name any
customer, person, work item or credential, and MUST be the same for every caller. It SHOULD be cacheable
(`Cache-Control: max-age` of at least 300 seconds).

**Use.** A client SHOULD read the card before its first call and whenever it receives `401`. A server answering
`401` MUST include `WWW-Authenticate: Bearer` and SHOULD include
`Link: <https://<host>/.well-known/lxcp>; rel="describedby"`. If it offers OAuth, the `WWW-Authenticate` header
SHOULD also carry `resource_metadata` as in RFC 9728.

### 16.2 Operations

The routes are listed in Appendix A and described in OpenAPI. Every request carries `Authorization: Bearer`.
Deliveries carry `Idempotency-Key`. Sections 4 to 13 give the rules, which a native server enforces.

### 16.3 Errors

Every error answer uses `application/problem+json` (RFC 9457) with three protocol members (schema
`schema/error.json`): `code`, `retryable`, and, for `forbidden`, `requiredScope`. Clients MUST branch on `code`,
never on `title` or `detail`. A manual client reports the same codes to its own callers (section 14.13).

| `code` | HTTP | Retryable | Meaning |
|---|---|---|---|
| `unauthenticated` | 401 | no | No credential, or an expired or revoked one. Read the card and sign in. |
| `forbidden` | 403 | no | The credential lacks a permission or role; `requiredScope` says which. |
| `self_review` | 403 | no | Rule 13.2. |
| `not_found` | 404 | no | No such object, or an object of another customer (indistinguishable on purpose). |
| `invalid` | 400 or 422 | no | The request breaks the schema or a rule; `invalid[]` points at the entries. |
| `invalid_markup` | 422 | no | Inline codes in a target do not match the source. |
| `unsupported` | 400 | no | An optional part the server does not offer. |
| `unsupported_version` | 400 | no | The requested protocol version is not offered. |
| `wrong_status` | 409 | no | The work item's status does not allow this action. |
| `stale` | 409 | no | Section 10.1 rule 5; `stale[]` lists current revisions. Re-read, then send a new request. |
| `idempotency_conflict` | 409 | no | Same idempotency key, different body. |
| `lease_expired` | 409 | no | The caller's lease ended. |
| `incomplete` | 409 | no | Submit refused; segments below the required state. |
| `too_large` | 413 | no | Over a stated limit. |
| `cursor_expired` | 410 | no | The feed cursor is older than retention. |
| `rate_limited` | 429 | yes | Slow down; honour `Retry-After`. |
| `unavailable` | 503 | yes | Temporary; honour `Retry-After` if present. |
| `internal` | 500 | yes | Server fault. Retry writes only with the same idempotency key. |

Extension codes MUST be prefixed (`acme:quota_exceeded`). A client that does not know a code MUST act on
`retryable` and the HTTP status.

### 16.4 Open links

An open link hands one work item to a person's own tool, from an email, a chat message or a web page. Its only
form is:

```
https://<host>/.well-known/lxcp?workItem=<work item id>
```

- It names the server (the host) and the work item, and nothing else. It MUST NOT carry a credential, a customer
  name or any other parameter.
- Opened by a harness or CLI: the client fetches the card from the same URL without the query, signs in with any
  method it supports, then opens the work item.
- Opened in a browser: the server MAY show a page with the work item's title (after sign-in) and the command to open
  it in a client.
- A server SHOULD put the open link in `workItem.openLink` and in its notification emails.
- A client MUST check that the host is one the person expects before signing in, and MUST NOT send an existing
  credential for another host.

Open links are native only: a tool that does not implement the binding has no LXCP link to open.

### 16.5 Other bindings of a native server

`bindings/mcp.md` maps the native operations to MCP tools, `bindings/cli.md` gives a command-line shape, and
`bindings/utcp.md` explains how a UTCP manual relates to an LXCP manual. All carry the same objects.

---

# Part V. Common matters

## 17. Extensions

- **Prefixes.** Vendor- or implementation-specific values use a prefix: in `subState` (`trados:RejectedSignOff`),
  `outcome`, error codes, event types, file dialects and the `ext` block. Prefixes are lowercase, 2 to 63
  characters, letters, digits, dots and hyphens. A public registry file in the spec repository assigns short
  prefixes first come, first served; reverse-DNS names (`com.example.tool`) need no registration. Prefixes starting
  with `lxcp` are reserved for official extensions.
- **One block per object.** Any object MAY carry `ext: { "<prefix>": { ... } }`. A manual keeps the native keys it
  needs for later calls there.
- **Must ignore, must preserve.** A receiver MUST ignore extension members and unknown core members it does not
  understand. A client that writes an object back MUST send extension members it received unchanged.
- **No core change.** An extension MUST NOT change the meaning of a core member. If `state` is `final`, no
  extension can make it mean something else.
- **Never required.** A native server MUST NOT require an extension for any core operation.
- **Declared.** A native server lists the prefixes it emits or understands in the card's `extensions`.
- **Promotion.** An extension used the same way by two independent implementations may be proposed for core.

Reserved extension name: `lxcp-memory`, for a future optional extension carrying session summaries and learned
patterns. It is not defined yet and MUST NOT be used until it is.

## 18. Versioning

- The protocol version is `major.minor`. 0.x versions may change anything between minors. From 1.0, minor
  versions only add optional members, optional operations, new error codes and new event types; anything else
  is a new major version.
- A client MAY send `lxcp-version: 0.4` on any request to a native server. A server MUST answer in that version or
  with `400 unsupported_version`. Without the header the server answers in the newest version it lists. Every
  answer carries `lxcp-version`.
- A native server that drops a version SHOULD keep serving it for at least six months after adding its successor,
  and SHOULD send a `Deprecation` header (RFC 9745) on answers in a deprecated version.
- A manual names the LXCP version it is written for in `lxcpManual`, and its own version in `manualVersion`. A
  client that does not support the manual's LXCP version MUST NOT use it.
- The version is also in the schema `$id` (`/schema/0.4/`).

## 19. Conformance levels

| Level | Name | What is checked | Mark |
|---|---|---|---|
| 0 | Package folder | A producer, worker or importer handles the folder format of `bindings/package-folder.md` with valid manifests and hashes. | "implements LXCP 0.3 level 0" |
| M | Manual | The tool's manual validates against `schema/manual.json` and passes the consistency checks of `tools/check.py`, and a reference client completed the core workflow against a live install: sign in, list work, pull a package, deliver (per segment or by file) and, where mapped, accept and submit, with the run published as a report. A manual that validates but was never run is "M (docs only)". The result lists the duties the run proved the tool enforces on its own (`verification.proven`). | "works with LXCP 0.3 (manual)", with "tool-enforced: <duties>" when any are proven |
| N1 | Native read | The card (16.1), at least one sign-in method (4), whoami, the work list and work item (6.1), the package (7), errors (16.3), customer isolation (4.5), open links (16.4). | "implements LXCP 0.3 native level 1" |
| N2 | Native write | N1, plus accept and decline (6.2, 6.3), at least one delivery form (10.1 or 10.3) with stale refusal and idempotency, submit (9), the three required events and the polling feed (11). | "implements LXCP 0.3 native level 2" |
| N3 | Native verified | N2, plus receipts for every change (12) and all safety rules (13), shown by passing the public conformance suite. | **"LXCP compatible"** |

Clients have their own levels:

| Level | A client MUST |
|---|---|
| Worker 0 | Read the package folder, write a result folder with a valid result manifest, never edit the package files. |
| Manual client | Run manuals as in section 14.13 and keep every client-side rule of section 15, shown by passing the manual client tests against the mock tool and the example manuals. |
| Native client 1 to 3 | As in 0.1: read the card, sign in with at least `api_key`, call whoami first, page with cursors, branch on error codes, treat external content as data (1); send `expectedRevision`, `reason` and `Idempotency-Key`, handle `stale` by re-reading, dedupe events (2); declare `origin` truthfully, never accept its own proposal, never mix customers (3). |

The checklists in `conformance/README.md` are the normative test list for each level. "LXCP compatible" may be
claimed only for native level 3, and only after passing the public suite, because only a native server enforces
the rules; a manual-level tool may say it "works with LXCP". A manual-level tool whose run proved some duties
enforced by the tool (for example "works with LXCP 0.3 (manual; tool-enforced: staleWrites, customerIsolation)")
still does not earn "LXCP compatible": receipts, events and the other rules of section 13 stay with the client.

## 20. Security considerations

- **Transport.** All HTTP calls MUST use TLS 1.2 or newer. The card, manuals and open links are HTTPS only. The one
  exception is a manual's calls to a tool on the person's own machine, which MAY use plain HTTP to a loopback host
  (`127.0.0.1`, `[::1]`, or `localhost` resolving to a loopback address, section 14.5); traffic that never leaves
  the machine gains little from TLS, and requiring it pushed local installs to self-signed certificates that
  clients then had to be told to trust. A credential is never sent over plain HTTP to any other host.
- **Bearer credentials.** Anyone holding a credential can use it. Native servers SHOULD offer expiry and revocation
  for every method, SHOULD show credentials once at creation, SHOULD store only hashes, and MUST NOT log them.
  Clients MUST store credentials in the operating system's credential store or an equivalent, never in project
  folders, package folders, receipt logs or manuals.
- **Manuals direct credentials.** A manual decides which host receives the credential. A malicious or mistaken
  manual (for example one from a registry) could send a tool's credential to another host. Defences: the `hosts`
  list checked on every call (section 15.7), the person's confirmation of publisher and hosts before first use
  (section 3.2), pinning by hash, and preferring manuals served from the tool's own well-known location.
- **Manuals are data.** A client MUST NOT execute anything a manual contains other than the HTTP calls it
  describes, MUST NOT follow redirects to hosts the manual does not list, and MUST treat descriptions and notes as
  text (section 13.1).
- **Narrow credentials.** Native servers SHOULD let issuers create credentials limited to one work item and to
  `propose`, and SHOULD default agent credentials to `read` and `propose`. Manual clients SHOULD ask the person to
  create the narrowest native credential the tool allows.
- **Device code phishing.** An attacker can start a device flow and persuade a person to approve it. The approval
  page MUST show the client's declared name, the customer, the role, the permissions and the actor kind, and
  SHOULD warn when the person did not start a sign-in themselves.
- **Prompt injection.** Package text, comments, file names, error details and manual notes can contain text written
  to steer an agent. Rule 13.1 is the defence. Native servers SHOULD keep instructions (`context.style`) separate
  from client comments so that clients can weigh them differently. The output checks of rule 13.1 (no target
  identical to its source, no untranslated instruction) catch one visible symptom of a steered model.
- **Self review.** Rule 13.2 prevents an agent from laundering its own text into approved text. Native servers
  SHOULD also show reviewers the receipt (origin and actor) of each proposal. In manual mode the rule is trusted
  (section 15.4).
- **Declared origin.** `origin` in a delivery is the client's claim. Receipts mark it `declaredBy: "client"`;
  consumers MUST NOT treat it as verified. Every receipt in manual mode is a client claim.
- **Stale writes.** The revision check prevents lost updates. Clients MUST NOT copy `currentRevision` from a stale
  answer into a new delivery without re-reading the segment. In manual mode the check has a race window (15.2).
- **Webhooks.** Signatures with timestamps prevent forgery and replay; servers MUST refuse webhook URLs that
  resolve to private, loopback or link-local addresses unless the operator allows them, and MUST NOT follow
  redirects.
- **Cross-customer probing.** Identical `404` answers (4.5) keep a credential from learning that an id exists for
  another customer. In manual mode the tool may reveal it; the client does not pass it on.
- **Denial of service.** Native servers SHOULD rate limit per credential and state their limits in the card. Manual
  clients MUST honour the tool's limits and `minIntervalSeconds`.
- **Package folders.** Readers MUST refuse paths with `..`, absolute paths, and links that point outside the folder,
  and MUST check every hash in the manifest before use.

## 21. Privacy considerations

- Translation content often holds personal data. The protocol moves only what a work item needs; packages and
  events SHOULD NOT include content outside the work item's scope.
- Events and receipts carry ids, statuses and hashes, not content, so that logs of them hold less personal data.
  A manual client's receipt log follows the same rule.
- Actor ids identify people. Native servers SHOULD let operators show workers by role rather than name to
  customers, and MAY use pseudonymous ids in receipts.
- The card and manuals never list customers or people.
- Clients SHOULD tell the person which model provider receives package text when an agent processes it, and
  SHOULD respect a customer's "no AI" instruction when the tool states one (an instruction in `context.style`,
  or an extension until a core flag exists; see `OPEN-QUESTIONS.md`).
- Personal data in comments and author names is external content and subject to the same handling.
- What a manual sends into a tool's own fields (a receipt id, the client's name, a working-session id, section
  15.5) is visible to that tool's users. Receipt ids are random; a working-session id SHOULD be random too and never
  derived from a person's name or account.
- Retention: native servers SHOULD state how long events, receipts and idempotency records are kept; manual
  clients SHOULD state how long they keep receipt logs and cached packages.

## 22. References

Normative: RFC 2119, RFC 8174 (keywords); RFC 3339 (time); BCP 47 (language tags); RFC 6901 (JSON Pointer);
RFC 9535 (JSONPath); RFC 8785 (JSON canonicalization); RFC 8615 (well-known URIs); RFC 6749, RFC 8628 (device
authorization grant), OAuth 2.1 (draft), RFC 7636 (PKCE), RFC 9728 (protected resource metadata), RFC 8707
(resource indicators); RFC 9457 (problem details); RFC 9745 (Deprecation header); JSON Schema 2020-12;
CloudEvents 1.0; XLIFF 2.2 Part 1 Core and Part 2 Extended (OASIS, Committee Specification, 13 March 2025);
ISO 30042 TBX; TMX 1.4b; XPath 1.0.

Informative: UTCP (Universal Tool Calling Protocol) 1.0; OpenAPI 3.1; Arazzo 1.0; Model Context Protocol;
Standard Webhooks; ITS 2.0; IETF draft "The Idempotency-Key HTTP Header Field".

## 23. Changelog

0.4 revision (2026-12-21), still 0.4 draft: from a full round of the reference client against two tools and a
test of two installs of one tool worked by one client at once.

- Client rules: section 15.9, several tools or installs at once: connections (one manual for one set of hosts),
  every credential in exactly one connection (refused for a second one, compared by fingerprint), ids, customer
  names, receipts, caches, package folders and model conversations scoped by connection, one working session per
  connection. Without it, two installs that hand out the same ids mix receipt logs, and nothing keeps one
  install's credential from being sent to the other.
- Client rules: no empty changes (section 15.7).
- Conformance: CM-29 and CM-30. Open questions 65 and 66.
- Nothing in the schemas or the manual language changes.

0.4 (2026-12-20): the compact manual form, to make manuals shorter. Nothing a client does changes.

- Manual: the compact form (section 14.17): `let` for named values, `defaults` for the base URL, the success
  status and shared URL inputs, call strings such as `"GET /me"`, a `body` member, single statuses and `"NNN code"`
  error rows, expression shorthands (plain strings, templates and objects without `const`, `template` and `object`
  wrappers), `on` for status tables, and `"skip: reason"` style unsupported operations. A client expands a compact
  manual to the long form before validating and running it; a long-form manual expands to itself. The four example
  manuals are rewritten in the compact form and are 25 to 36 percent smaller (most of what remains in the two
  vendor examples is `UNCONFIRMED:` notes); the manuals of the two live runs are 42 to 45 percent smaller and make
  the same calls, in the same order, with the same results.
- Unused `let` values must still resolve: a cycle or an unknown name anywhere in `let` is an error.
- `tools/expand.py` (reference expander) and `tools/compact.py` (long to compact, refuses output that does not
  expand back to the same manual). `tools/check.py` expands every manual first, checks that the expansion is a
  fixed point, and validates the expansion.
- File names: `spec/lxcp-0.4.md`, `openapi/lxcp-0.4.*`, schema `$id` base `/schema/0.4/`.

0.3 revision (2026-12-20), still 0.3 draft: fixes from the second live run (the same harness against a second tool,
and the port of the first tool's manual to 0.3).

- Manual: input names may contain hyphens; a hyphenated name is a header input, listed in `header_fields` and
  sent as a header named exactly like it, as UTCP does. Manuals can now send `If-Match`, `Idempotency-Key` and a
  session header built from `$.client.session`. Header names must not repeat, clash with `headers`, the
  credential's header, or `Host`, `Content-Length`, `Content-Type`, `Transfer-Encoding`, `Connection`; a null
  header value is not sent; a value with CR, LF or NUL is refused before sending (section 14.5).
- Manual: a `contains` matcher (exact, case-sensitive substring of a string value), so an `expect.errors` row can
  match a tool that says "stale" only in message text (sections 14.6, 14.16).
- Manual: two status table kinds, `proposalStatus` and `actorKind`, so a proposal's `status` and `actor.kind` can
  be mapped from native values. `actorKind` maps to `person` only for values that cannot stand for a key or an
  agent, and its default is `agent`; section 15.4 says how a client uses a mapped proposal actor. No general value
  table (section 14.8).
- Not changed, recorded in `OPEN-QUESTIONS.md`: naming a tool's own event feed for `events` (section 15.6).
- `examples/manuals/review-desk.lxcp-manual.json` shows each new construct; `tools/check.py` checks them;
  conformance gains MV-23 to MV-25 and CM-26 to CM-28.

0.3 (2026-12-20), "manual tested": fixes from the first live run of a reference client against a tool through a
`tested` manual.

- Manual: a `session` block of steps run once after sign-in, read by every operation and by `customer.key` as
  `$.session.<id>` (section 14.15). `setVars` is removed; it made one operation depend on another having run.
- Manual: `customer.key` is evaluated in the context of the output that produced each work item, with `$.item`,
  `$.expand`, `$.session` and `$.vars` (sections 14.7, 15.3).
- Manual: per-step `expect.errors` maps native statuses (optionally narrowed by a condition on the answer) to LXCP
  error codes, with an optional list of stale entries (section 14.16). A status's meaning no longer lives in notes;
  the default mapping gained 400, 413 and 422.
- Manual: `concat` (one list from several) and an output `context` member, so that a `getPackage` output can build
  `context.terms` and other context lists, deduplicated by id (sections 14.6, 14.7). Context MAY now arrive on
  later pages with only new entries (section 7.1); this also applies to native servers.
- Manual: `staleCheck` is an object; `native_precondition` lists what the tool compares in `covers`, and the client
  keeps its own re-read for the rest and tells the person what is not covered (sections 14.4, 15.2).
- Manual: a `$.client` root (`name`, `version`, `session`), and a receipt id per delivery entry made before the
  write (`$.input.segments[*].receipt`), so a manual can send provenance into a field the tool keeps (sections 14.6,
  15.5).
- Manual: a template with a null part is null (section 14.6). `expand` binds `$.expand`, not `$.each`; `$.each`
  is the innermost `forEach` match, and `$.loop.operation` and `$.loop.step` name the outer ones.
- Manual: variables are typed (`string`, `integer`, `list`); expressions read `$.vars.NAME`, call templates write
  `${NAME}`, and secrets are only `${NAME}` in headers, auth or a step input, never in a URL (section 14.6).
- Manual: plain `http://` is allowed for loopback hosts only (sections 14.5, 20); `hosts` may name `[::1]`.
- Manual: `verification.proven` records the `tool` duties a live run proved; the M level result shows them
  (sections 14.12, 15.8, 19).
- Data model: a proposal's `actor` and `at` are optional, with a new `label` for the name a tool shows (section
  10.2); an agent refuses a proposal with no actor that its receipt log shows as its own and asks the person about
  any other (section 15.4). Terms gain `doNotTranslate`; `tb` matches gain `doNotTranslate` and `forbidden` (section 7.4).
- Safety: rule 13.1 gains output checks: no target identical to its source unless the source does not change in
  translation, one retry, then a flag for a person; untranslated instructions are flagged.
- New example manual `examples/manuals/review-desk.lxcp-manual.json` shows every new construct; `tools/check.py`
  checks them; conformance gains MV-15 to MV-22, MR-12, MR-13 and CM-18 to CM-25.
- The 0.2 text is kept only in the repository's history.

0.2 (2026-12-20), "manual first":

- New core: the LXCP manual (section 14, `schema/manual.json`), a JSON document that maps each LXCP operation onto a
  tool's existing native API with UTCP HTTP call templates, value expressions, status tables, pagination and a
  file round trip recipe. No server is required to use LXCP.
- New: client-side rules (section 15), labelled trusted, not enforced, with a table of what is weaker than on a
  native server.
- The 0.1 HTTP binding, OpenAPI and Arazzo files are kept unchanged as LXCP native (section 16), an optional
  upgrade. A native server's manual is the identity manual.
- Discovery: `/.well-known/lxcp` may serve a manual or a card; a card may name its manual in `bindings.manual`;
  manuals may be hosted by third parties.
- Conformance levels reworked: 0 (package folder), M (manual), N1 to N3 (native, the former 1 to 3). "LXCP
  compatible" stays reserved for native level 3.
- The data model, the package folder and every 0.1 schema except `card.json` (new `bindings.manual`) are unchanged
  apart from the version in their `$id`.
- The 0.1 text is kept only in the repository's history.

0.1 (2026-12-20): first draft, API first: a tool implemented LXCP endpoints or was fronted by an adapter server.

---

## Appendix A: Native HTTP operations at a glance

Paths are relative to the card's `api`. All need a credential except the card. The last column names the manual
operation that maps to the same LXCP meaning.

| Operation | Method and path | Permission | Native level | Manual operation |
|---|---|---|---|---|
| Card | `GET https://<host>/.well-known/lxcp` | none | 1 | (discovery) |
| Who am I | `GET /whoami` | read | 1 | `whoami` |
| Work list | `GET /work-items` | read | 1 | `listWork` |
| Work item | `GET /work-items/{id}` | read | 1 | `getWorkItem` |
| Package | `GET /work-items/{id}/package` | read | 1 | `getPackage` |
| Bilingual file | `GET /work-items/{id}/file` | read | 1 (if file delivery offered) | `deliverFile` download |
| Accept | `POST /work-items/{id}/accept` | commit | 2 | `accept` |
| Decline | `POST /work-items/{id}/decline` | commit | 2 | `decline` |
| Renew lease | `POST /work-items/{id}/lease` | commit | 2 (if lease offered) | `renewLease` |
| Deliver segments | `POST /work-items/{id}/deliveries` | propose or commit | 2 | `deliverSegments` |
| Deliver a file | `POST /work-items/{id}/file` | propose or commit | 2 | `deliverFile` upload |
| Submit | `POST /work-items/{id}/submit` | commit | 2 | `submit` |
| Event feed | `GET /events` | read | 2 | `events` |
| Subscriptions | `POST`, `GET /subscriptions`; `DELETE /subscriptions/{id}` | read | 2 (optional) | none |
| Receipts | `GET /receipts`, `GET /receipts/{id}` | read | 3 | none (client receipt log) |

Device sign-in and OAuth endpoints are named in the card, not fixed paths.

Request headers: `Authorization: Bearer`, `Idempotency-Key` (deliveries), optional `lxcp-version`, optional
`lxcp-session`, `User-Agent` (`<client name>/<version>`, RECOMMENDED). Response headers: `lxcp-version`,
`Retry-After` (with 429 and 503).

## Appendix B: Status mappings

Per-vendor segment status, work-item status, object and origin mappings, taken from public documentation, are in
`mappings/vendors.md`. They are informative: a manual author's starting point, not a promise about any product.
