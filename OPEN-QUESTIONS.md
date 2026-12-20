# Open questions for 0.1 and 0.2

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

Everything undecided, each with a recommended answer. Items marked **(draft decision)** are already written into
spec 0.1 that way and can be reversed cheaply now; the rest are left out of 0.1.

## Name and identity

1. **The name.** DECIDED 2026-12-20: LXCP (Localization Exchange and Context Protocol), home lxcp.org. US, EU and UK knockout searches clean for software (classes 9 and 42); LXCP was dropped because it is an ETF ticker. Lawyer clearance and the trademark filing are still open.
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
    keep for 0.1. A session object (open, close, summary) belongs with the reserved `lxcp-memory` extension.

15. **Storing an unsupported status:** the server stores the nearest lower value and reports it. Recommendation:
    keep; refusing would make clients special-case every server.

## Scope questions (left out of 0.1)

16. **Session summaries and learned patterns.** Founder decision: not in 0.1; extension name `lxcp-memory` reserved.
    Recommendation: define it after 1.0 as an optional extension, with summaries that a person confirms before any
    server stores them as rules.

17. **Plurals, gender and select content** (XLIFF 2.2 Plural, Gender and Select module; string tools use plural
    maps). Recommendation: 0.2 optional extension that carries plural forms in the XLIFF 2.2 module shape; until then
    adapters for string tools expose each plural form as its own segment.

18. **Several candidate translations with votes** (Crowdin, Weblate). Recommendation: out; core has one target plus
    proposals and matches. Votes stay vendor-side (`ext`).

19. **Creating comments and queries** (a worker asking the customer a question). Recommendation: 0.2, optional
    `POST /work-items/{id}/comments` with the same comment shape; it is the most requested missing write.

20. **QA issues** (beyond the optional `qa.completed` counts). Recommendation: 0.2 optional object with `category`
    (free string), `severity` (`neutral`, `minor`, `major`, `critical`), `segment`, `message`; the taxonomy is named,
    not fixed.

21. **A separate proposal decision event** (`proposal.decided`) instead of proposal changes inside
    `segments.changed`. Recommendation: keep it inside `segments.changed` for 0.1; split it out if agent builders
    ask, since a harness mostly waits for exactly this.

22. **Releasing a lease without declining.** 0.1 uses decline (allowed from `in_progress` before any commit).
    Recommendation: keep; add `release` only if a server needs "give back but keep my commits".

23. **Live TM and termbase lookup** (concordance search). Recommendation: out of 0.1; the package carries matches and
    terms. Consider an optional lookup operation in 0.2 if agents need more than the package gives.

24. **Optional sign-in extras:** OAuth client credentials (service integrations) and capability links (a link that
    is itself a short-lived key for one work item). Recommendation: allow client credentials in 0.2 as a fifth menu
    entry; never allow capability links that reach more than one work item or live longer than 24 hours.

25. **A customer "no AI" flag.** Some customers forbid sending their text to AI services. Recommendation: add an
    optional core member in 0.2 (`workItem.aiPolicy`: `allowed`, `local_only`, `forbidden`), because a client must
    see it before it sends anything to a model; until then servers state it as a style instruction.

26. **Reference files inline.** 0.1 links to them. Recommendation: keep links; the package folder can copy them in.

27. **Word counts and pricing.** Out of scope (tools compete here). Recommendation: keep out; `wordCount` stays
    informational.

## Bindings and conformance

28. **Which MCP revisions a level 3 server must serve** (2026-07-28 stateless, 2025-11-25). Recommendation: require
    neither; require that the card states the revisions served, and test the binding on what it states.

29. **UTCP field names** are unconfirmed against a published UTCP 1.0.x schema. Recommendation: verify before the
    first public release, and generate the manual from the OpenAPI file.

30. **XLIFF 2.2 mapping details** marked UNCONFIRMED in `mappings/xliff-2.2.md` (metadata group placement and ids,
    `mtc:match` children, ITS `provRef`). Recommendation: validate the example file with an XLIFF 2.2 validator
    and fix the mapping before 0.2.

31. **Conformance suite runner.** The checklists exist; the runner does not. Recommendation: a small runner with a
    mock server (for client tests) and a fixture seeding hook (for server tests), published with the first
    reference implementation; the report format in `conformance/README.md`.

32. **"Compatible" mark and trademark policy.** Recommendation: allow "implements <name> 0.1 level N" for anyone who
    publishes a passing report; reserve "<name> compatible" for level 3 and write the policy when the name is
    registered.

## Governance

33. **Neutral home.** The README promises a move after two outside implementations pass. Recommendation: decide
    between a Linux Foundation project and a W3C Community Group at that point, not now; write the trigger and the
    promise into a GOVERNANCE file at the first public release.

34. **Proposal process.** Recommendation: copy the MCP proposal style (numbered proposals, a working prototype
    before acceptance, a conformance test before "final"), set up with the public repository.

35. **Licence review.** Apache 2.0 for spec and code, CC BY 4.0 for prose. Recommendation: have a lawyer confirm the
    split and add a short patent non-assert pledge for the spec text.
