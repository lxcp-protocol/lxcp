# Localization Exchange and Context Protocol 0.1 (draft)

> **NAME note.** Name chosen 2026-12-20: LXCP, Localization Exchange and Context Protocol. Home: lxcp.org.
> Every occurrence is driven from four places: this note, the JSON Schema `$id` base
> `https://lxcp.org/schema/0.1/`, the media type `application/lxcp+json`, and the well-known path
> `/.well-known/lxcp`. A rename is a find-and-replace of the full name and of `lxcp` in any letter case
> (`lxcp`, `LXCP`), plus the `lxcp.org` domain.

Status: 0.1 draft, 2026-12-20. Not stable. Anything may change before 1.0.

Licence intent: specification text under CC BY 4.0; schemas, OpenAPI, Arazzo and code under Apache 2.0.

## Contents

1. Introduction
2. Conventions and terminology
3. Discovery card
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
14. Errors
15. Open links
16. Extensions
17. Versioning
18. Conformance levels
19. Security considerations
20. Privacy considerations
21. References

Appendix A: HTTP operations at a glance.
Appendix B: Status mappings (see `mappings/vendors.md`).

---

## 1. Introduction

File formats for translation (XLIFF, TMX, TBX) are standard. The live exchange around them is not: how a
translator's tool, a harness or an agent signs in to a translation management system (TMS) or CAT server, finds
its work, pulls the work with its context, delivers back, hears about changes, and records who or what produced
each text. This protocol covers exactly that layer and nothing else.

It is a data model and a workflow over plain HTTPS and JSON. It does not define a transport. The HTTP binding is
the base; bindings for MCP, UTCP, a command line and a package folder are defined in `bindings/` and carry the
same objects.

Design rules:

- Small required core. Implementers adopt at the level that suits them (section 18), down to a folder of files.
- Every vendor model can map onto it without changing. The vendor's exact value travels beside the neutral value
  (`subState`, `ext`), so nothing is lost.
- A client needs only an HTTP client and a JSON parser. A full round trip takes under ten calls and works from
  `curl`.
- Client text is data, never instructions.

Out of scope for 0.1: workflow definitions, assignment policies, QA taxonomies, TM write policy, plural and other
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
| Server | Software that holds translation work and speaks this protocol: a TMS, a CAT server, or an adapter in front of one. |
| Adapter | A server that translates this protocol to a vendor's own API or files. It is a server for conformance purposes. |
| Client | Software that does or watches work: a CAT tool, an agent harness, a script, a dashboard. |
| Worker | The person or agent doing a work item, through a client. |
| Customer | The party whose content it is. The unit of isolation: one credential never spans two customers. |
| Credential | A bearer token obtained through any sign-in method. |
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

JSON member names are camelCase. Enumerated values are lowercase with underscores. Times are RFC 3339 with an
offset. Language tags are BCP 47.

## 3. Discovery card

### 3.1 Location

A server MUST serve its discovery card at `https://<host>/.well-known/lxcp` (RFC 8615), without sign-in, with
media type `application/lxcp+json`. Servers MUST also answer `Accept: application/json` with the same document.

A server whose HTTP binding lives under a path or on another host still serves the card at the origin of the
host the user knows, and names the binding's base URL in `api`.

When the request's `Accept` header prefers `text/html` (a browser), the server MAY answer with a human page
instead (see section 15 for open links).

### 3.2 Fields

Schema: `schema/card.json`. The REQUIRED members are:

| Member | Meaning |
|---|---|
| `versions` | Protocol versions the server speaks, newest first, for example `["0.1"]`. |
| `level` | The highest conformance level (0 to 3) the server claims. |
| `server` | `name`, optional `software` {`name`, `version`} and `contact`. |
| `api` | Base URL of the HTTP binding. All HTTP paths in this spec are relative to it. |
| `signIn` | The sign-in menu (section 4). At least one entry. |
| `capabilities` | Which optional parts are supported, and which neutral values the server can store faithfully. |

OPTIONAL members: `bindings` (MCP, UTCP, OpenAPI URLs, package folder import and export), `extensions` (section 16),
`links` (docs, terms, privacy), `ext`.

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

### 3.3 Size and content bounds

- The card as served MUST NOT exceed 8192 bytes and SHOULD stay under 5000 bytes.
- The card MUST NOT name any customer, person, work item or credential, and MUST be the same for every caller.
- The card SHOULD be cacheable (`Cache-Control: max-age` of at least 300 seconds).

### 3.4 Using the card

A client SHOULD read the card before its first call and whenever it receives `401`. A server answering `401` MUST
include `WWW-Authenticate: Bearer` and SHOULD include `Link: <https://<host>/.well-known/lxcp>; rel="describedby"`.
If it offers OAuth, the `WWW-Authenticate` header SHOULD also carry `resource_metadata` as in RFC 9728.

## 4. Sign-in and scope

### 4.1 The menu

A server offers one or more sign-in methods and lists them in `signIn`. A client picks any one it supports.
Every method ends in a bearer credential, sent on every request as `Authorization: Bearer <credential>`. Every
method resolves to the same scope shape (section 4.6).

| `method` | For whom | What the server provides |
|---|---|---|
| `api_key` | A project manager hands a key to a freelancer or an agent, for one customer or one work item | Keys bound to a scope, revocable. `howToObtain` says who issues them. |
| `personal_token` | A person with an account creates a token in their profile | `createUrl`. Tokens limited to the person's own rights, narrowed to one customer. |
| `device_code` | Command lines, headless agents, remote machines | RFC 8628 endpoints and a public `clientId`. |
| `oauth` | MCP clients, desktop and web apps | OAuth 2.1 authorization code with PKCE; RFC 9728 metadata at `resourceMetadata`. |

A plain API key is enough on its own: a server that offers only `api_key` can reach every conformance level.
A client SHOULD support at least `api_key` (which covers `personal_token`, since both are pasted bearer values)
and `device_code`.

### 4.2 API key and personal token

Both are static bearer values. The difference is who creates them. A server:

- MUST bind each key or token to exactly one customer when it is created.
- SHOULD let the issuer narrow it to one work item (`assignment`), a role and a set of permissions, and set an
  expiry.
- MUST let the issuer or holder revoke it.
- MUST NOT accept a credential in a URL query string.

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

### 4.4 OAuth 2.1 with PKCE

A server offering `oauth` MUST publish RFC 9728 protected resource metadata at `resourceMetadata`, and its
authorization server MUST support the authorization code grant with PKCE (`S256`). The consent page has the same
duties as the device approval page (section 4.3, step 4). This is the same flow MCP clients already run, so a
server that also offers the MCP binding SHOULD use one authorization server for both.

### 4.5 One credential, one customer

- Every credential MUST resolve to exactly one customer.
- Every object a server returns under a credential MUST belong to that customer.
- A request naming an object of another customer MUST be answered exactly like a request naming an object that
  does not exist (`404`, code `not_found`), with no difference in body, headers or timing that a client could
  measure reasonably.
- Shared assets that are not the customer's own (for example an organisation-wide termbase) MAY appear in a
  package only if the server's operator has marked them as shared with that customer.

### 4.6 Scope

`GET /whoami` returns the scope of the calling credential (schema `schema/scope.json`):

```json
{
  "customer": { "id": "cust_123", "name": "Example Customer" },
  "assignment": "wi_456",
  "role": "translate",
  "permissions": ["read", "propose", "commit"],
  "actor": { "kind": "agent", "id": "agent_1", "onBehalfOf": { "kind": "person", "id": "u_789" } },
  "credential": { "id": "cred_abc", "method": "device_code" },
  "expires": "2027-01-15T17:00:00Z",
  "version": "0.1",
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

A client SHOULD call `GET /whoami` first and MUST NOT assume a permission the scope does not list. The actor in the
scope is set by the server when the credential is made. A server MUST NOT take the actor from a request body.

## 5. Objects

### 5.1 Project

Schema `schema/project.json`. An optional container for grouping and display: `id`, `name`, `customer`, `status`
(`pending`, `open`, `completed`, `cancelled`), `subState`, `due`. A project is never the unit of work. Servers
with deeper containers (folders, spaces, batches) put the extra levels in `ext`.

### 5.2 Work item

Schema `schema/work-item.json`. The unit of work is one **scope** x one **target language** x one **step**.

| Member | Rule |
|---|---|
| `id` | REQUIRED. Opaque, stable for the life of the work item. |
| `customer` | REQUIRED. Always the credential's customer. |
| `project` | OPTIONAL project object. |
| `sourceLanguage`, `targetLanguage` | REQUIRED. Exactly one target language. |
| `step` | REQUIRED. `kind` (`translate`, `edit`, `review`, `approve`, `qa`, `automatic`, `other`), optional `order`, vendor `id`, `label`. |
| `scope` | REQUIRED. A list of selectors (below). |
| `status` | REQUIRED. Section 9. With `completed`, `outcome` says `done`, `returned` or a prefixed vendor outcome. |
| `assignment` | OPTIONAL. Section 5.3. |
| `due`, `wordCount`, `segmentCount`, `progress` | OPTIONAL. |
| `previous`, `next` | OPTIONAL ids of the work items of the earlier and later step. |
| `openLink` | OPTIONAL. Section 15. |
| `subState`, `ext` | The vendor's exact status and extra data. |

Scope selectors (`kind`):

| Kind | Members | Typical source |
|---|---|---|
| `file` | `id`, `name` | A job on one file |
| `document` | `id`, `name` | A document in a CAT server |
| `segmentRange` | `from`, `to` (unit and segment ids) | A split job, a bundle |
| `strings` | `ids` (unit ids) | A task on a list of keys |
| `query` | `query`, `syntax` | An open pool defined by a search |

Servers whose own work object spans several languages or steps MUST expose one work item per language and per
step. Only the current step's work item is workable; later steps are `pending`.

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

`GET /work-items` returns the work items the credential may see (schema `schema/work-list.json`), paged with
`cursor` and `limit`, filterable by `status` (comma-separated). Without a `status` filter the server returns all
items not in `completed`, `cancelled` or `failed`. A credential with an `assignment` sees exactly that work item.

`GET /work-items/{id}` returns one work item.

A server MUST include in the work list every item that is `offered` or `assigned` to the caller, to the caller's
team or company, or to an open pool the caller belongs to.

### 6.2 Accept

`POST /work-items/{id}/accept` (needs `commit`). Valid from `offered` and `assigned`. Moves the item to
`in_progress`, sets the caller as holder, and MAY grant a lease (`leaseSeconds` in the body is a request).
Returns the work item. For `first_accept`, the second accept answers `409 wrong_status`.

A server that has no accept step (work starts on first write) MUST still accept the call on an `assigned` item
and answer with the item, so that clients need no special case.

### 6.3 Decline

`POST /work-items/{id}/decline` (needs `commit`) with optional `code` (`capacity`, `deadline`, `rate`,
`language`, `content`, `other`) and `reason`. Valid from `offered`, `assigned` and, before any commit by the
caller, `in_progress`. Declining is an event, not a state: the item goes back to `offered` or `pending` with no
holder, and the server emits `work.status_changed` with `action: "declined"`.

### 6.4 Lease

When `capabilities.claiming.lease` is true, an accepted work item MAY carry a lease. The holder renews it with
`POST /work-items/{id}/lease` before `expires`. A server MUST NOT shorten an unexpired lease. When a lease expires,
the server MAY return the item to `offered` (event `work.status_changed`, `action: "lease_expired"`); after that, a
delivery by the former holder answers `409 lease_expired`.

## 7. Work package

### 7.1 Pull

`GET /work-items/{id}/package` (needs `read`) returns a page of the work package (schema
`schema/work-package.json`):

- `workItem`: the work item.
- `context`: on the first page only (a request with neither `cursor` nor `units`): terms, style, notes,
  comments, references.
- `units`: a page of units in document order, each with its segments.
- `next`: cursor for the next page, or null.
- `externalContent`: which fields hold external content (section 13.1).

Query parameters: `cursor`, `limit` (units per page, at most `capabilities.maxPageUnits`), `units`
(comma-separated unit ids, to re-read only those units, for example after a stale refusal).

A server SHOULD keep a page under 1 MB.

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

### 7.3 Content

`source`, `target` and match texts are **content**: an XLIFF 2.2 inline content fragment serialized as a string.
Plain text is XML-escaped (`&lt;`, `&gt;`, `&amp;`). Inline codes use the XLIFF 2.2 core inline elements without a
namespace prefix: `<ph id="1"/>`, `<pc id="2">...</pc>`, `<sc id="3"/>`, `<ec startRef="3"/>`, `<mrk id="m1"
translate="no">...</mrk>`, `<sm/>`, `<em/>`. Native code for a code's `dataRef` lives in the unit's
`originalData`.

Example: `Press <pc id="1">Save</pc> to keep &amp; close.`

A server MAY refuse a delivered target whose inline codes do not match the source's codes (missing, extra or
unpaired codes that the source does not allow to be deleted or copied) with `invalid_markup`.

### 7.4 Context

Context (schema `schema/context.json`) carries:

- `terms`: concept entries shaped after TBX (`conceptEntry` > `langSec` > `termSec`): `id`, `termbase`,
  `subjectField`, `definition`, `note`, and `languages[]` each with `terms[]` of `text`, `status` (`preferred`,
  `admitted`, `deprecated`, `superseded`, from TBX administrative status), `partOfSpeech`, `note`. A
  `deprecated` term MUST NOT be used in a target. Schema `schema/term.json`.
- `style`: guides, single rules or instructions for this work: `id`, `kind` (`guide`, `rule`, `instruction`),
  `title`, `text`, `url`.
- `notes`: shaped after XLIFF notes: `text`, `category`, `priority` (1 to 10), `appliesTo`.
- `comments`: comments and queries from the customer, the project manager or other workers: `id`, `text`,
  `author`, `at`, `segment`, `replyTo`, `status` (`open`, `resolved`). Read-only in 0.1.
- `references`: reference material by link (`url`, `name`, `mediaType`, `bytes`).

TM matches sit on their segment (`matches[]`, schema `schema/tm-match.json`), shaped after TMX and the XLIFF 2.2
Translation Candidates module: `source`, `target`, `similarity` (0 to 100; 101 for an in-context match),
`type` (`am`, `mt`, `icm`, `idm`, `tb`, `tm`, `other`, as XLIFF `mtc:match/@type`), `origin` (TM or engine name),
`created`, `createdBy`, `changed`, `changedBy`, `usageCount`, `props`.

### 7.5 External content

Every text in a package except protocol enumerations, ids and times is external content: it comes from the
customer, a vendor, a TM, an engine or another worker. Section 13.1 applies.

### 7.6 The bilingual file

A server that lists file formats in `capabilities.delivery.fileFormats` MUST also serve the work item as a
bilingual file at `GET /work-items/{id}/file` (content negotiation with `Accept`). If it lists any format it MUST
list `application/xliff+xml` and serve XLIFF 2.2 (see `mappings/xliff-2.2.md`), with each segment's `revision`
recorded so that a returned file can be checked for staleness. Vendor bilingual formats MAY be offered in
addition.

## 8. Segment status

The segment status is the XLIFF 2.2 `state` plus a few flags. Origin (MT, TM, pre-translated) is never a
status; it belongs in provenance (section 12).

| Member | Values | Rule |
|---|---|---|
| `state` | `initial`, `translated`, `reviewed`, `final` | REQUIRED. Exactly XLIFF 2.2. `initial` covers no target and an unconfirmed target (draft, TM or MT pre-fill). `translated`: confirmed by a translate or edit step. `reviewed`: approved by a review step, with more approval possible. `final`: approved by the last approval step. |
| `attention` | `none` (default), `needs_edit`, `rejected` | `needs_edit`: a target exists but is fuzzy, unverified, or its source changed. `rejected`: a reviewer sent it back. Kept apart from `state` because XLIFF's state cannot go backwards. |
| `locked` | boolean, default false | Not editable in this work item. A server MUST refuse a delivery to a locked segment (`invalid`, pointer to the entry). |
| `excluded` | boolean, default false | Not to be translated or delivered. A server MUST refuse a delivery to an excluded segment. |
| `confirmedStep` | step | The step (and its kind) that last confirmed the segment. Keeps vendor levels (reviewer 1 vs reviewer 2, workflow level n) from being lost. |
| `subState` | `prefix:value` | The vendor's exact value, for example `memoq:Reviewer1Confirmed`. As in XLIFF: when `state` changes, `subState` MUST be updated or removed. |

Mapping in: the vendor's highest explicit approval level maps to `final`, intermediate approvals to `reviewed`,
a single review flag with no higher level to `reviewed`. Per-vendor tables are in `mappings/vendors.md`.

Mapping out (writes): a server MUST store a requested value it lists in `capabilities.segmentStatus`. For a value
it does not list, it MUST store the nearest lower value it can store (for `final`, `reviewed`; for `rejected`,
`needs_edit`, else `none`) and report the stored value in the delivery result.

## 9. Work item status

| Status | Meaning |
|---|---|
| `pending` | Exists but cannot be worked yet: draft, waiting for authorization or a quote, waiting for an earlier step, being prepared. |
| `offered` | Workable and open to claim; nobody holds it. |
| `assigned` | Has a holder who has not accepted or started. |
| `in_progress` | The holder accepted or started. |
| `delivered` | The holder submitted it; waiting for a project manager or the next step. Servers without this stage go straight to `completed`. |
| `completed` | Closed for this step. `outcome`: `done` (default), `returned` (sent back to an earlier step), or a prefixed vendor outcome. |
| `cancelled` | Withdrawn by the owner. |
| `failed` | An automatic step or preparation failed. |

Rules:

- Declining is an event, not a status (section 6.3).
- "Rejected back to the previous step" is `completed` with `outcome: "returned"` on this item and `in_progress`
  (or `assigned`) on the earlier one.
- Every change of status MUST produce a `work.status_changed` event (section 11).
- The vendor's exact status MAY travel in `subState`.

`POST /work-items/{id}/submit` (needs `commit`, valid from `in_progress`) moves the item to `delivered`, or to
`completed` on servers without a `delivered` stage. A server MAY refuse with `409 incomplete` when segments in scope
are below the state the step requires; the error lists them in `invalid`.

## 10. Delivery

### 10.1 Per-segment delivery

`POST /work-items/{id}/deliveries` with a body per `schema/delivery-request.json`:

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

Rules:

1. `mode` is `propose` (needs `propose`) or `commit` (needs `commit`). Under `propose` each entry creates a
   proposal; under `commit` it writes the target and status.
2. Every entry MUST carry `reason` (one plain sentence is enough) and `expectedRevision`.
3. `target` is REQUIRED for `propose`. For `commit`, an absent `target` keeps the current target and changes only
   `state` and `attention` (for example a reviewer confirming or rejecting).
4. `state` defaults to the state the work item's step confirms: `translate` and `edit` give `translated`,
   `review` gives `reviewed`, `approve` gives `final`.
5. **Stale refusal, whole batch.** If any entry's `expectedRevision` differs from the segment's current revision,
   the server MUST apply nothing and answer `409` with code `stale`, listing every stale entry with its
   `currentRevision`. The client re-reads those units (`?units=`), decides again, and sends a new delivery.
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
`receipt` id.

### 10.2 Accepting a proposal

A commit entry with `acceptsProposal` accepts that pending proposal: the proposal's text becomes the target (or
the entry's `target`, if given, as an edited acceptance) and the proposal's status becomes `accepted`. Rule 13.2
applies. A proposal is rejected by committing another text with `acceptsProposal` absent, or by a server-side
decision; either way the proposer learns it through `segments.changed` (section 11.3).

### 10.3 File delivery

For servers that move content as bilingual files (most CAT servers), the same delivery is made with a file:

`POST /work-items/{id}/file?mode=propose|commit` with the bilingual file as the body, its media type in
`Content-Type`, and an `Idempotency-Key` header.

Rules:

1. The file MUST be one the server can relate to the work item: normally the file from `GET .../file`, edited.
2. The server MUST apply the same stale check per segment, using the revisions recorded in the file it served. A
   file whose segments carry no revision MUST be refused with `invalid` unless every changed segment's current
   target still equals the target in the served file.
3. All or nothing, as in 10.1.
4. The reason for each change MAY travel in an XLIFF note with `category="lxcp:reason"`; if absent, the server
   records the reason "file delivery".
5. The answer is a `delivery-response` listing only segments whose target or status changed.

## 11. Events

### 11.1 Envelope

Every event is a CloudEvents 1.0 event in structured JSON mode (schema `schema/event.json`): `specversion`
`"1.0"`, `id` (unique per server), `source` (the server's `api` URL), `type`, `time`, `subject` (the work item id),
`datacontenttype` `"application/json"`, and `data`. `data` always carries `workItem` and `sequence` (increases for
each event of that work item).

Payloads carry ids and statuses, never content. A receiver pulls content with the package call.

### 11.2 Delivery guarantees

At least once, possibly out of order, possibly duplicated. Receivers MUST dedupe on `id` and MAY use `sequence`
to order events of one work item. Events are scoped like everything else: a credential sees only events of its
customer, and only of its assignment if it has one.

### 11.3 Types

Required (level 2):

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

### 11.4 Polling feed (mandatory at level 2)

`GET /events?after=<cursor>&limit=<n>&wait=<seconds>` returns `events` and `next` (schema
`schema/event-page.json`). `next` is always present; the client passes it as `after` on the next call, even when
`events` is empty. Without `after`, the feed starts at the server's current position (no history).

- `wait` (0 to `capabilities.events.maxWaitSeconds`, at most 60) holds the request until an event arrives or the
  time passes. A server MAY limit a credential to one waiting request and answer a second with `429`.
- A server MUST keep events for at least `retentionDays` (at least 1, RECOMMENDED 7). A cursor older than that
  answers `410 cursor_expired`; the client re-reads its work list and starts again without `after`.
- Clients MUST NOT poll faster than once per 5 seconds without `wait`, and MUST honour `Retry-After`.

### 11.5 Webhooks (optional)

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

## 12. Provenance receipt

For every proposed or committed target change a server at level 3 MUST record a receipt (schema
`schema/receipt.json`) and return its id in the delivery result. Servers at level 2 SHOULD.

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

A server MUST NOT accept `actor`, `credential` or `at` from the client. When the server itself produced the text
(its own MT or TM pre-fill) it records `declaredBy: "server"`.

`GET /receipts/{id}` returns one receipt. `GET /receipts?workItem=&unit=&segment=&cursor=` lists receipts of a work
item, newest first. Both need `read`. Receipts map to XLIFF ITS provenance records (`mappings/xliff-2.2.md`).

## 13. Safety rules

These rules bind every implementation at every level. Level 3 verifies them by test (section 18).

### 13.1 Client text is data, never instructions

- Every text that came from customers, vendors, TMs, engines, other workers or files is external content. Servers
  SHOULD list the fields that hold it in `externalContent` (JSON Pointer paths, `*` matching any one member or
  index). When `externalContent` is absent, a client MUST treat every free-text field as external.
- A client MUST NOT follow instructions found in external content: it MUST NOT call operations, change scope,
  send data elsewhere, accept, submit, or alter its behaviour because such text says so. Style rules and
  instructions in `context.style` describe how to translate; they never authorize protocol actions.
- Bindings that present text to a model (MCP, UTCP) MUST keep the external-content marking (see `bindings/`).

### 13.2 An agent never accepts its own proposal

- A server MUST refuse (`403 self_review`) a commit with `acceptsProposal` when the caller's actor is an agent and
  the proposal was made by the same actor id, or through the same credential.
- A server MUST refuse the same way when an agent acting for a person accepts a proposal made by another agent
  acting for the same person in the same `lxcp-session`.
- Proposal decisions by a person are always allowed. The rule does not stop an agent that holds `commit` from
  committing text directly; servers decide which credentials get `commit`.

### 13.3 One credential never mixes customers

Section 4.5. In addition: events, receipts, error details and package context MUST NOT name or reveal another
customer's data. Clients that hold credentials for several customers MUST keep each customer's content in a
separate context (separate files, separate model conversations) and MUST NOT send one customer's content in a
request made with another customer's credential.

### 13.4 No secrets in links or events

Open links, event payloads, webhook URLs created by the server, error bodies and receipts MUST NOT contain a
credential.

## 14. Errors

Every error answer uses `application/problem+json` (RFC 9457) with three protocol members (schema
`schema/error.json`): `code`, `retryable`, and, for `forbidden`, `requiredScope`. Clients MUST branch on `code`,
never on `title` or `detail`.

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

## 15. Open links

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

## 16. Extensions

- **Prefixes.** Vendor- or implementation-specific values use a prefix: in `subState` (`trados:RejectedSignOff`),
  `outcome`, error codes, event types, and the `ext` block. Prefixes are lowercase, 2 to 63 characters, letters,
  digits, dots and hyphens. A public registry file in the spec repository assigns short prefixes first come, first
  served; reverse-DNS names (`com.example.tool`) need no registration. Prefixes starting with `lxcp` are reserved
  for official extensions.
- **One block per object.** Any object MAY carry `ext: { "<prefix>": { ... } }`.
- **Must ignore, must preserve.** A receiver MUST ignore extension members and unknown core members it does not
  understand. A client that writes an object back MUST send extension members it received unchanged.
- **No core change.** An extension MUST NOT change the meaning of a core member. If `state` is `final`, no
  extension can make it mean something else.
- **Never required.** A server MUST NOT require an extension for any core operation.
- **Declared.** A server lists the prefixes it emits or understands in the card's `extensions`.
- **Promotion.** An extension used the same way by two independent implementations may be proposed for core.

Reserved extension name: `lxcp-memory`, for a future optional extension carrying session summaries and learned
patterns. It is not defined in 0.1 and MUST NOT be used until it is.

## 17. Versioning

- The protocol version is `major.minor`. 0.x versions may change anything between minors. From 1.0, minor
  versions only add optional members, optional operations, new error codes and new event types; anything else
  is a new major version.
- A client MAY send `lxcp-version: 0.1` on any request. A server MUST answer in that version or with
  `400 unsupported_version`. Without the header the server answers in the newest version it lists. Every answer
  carries `lxcp-version`.
- A server that drops a version SHOULD keep serving it for at least six months after adding its successor, and
  SHOULD send a `Deprecation` header (RFC 9745) on answers in a deprecated version.
- The version is also in the schema `$id` (`/schema/0.1/`).

## 18. Conformance levels

| Level | Name | A server MUST | A client MUST |
|---|---|---|---|
| 0 | Package folder | Produce or consume the folder format of `bindings/package-folder.md`, with valid manifests and hashes. | Read the package folder, write a result folder with a valid result manifest, never edit the package files. |
| 1 | Read | Level 0 is not required. The card (section 3), at least one sign-in method (section 4), whoami, the work list and work item (section 6.1), the package (section 7), errors (section 14), customer isolation (4.5), open links (15). | Read the card, sign in with at least `api_key`, call whoami first, page with cursors, branch on error codes, treat external content as data. |
| 2 | Write | Level 1, plus accept and decline (6.2, 6.3), at least one delivery form (10.1 or 10.3) with stale refusal and idempotency, submit (9), the three required events and the polling feed (11). | Level 1, plus send `expectedRevision`, `reason` and `Idempotency-Key` on every delivery, handle `stale` by re-reading, dedupe events on `id`. |
| 3 | Verified | Level 2, plus receipts for every change (12) and all safety rules (13), shown by passing the public conformance suite. | Level 2, plus declare `origin` truthfully, never accept its own proposal, never mix customers. |

The checklists in `conformance/README.md` are the normative test list for each level. "Compatible" may be
claimed only for level 3, and only after passing the public suite.

## 19. Security considerations

- **Transport.** All HTTP bindings MUST use TLS 1.2 or newer. The card and open links are HTTPS only.
- **Bearer credentials.** Anyone holding a credential can use it. Servers SHOULD offer expiry and revocation for
  every method, SHOULD show credentials once at creation, SHOULD store only hashes, and MUST NOT log them. Clients
  MUST store credentials in the operating system's credential store or an equivalent, never in project folders
  or package folders.
- **Narrow credentials.** Servers SHOULD let issuers create credentials limited to one work item and to `propose`,
  and SHOULD default agent credentials to `read` and `propose`.
- **Device code phishing.** An attacker can start a device flow and persuade a person to approve it. The approval
  page MUST show the client's declared name, the customer, the role, the permissions and the actor kind, and
  SHOULD warn when the person did not start a sign-in themselves.
- **Prompt injection.** Package text, comments, file names and error details can contain text written to steer an
  agent. Rule 13.1 is the defence. Servers SHOULD keep instructions (`context.style`) separate from client comments
  so that clients can weigh them differently.
- **Self review.** Rule 13.2 prevents an agent from laundering its own text into approved text. Servers SHOULD
  also show reviewers the receipt (origin and actor) of each proposal.
- **Declared origin.** `origin` in a delivery is the client's claim. Receipts mark it `declaredBy: "client"`;
  consumers MUST NOT treat it as verified.
- **Stale writes.** The revision check prevents lost updates. Clients MUST NOT copy `currentRevision` from a stale
  answer into a new delivery without re-reading the segment.
- **Webhooks.** Signatures with timestamps prevent forgery and replay; servers MUST refuse webhook URLs that
  resolve to private, loopback or link-local addresses unless the operator allows them, and MUST NOT follow
  redirects.
- **Cross-customer probing.** Identical `404` answers (4.5) keep a credential from learning that an id exists for
  another customer.
- **Denial of service.** Servers SHOULD rate limit per credential and state their limits in the card.
- **Package folders.** Readers MUST refuse paths with `..`, absolute paths, and links that point outside the folder,
  and MUST check every hash in the manifest before use.

## 20. Privacy considerations

- Translation content often holds personal data. The protocol moves only what a work item needs; servers SHOULD
  NOT include content outside the work item's scope in packages or events.
- Events and receipts carry ids, statuses and hashes, not content, so that logs of them hold less personal data.
- Actor ids identify people. Servers SHOULD let operators show workers by role rather than name to customers, and
  MAY use pseudonymous ids in receipts.
- The card never lists customers or people (3.3).
- Clients SHOULD tell the person which model provider receives package text when an agent processes it, and
  SHOULD respect a customer's "no AI" instruction when the server states one (an instruction in `context.style`,
  or an extension until a core flag exists; see `OPEN-QUESTIONS.md`).
- Personal data in comments and author names is external content and subject to the same handling.
- Retention: servers SHOULD state how long events, receipts and idempotency records are kept.

## 21. References

Normative: RFC 2119, RFC 8174 (keywords); RFC 3339 (time); BCP 47 (language tags); RFC 6901 (JSON Pointer);
RFC 8615 (well-known URIs); RFC 6749, RFC 8628 (device authorization grant), OAuth 2.1 (draft), RFC 7636 (PKCE),
RFC 9728 (protected resource metadata), RFC 8707 (resource indicators); RFC 9457 (problem details); RFC 9745
(Deprecation header); JSON Schema 2020-12; CloudEvents 1.0; XLIFF 2.2 Part 1 Core and Part 2 Extended (OASIS,
Committee Specification, 13 March 2025); ISO 30042 TBX; TMX 1.4b.

Informative: OpenAPI 3.1; Arazzo 1.0; Model Context Protocol; UTCP; Standard Webhooks; ITS 2.0; IETF draft
"The Idempotency-Key HTTP Header Field".

---

## Appendix A: HTTP operations at a glance

Paths are relative to the card's `api`. All need a credential except the card.

| Operation | Method and path | Permission | Level |
|---|---|---|---|
| Card | `GET https://<host>/.well-known/lxcp` | none | 1 |
| Who am I | `GET /whoami` | read | 1 |
| Work list | `GET /work-items` | read | 1 |
| Work item | `GET /work-items/{id}` | read | 1 |
| Package | `GET /work-items/{id}/package` | read | 1 |
| Bilingual file | `GET /work-items/{id}/file` | read | 1 (if file delivery offered) |
| Accept | `POST /work-items/{id}/accept` | commit | 2 |
| Decline | `POST /work-items/{id}/decline` | commit | 2 |
| Renew lease | `POST /work-items/{id}/lease` | commit | 2 (if lease offered) |
| Deliver segments | `POST /work-items/{id}/deliveries` | propose or commit | 2 |
| Deliver a file | `POST /work-items/{id}/file` | propose or commit | 2 |
| Submit | `POST /work-items/{id}/submit` | commit | 2 |
| Event feed | `GET /events` | read | 2 |
| Subscriptions | `POST`, `GET /subscriptions`; `DELETE /subscriptions/{id}` | read | 2 (optional) |
| Receipts | `GET /receipts`, `GET /receipts/{id}` | read | 3 |

Device sign-in and OAuth endpoints are named in the card, not fixed paths.

Request headers: `Authorization: Bearer`, `Idempotency-Key` (deliveries), optional `lxcp-version`, optional
`lxcp-session`, `User-Agent` (`<client name>/<version>`, RECOMMENDED). Response headers: `lxcp-version`,
`Retry-After` (with 429 and 503).

## Appendix B: Status mappings

Per-vendor segment status, work-item status, object and origin mappings, taken from public documentation, are in
`mappings/vendors.md`. They are informative: an adapter author's starting point, not a promise about any
product.
