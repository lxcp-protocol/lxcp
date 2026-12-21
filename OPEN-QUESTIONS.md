# Open questions

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

Everything undecided, each with a recommended answer. Items marked **(draft decision)** are already written into
the spec that way and can be reversed cheaply now; the rest are left out. Questions 1 to 35 were raised with 0.1;
where they said "0.2" for a later addition, that now reads "0.3", since 0.2 was spent on the manual-first change.
Questions 36 onward are new in 0.2. Questions 52 onward are new in 0.3, which folded in what the first live run of a
reference manual client against a tool showed; questions that 0.3 settled say so.

## Name and identity

1. **The name.** DECIDED 2026-12-20: LXCP (Localization Exchange and Context Protocol), home lxcp.org. US, EU and UK knockout searches clean for software (classes 9 and 42); XLP was dropped because it is an ETF ticker. Lawyer clearance and the trademark filing are still open.
   Recommendation: choose a short, pronounceable name unlike any product or company name, check trademark and domain
   availability, then do the rename in one commit (the NAME notes list every place).

2. **Media type and well-known name.** `application/lxcp+json` and `/.well-known/lxcp` are unregistered.
   Recommendation: keep them unregistered until the name is final, then register the well-known URI with IANA
   (RFC 8615 has a light process) and the media type under the vendor tree or as `+json` structured syntax.

## Wire choices (draft decisions)

3. **Member naming: camelCase.** The research used camelCase (`subState`, `workItem`); some earlier internal APIs
   use snake_case (`required_scope`). Recommendation: keep camelCase (matches XLIFF and JLIFF); error member is
   `requiredScope`.

4. **Errors as RFC 9457 problem details** with `code`, `retryable`, `requiredScope`. Recommendation: keep; it is
   the standard shape and generic HTTP tooling understands it.

5. **Event type names without a prefix** (`work.offered`, not `lxcp.work.offered`). CloudEvents recommends
   reverse-DNS prefixed types. Recommendation: keep bare names; `source` and the absence of any registered prefix
   already identify core types, and bare names are easier for agents. Revisit only if an event bus collision is
   reported.

6. **Content as an XLIFF inline fragment string** rather than JLIFF-style arrays of text and code objects.
   Recommendation: keep the string form (agents and people read it; it maps to XLIFF verbatim). Add an optional
   structured form only if an implementer shows the string form fails them.

7. **Revisions as opaque strings, checked per segment.** Recommendation: keep. File-only adapters compute them from
   a hash of source, target and status.

8. **Accept, decline and submit need `commit`.** A propose-only agent can read and propose but cannot take or finish
   work. Recommendation: keep; it matches "propose, a person decides".

9. **Actor kinds: `person` and `agent` only.** The research also proposed `service` for integrations.
   Recommendation: keep two kinds in 0.1 (a service is an agent with no `onBehalfOf`); add `service` only if
   reviewers need to tell them apart.

10. **One device approval, several customers (decided).** The person ticks customers on one approval page; the
    token response carries `credentials`, one per customer, each scoped to exactly one customer, and `access_token`
    repeats the first for plain RFC 8628 clients. Open: whether the OAuth consent page should offer the same
    (recommendation: no for 0.1; OAuth stays one customer per grant, since MCP hosts hold one token per connection).

11. **Open link form** `https://<host>/.well-known/lxcp?workItem=<id>`. Recommendation: keep; it needs no new URI
    scheme. A custom scheme (`lxcp:`) for desktop apps is not needed in 0.1.

12. **Webhook signing: the Standard Webhooks scheme** (`webhook-id`, `webhook-timestamp`, `webhook-signature`).
    Recommendation: keep; it has libraries in many languages and matches the research's `id.timestamp.body` proposal.

13. **Event retention minimum of 1 day (7 recommended).** Recommendation: raise the minimum to 7 days for level 2 once
    two implementations confirm it is cheap.

14. **Sessions as a header only** (`lxcp-session`, recorded in receipts), with no session object. Recommendation:
    keep for 0.1. A session object (open, close, summary) belongs with the reserved `lxcp-memory` extension. Since
    0.3 a manual can pass the same id into a native call as `$.client.session`; that is still only an id. (Not to be
    confused with a manual's `session` block, which is the sign-in-time reads of spec 14.15.)

15. **Storing an unsupported status:** the server stores the nearest lower value and reports it. Recommendation:
    keep; refusing would make clients special-case every server.

## Scope questions (left out of 0.1)

16. **Session summaries and learned patterns.** Founder decision: not in 0.1; extension name `lxcp-memory` reserved.
    Recommendation: define it after 1.0 as an optional extension, with summaries that a person confirms before any
    server stores them as rules.

17. **Plurals, gender and select content** (XLIFF 2.2 Plural, Gender and Select module; string tools use plural
    maps). Recommendation: 0.3 optional extension that carries plural forms in the XLIFF 2.2 module shape; until then
    adapters for string tools expose each plural form as its own segment.

18. **Several candidate translations with votes** (Crowdin, Weblate). Recommendation: out; core has one target plus
    proposals and matches. Votes stay vendor-side (`ext`).

19. **Creating comments and queries** (a worker asking the customer a question). Recommendation: 0.3, optional
    `POST /work-items/{id}/comments` with the same comment shape; it is the most requested missing write.

20. **QA issues** (beyond the optional `qa.completed` counts). Recommendation: 0.3 optional object with `category`
    (free string), `severity` (`neutral`, `minor`, `major`, `critical`), `segment`, `message`; the taxonomy is named,
    not fixed.

21. **A separate proposal decision event** (`proposal.decided`) instead of proposal changes inside
    `segments.changed`. Recommendation: keep it inside `segments.changed` for 0.1; split it out if agent builders
    ask, since a harness mostly waits for exactly this.

22. **Releasing a lease without declining.** 0.1 uses decline (allowed from `in_progress` before any commit).
    Recommendation: keep; add `release` only if a server needs "give back but keep my commits".

23. **Live TM and termbase lookup** (concordance search). Recommendation: out of 0.1; the package carries matches and
    terms. Consider an optional lookup operation in 0.3 if agents need more than the package gives.

24. **Optional sign-in extras:** OAuth client credentials (service integrations) and capability links (a link that
    is itself a short-lived key for one work item). Recommendation: allow client credentials in 0.3 as a fifth menu
    entry; never allow capability links that reach more than one work item or live longer than 24 hours.

25. **A customer "no AI" flag.** Some customers forbid sending their text to AI services. Recommendation: add an
    optional core member in 0.3 (`workItem.aiPolicy`: `allowed`, `local_only`, `forbidden`), because a client must
    see it before it sends anything to a model; until then servers state it as a style instruction.

26. **Reference files inline.** 0.1 links to them. Recommendation: keep links; the package folder can copy them in.

27. **Word counts and pricing.** Out of scope (tools compete here). Recommendation: keep out; `wordCount` stays
    informational.

## Bindings and conformance

28. **Which MCP revisions a level 3 server must serve** (2026-07-28 stateless, 2025-11-25). Recommendation: require
    neither; require that the card states the revisions served, and test the binding on what it states.

29. **UTCP field names** are unconfirmed against a published UTCP 1.0.x schema, and since 0.2 every LXCP manual
    uses UTCP call templates. Recommendation: verify every point listed in `bindings/utcp.md` section 5 before the
    first public release; a wrong field name now breaks every manual, not just an optional binding.

30. **XLIFF 2.2 mapping details** marked UNCONFIRMED in `mappings/xliff-2.2.md` (metadata group placement and ids,
    `mtc:match` children, ITS `provRef`). Recommendation: validate the example file with an XLIFF 2.2 validator
    and fix the mapping before 0.3.

31. **Conformance suite runner.** The checklists exist; the runner does not. Recommendation: a small runner with a
    mock server (for client tests) and a fixture seeding hook (for server tests), published with the first
    reference implementation; the report format in `conformance/README.md`.

32. **"Compatible" mark and trademark policy.** Recommendation: allow "implements <name> 0.2 level N" for anyone who
    publishes a passing report; reserve "<name> compatible" for level 3 and write the policy when the name is
    registered.

## Manual first (new in 0.2)

The 2026-12-20 founder decision made the manual the core and the native binding optional. These questions follow
from it.

36. **How big the mapping language may grow.** The manual uses RFC 9535 JSONPath plus twelve small constructs
    (spec 14.6). Real tools will want string replacement, date rewriting (offsets without a colon), arithmetic on
    indexes and conditional joins. Alternatives: adopt JSONata or JMESPath whole, or allow embedded code.
    Recommendation: keep the small set and no code. When a tool needs more, mark the operation unsupported or
    explain in `notes`; add a construct only when three independent manuals need it, each with a check in
    `tools/check.py`. Embedded code would turn a manual into a program a client must sandbox.
    0.3 note: `concat` was added on the evidence of one live run, below the three-manual bar, because without it a
    manual could not put two native lists into the one `matches` list clients read; every other 0.3 change defines
    behaviour that was undefined (null template parts, `$.each` shadowing, the customer key's context) rather than
    adding power. Keep the bar for anything else.

37. **Trust in third-party manuals.** A manual decides where the credential goes, so a registry manual is a trust
    decision. Options: hosts allowlist only; hosts plus the person's confirmation; signed manuals. Recommendation:
    for 0.2, the `hosts` list checked on every call, confirmation of publisher and hosts before first use, and
    pinning by SHA-256 (spec 15.7, all already in the text). Add signatures (for example Sigstore over the manual
    bytes) when a registry exists, and let a vendor claim a registry entry by serving the same manual at its
    well-known location.

38. **Where community manuals live.** Recommendation: a separate public repository (for example
    `lxcp-protocol/manuals`), one folder per tool, CI running the MV checks on every pull request, each entry with
    its verification status and run report. No hosted service until there is demand. The spec repository keeps only
    the examples.

39. **Proposals differ per tool.** Some tools keep candidates beside the current translation, some have only an
    unconfirmed target, some neither. 0.2 adds `proposeAs` (`proposal`, `unconfirmed_target`). Open: whether a
    tool with neither should allow `propose` at all. Recommendation: no; a manual for such a tool offers only
    `commit`, and a propose-only agent cannot deliver there, which is the honest answer.

40. **Partial writes.** Per-segment native writes cannot be all or nothing. Options: add a `partial` outcome to
    `schema/delivery-response.json`; or keep the response and report the failure as an error listing what was
    written. Recommendation: add an optional `partial: true` with `written[]` and `notWritten[]` to the error body in
    0.3, after one manual client has run into it; until then the client reports it in its own log and to the person.

41. **Revisions synthesized by the client.** Most tools have no segment revision, so manuals use a `hash` over the
    segment's values. Two manuals for one tool could hash different fields and disagree. Recommendation: keep
    revisions opaque and per manual (a client never compares revisions across manuals), and recommend hashing
    source, target, every status field and the tool's modification time when it has one. Since 0.3 a native
    precondition says what it compares (`staleCheck.covers`); the revision hash should cover at least those members,
    so that the client's re-read catches the rest.

42. **Synthesized events.** Polling can produce `work.offered` and `work.status_changed`, and `source.changed` only on
    a re-read. Open: whether a manual client must poll packages to find source changes. Recommendation: no; a client
    re-reads before every write anyway (spec 15.2), which catches the change where it matters. Document a default
    poll interval of 60 seconds and never faster than the tool's stated rate limits.

43. **Vendor webhooks.** Many tools have webhooks, mostly unsigned and needing a public URL. Recommendation: leave
    them out of manuals in 0.2. Reconsider an optional `webhooks` recipe when a relay pattern (a small hosted
    receiver the person runs, which then is a server again) is shown to be worth its cost.

44. **Where client receipts live and how they travel.** Recommendation: a local JSON Lines log per customer and work
    item is REQUIRED (spec 15.5); putting the receipt inside a returned file is OPTIONAL. Define a small receipt
    export (`receipts.jsonl` in the package folder's `result/`, as level 0 already allows) so that a person can
    hand provenance to a reviewer who uses a different tool.

45. **Customer binding when a credential spans customers.** The client binds by the manual's `customer.key`, often a
    project id, because tools rarely expose a customer on work items. Recommendation: keep; require the person to
    confirm the binding when the credential is added, and have the client warn when a new work item's key is not
    bound to any customer (instead of silently dropping it), so the person can bind or ignore it. 0.3 settled where
    the key is evaluated (in the producing output's context, with `$.session` for credential-level facts); a key read
    only from the session checks the credential, not each item, and is allowed only when the tool pins the
    credential to one customer.

46. **Card or manual at `/.well-known/lxcp`.** 0.2 lets the location serve either, told apart by `lxcpManual`.
    Alternative: two paths (`/.well-known/lxcp` for the card, `/.well-known/lxcp-manual` for the manual).
    Recommendation: one path, since one host is either native or not; a native host names its identity manual from
    the card. Register only `/.well-known/lxcp` with IANA.

47. **The "works with LXCP" mark for manuals (draft decision in 0.3).** "works with LXCP 0.3 (manual)" for a tool
    whose manual has a passing MR run report, with "tool-enforced: <duties>" for each duty MR-12 proved
    (`verification.proven`); "LXCP compatible" only for native level 3, because receipts, events and the other rules
    stay with the client even when the tool enforces some duties. Say so in the trademark policy (question 32).

48. **Who runs the live test for a manual.** A live run (MR tests) needs an account on the tool, which the spec
    project may not have. Recommendation: the publisher runs it and publishes the report; a registry shows "docs
    only" until a report exists; a vendor's own report counts the same as anyone's.

49. **Manual version against tool version.** Tools change their APIs. Recommendation: `manualVersion` follows
    semantic versioning; `tool.apiVersion` names the native API version; a manual with a run report older than
    twelve months is shown as "tested, stale" by registries.

50. **Should the native binding stay in core at all?** With manuals, a tool vendor could simply publish a manual for
    a cleaner native API of its own. Recommendation: keep LXCP native, because it is the only way to get the rules
    enforced (self review, stale writes, customer isolation) and the conformance suite already targets it; but
    treat it as an upgrade path in all messaging, not the entry point.

51. **The UTCP profile.** An LXCP manual uses UTCP call templates verbatim (`bindings/utcp.md`). Open: whether to
    also ship a generated `tools[]` list inside each LXCP manual so that a UTCP client needs no converter.
    Recommendation: no for 0.2 (it doubles the document and can drift); publish a small converter script with the
    reference client and revisit if UTCP clients adopt the profile.

## From the first live run (new in 0.3)

52. **`setVars` removed, session block added (draft decision).** 0.2 let one operation save values for later ones,
    so `listWork` worked only after `whoami` had run. 0.3 replaces it with a `session` block run after sign-in.
    Open: whether the block needs a refresh interval for values that change during a credential's life.
    Recommendation: no; the block re-runs after a new sign-in, a token exchange and any `unauthenticated` answer.
    Add `refreshAfterSeconds` only when a manual shows a value that goes stale on its own.

53. **Context on later pages.** 0.3 lets `context` arrive on later pages with only new entries, so that terms a tool
    reports per string reach `context.terms`. This touches native servers too (a receiver must merge). Recommendation:
    keep, with native servers still SHOULD sending the whole context on the first page; revisit if a client
    implementer finds merging hard.

54. **Output checks on drafts (rule 13.1).** 0.3 adds a SHOULD: no target identical to its source unless the source
    does not change in translation; one retry, then a flag. Open: whether it should be MUST, and how a client
    recognizes an untranslated instruction. Recommendation: keep SHOULD and leave detection to the client; make the
    identical-target part MUST once two clients implement it without false alarms on names, codes and short UI
    strings.

55. **Reporting the residual race of a partial precondition.** A tool that compares only the target lets a lock or
    status change slip between re-read and write. 0.3 makes the client tell the person. Recommendation: add an
    optional `notCovered` list to `schema/delivery-response.json` in 0.4, so the warning travels with each delivery
    answer instead of only in the client's own interface.

56. **Proposal decisions through a manual.** A manual can synthesize only work list events; a tool's change feed of
    proposal decisions may sit outside what the credential reaches. Recommendation: in 0.4 allow
    `pollOperation: getPackage` with `synthesizes: ["segments.changed"]` (proposal status and target changes found by
    re-reading), with a minimum interval of 5 minutes, since it is expensive; until then a client learns decisions on
    its next package read.

57. **Proposals with no author (draft decision).** 0.3 makes `actor` and `at` optional on proposals and adds a free
    `label`. Alternative considered: `actor.kind: "unknown"`. Recommendation: keep absence, because an `unknown` actor
    kind would also become possible in scopes and receipts, where an actor must be known; never let `label` count as
    evidence for rule 13.2.

58. **Plain HTTP beyond loopback (draft decision: no).** 0.3 allows `http://` for `127.0.0.1`, `[::1]` and
    `localhost` only. Requests to also allow `*.localhost`, `*.test` or private network addresses should be refused:
    traffic that leaves the machine needs TLS, and a self-signed certificate on a LAN host is the operator's choice.

59. **Header names built from inputs (resolved in the 0.3 revision, draft decision).** Input names could not hold
    a hyphen, so no manual could send `If-Match`, `Idempotency-Key` or a session header. UTCP sends each
    `header_fields` entry as a header named exactly like the input, so the revision allows hyphens in input names
    (a hyphenated input is a header input only) instead of adding a header-name map that UTCP does not have.
    Alternative considered: `header_fields` as an object (header name to input name); rejected because a UTCP
    client would not read it. Still open under question 29: whether UTCP keeps the header name's case as written.

60. **Units finer than the native string.** Some tools split a string into sentence rows and do not expose which
    string or key a row came from, so an LXCP unit is a sentence and `unit.name` is empty. Recommendation: no core
    change; a manual says so in `content.notes`. Consider an optional `unit.group` (the native string id) only if two
    tools need it.

61. **Typed variables (draft decision).** 0.3 types variables as `string`, `integer` or `list` of strings.
    Recommendation: no objects or nested lists; a manual that needs structure in configuration is doing the client's
    job.

## From the second live run (new in the 0.3 revision)

62. **Value maps outside the four status tables (draft decision).** The second tool gave proposal status as numbers
    and the author as a type (`service`, `user`); LXCP could not map either. The revision adds two table kinds,
    `proposalStatus` and `actorKind`, rather than a general value table: a general table cannot be checked against
    the member it feeds, and `actor.kind` decides rule 13.2, so `actorKind` maps to `person` only for values that
    cannot stand for a key or an agent, with `agent` as the only allowed default. Recommendation: add a kind only
    when a live manual needs one; reconsider a general table if four or more kinds pile up.

63. **Error meaning in message text (draft decision).** Some tools signal stale only in an error message. The
    revision adds a `contains` matcher (exact, case-sensitive substring of a string value), usable in any condition.
    Message text changes with versions and languages, so a manual SHOULD prefer a structured member and note which
    versions and languages it checked; when the text drifts the row stops matching and the default mapping applies,
    which reports an error rather than a false success. Not added: a regular expression matcher (harder to read and
    to bound) and `containsPath` (a value from another query, which would let a `where` keep only glossary terms
    that occur in a segment's source, issue 4 of the second run). Recommendation: add `containsPath` in 0.4 if a
    second tool lacks a concordance route; until then a manual uses the tool's per-text term route.

64. **Naming a tool's own event feed for `events`.** `events` can only poll an LXCP operation (`pollOperation`), so a
    tool's own change feed, for example a feed of proposal decisions, cannot be named; a client learns those changes
    on its next read. Not fixed in the revision: it needs an output target for the event envelope, a native type to
    LXCP type table, rules for where the client keeps the cursor and where a new client starts, and event ids
    stable across restarts. Recommendation for 0.4: `events.via: "feed"` with `steps`, `pagination` of style
    `cursor` (the client stores the last cursor per credential and starts at the feed's current end), an output
    that maps each native change to `type` (through a new `eventType` table kind), `workItem` and `data`, and `id`
    as the hash of the manual URL and the native event id. Together with question 56 (`pollOperation: getPackage`)
    this covers tools with and without a feed.

## From the full round and the two-install test (new in the 0.4 revision)

65. **A credential's customer span per sign-in entry.** `customer.credentialSpansCustomers` is one value for the
    whole manual, but one tool can offer keys pinned to one customer and personal keys that reach every customer
    the person can see. The tested manual sets it to true for both, which is safe (the client filter applies to
    every item) but says less than the tool does. Recommendation for 0.5: an optional `spansCustomers` on each
    `signIn` entry, defaulting to the manual-level value.

66. **Connections on the wire.** Section 15.9 keeps connections inside the client. A tool could help: a manual
    could declare an install id (for example from a session step) so that a client notices when two connections
    point at the same install, or when a manual is moved to another install. Not added: no tool in the tests
    exposes a stable install id to an assistant credential. Recommendation: revisit when a native server is built;
    a card can carry it in `server`.

## Governance

33. **Neutral home.** The README promises a move after two outside implementations pass. Recommendation: decide
    between a Linux Foundation project and a W3C Community Group at that point, not now; write the trigger and the
    promise into a GOVERNANCE file at the first public release.

34. **Proposal process.** Recommendation: copy the MCP proposal style (numbered proposals, a working prototype
    before acceptance, a conformance test before "final"), set up with the public repository.

35. **Licence review.** Apache 2.0 for spec and code, CC BY 4.0 for prose. Recommendation: have a lawyer confirm the
    split and add a short patent non-assert pledge for the spec text.
