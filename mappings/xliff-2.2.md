# Mapping to XLIFF 2.2 (Localization Exchange and Context Protocol 0.1, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders. The `lxcp:` categories and `lxcp-` ids
> below change with a rename (see README.md).

Status: normative for servers that offer file delivery (spec 7.6 and 10.3): the bilingual file they serve MUST
follow this mapping. Informative otherwise.

Source: XLIFF 2.2 Part 1 Core and Part 2 Extended (OASIS, Committee Specification, 13 March 2025). Whether 2.2
reached OASIS Standard status is UNCONFIRMED. Points marked UNCONFIRMED below must be checked against the XLIFF
2.2 schemas and an XLIFF validator before 1.0. The example file is `examples/package-folder/wi_456/files/product-guide.xlf`.

Namespaces: core `urn:oasis:names:tc:xliff:document:2.2`; Metadata `urn:oasis:names:tc:xliff:metadata:2.0`
(prefix `mda`); Translation Candidates `urn:oasis:names:tc:xliff:matches:2.0` (`mtc`); Glossary
`urn:oasis:names:tc:xliff:glossary:2.0` (`gls`); ITS module (`its`, for provenance).

## 1. Principle

XLIFF carries content and segment state. It has no work item, assignment, revision or attention. Those go into
the Metadata module under categories starting with `lxcp:`, so that any XLIFF tool keeps them (modules must be
preserved) and ignores them safely.

## 2. Work item and files

| Protocol | XLIFF 2.2 |
|---|---|
| `sourceLanguage`, `targetLanguage` | `<xliff srcLang trgLang>` |
| Scope selector of kind `file` or `document` | One `<file id="<selector id>" original="<selector name>">` |
| Other selector kinds | One `<file>` holding the units in scope; the selector is kept as `mda:meta type="selector"` (JSON text) |
| Work item id, server, step | `<file>`-level `<mda:metadata><mda:metaGroup category="lxcp:workItem">` with `mda:meta` of `type` `id`, `server`, `step.kind`, `step.id` |
| Project, customer | Not written (the server knows them from the work item id). |

## 3. Units and segments

| Protocol | XLIFF 2.2 | Notes |
|---|---|---|
| `unit.id` | `<unit id>` | |
| `unit.name` | `<unit name>` | |
| `unit.context` | `<note category="lxcp:context">` | |
| `unit.notes[]` | `<notes><note id category priority appliesTo>` | Same members. |
| `unit.originalData` | `<originalData><data id>` | |
| `segment.id` | `<segment id>` | |
| `segment.source`, `segment.target` | `<source>`, `<target>` | Content strings are XLIFF inline fragments already; written as XML in the core namespace. |
| `segment.state` | `<segment state>` | Identical values. |
| `segment.subState` | `<segment subState>` | Identical rule: when `state` changes, update or remove `subState`. |
| `segment.revision`, `attention`, `locked`, `excluded`, `confirmedStep`, `origin.kind` | Unit-level `<mda:metadata><mda:metaGroup id="lxcp-<segment id>" category="lxcp:segment">` with `mda:meta type` = `segment` (the segment id), `revision`, `attention`, `locked`, `excluded`, `confirmedStep.kind`, `confirmedStep.id`, `origin.kind` | XLIFF 2.2 allows `mda:metadata` on file, group and unit but not on segment, hence one group per segment inside the unit. Uniqueness scope of the group `id` UNCONFIRMED. |
| `excluded` on every segment of a unit | Also `<unit translate="no">` | |
| `maxLength` | Size and Length Restriction module (`slr:storageRestriction` or `slr:sizeRestriction`) | UNCONFIRMED attribute choice; optional. |
| `matches[]` | `<mtc:matches><mtc:match ref="#<segment id>" similarity type origin>` with `<source>` and `<target>` | `similarity`, `type`, `origin` map one to one. `created`, `changedBy` and other TMX fields go into an `mda:metadata` inside the match (UNCONFIRMED that `mtc:match` allows it). |
| `termRefs[]` and their entries | `<gls:glossary><gls:glossEntry id="<term id>">` with `<gls:term>` (source) and one `<gls:translation>` per `preferred` or `admitted` target term, `<gls:definition>` | Term status and deprecated terms do not fit the Glossary module; the full entries travel as a TBX file (see `tbx-tmx.md`). |
| `commentRefs[]` and the comments | `<note id="<comment id>" category="lxcp:comment">` | Author and time are lost unless kept in `mda`. |
| `proposals[]` | Not written. | Proposals live on the server. |

Element order inside `<unit>`: module elements (`mtc:matches`, `gls:glossary`, `mda:metadata`) first, then
`<notes>`, `<originalData>`, segments (UNCONFIRMED against the 2.2 schema).

## 4. Returned files (file delivery)

- The worker edits `<target>` and `state`, and leaves every `lxcp:` metadata group unchanged.
- The server compares each segment's `revision` in the returned file with the current revision (spec 10.3).
- A reason for a change MAY be written as `<note category="lxcp:reason" appliesTo="target">` in the unit; the
  server copies it into the receipt.
- The worker's tool MAY record provenance (section 5). The server records it as declared by the client.

## 5. Receipts as ITS provenance

| Receipt | ITS provenance record (`its:provenanceRecords` in the unit) |
|---|---|
| `actor` with kind `person` | `its:person` (name) and `its:personRef` (id URI) |
| `actor` with kind `agent` | `its:tool` (agent name and `origin.model`) and `its:toolRef` |
| `actor.onBehalfOf` | `its:person` / `its:personRef` on the same record as the tool |
| Step kind `review`, `approve` or `qa` | The `rev` variants: `its:revPerson`, `its:revTool` and their `Ref` attributes |
| `origin.kind`, `before.kind` | `mda:meta type="origin.kind"` and `type="before.kind"` in the segment's `lxcp:segment` group |
| `origin.detail` (engine, TM) | `its:tool` when no agent is named; else `mda:meta type="origin.detail"` |
| `id` | `mda:meta type="receipt"` |

ITS provenance has no "which segment" member; per-segment records need `its:provRef` from the segment content
(attribute name UNCONFIRMED, from ITS 2.0) or one record per unit when the unit has one segment.

## 6. Reading XLIFF 1.2 and vendor dialects

Many CAT servers export XLIFF 1.2 or a dialect of it (SDLXLIFF, MXLIFF, MQXLIFF). Adapters read them with this
table and keep the original value in `subState` (`xlf12:<value>`, or the vendor prefix for dialect attributes).

| XLIFF 1.2 `target/@state` | Neutral |
|---|---|
| none, `new`, `needs-translation` | `initial` |
| `needs-adaptation`, `needs-l10n` | `initial` + `attention=needs_edit` |
| `needs-review-translation`, `needs-review-adaptation`, `needs-review-l10n` | `translated` + `attention=needs_edit` |
| `translated` | `translated` |
| `signed-off` | `reviewed` |
| `final` | `final` |
| `trans-unit/@approved="yes"` with no state | `final` when no higher level exists, else `reviewed` |
| `trans-unit/@translate="no"` | `excluded` |

Dialect statuses (Trados `conf`, memoQ `mq:status`, Phrase confirmation level) are in `vendors.md`. Whether
`state` and `state-qualifier` survive a round trip through common converters is UNCONFIRMED.
