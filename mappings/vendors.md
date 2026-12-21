# Vendor mappings (Localization Exchange and Context Protocol 0.3, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

Status: informative. Built on 2026-12-20 from public vendor documentation only; nothing here was tested against a
live install. Product names are trademarks of their owners and are used only to describe how their public
interfaces map onto this protocol. "none" means the product has no such thing; "not documented" means the public
docs say nothing; **UNCONFIRMED** marks a fact the research could not confirm. Use these tables as an adapter
author's starting point, not as a promise about any product. Corrections from vendors are welcome.

Since 0.2 these tables are mainly input for LXCP manuals (spec section 14): the work item and segment status tables
become a manual's `statusTables`, the object table says what a manual's `listWork` maps, and the sign-in table says
what goes in a manual's `signIn`. Where a column below says "adapter", read "the manual and the client that runs
it" (or, for a tool that wants enforced rules, a native adapter server). "Adapter narrows" becomes the client's
customer binding (spec section 15.3), and "bridge" means only a native server can offer the narrow credential.
Worked manuals built from these tables are in `examples/manuals/`.

Provisional prefixes (for `subState`, `outcome`, `ext`): `phrase`, `phrasestrings`, `trados`, `memoq`, `wordbee`,
`xtm`, `smartcat`, `smartling`, `crowdin`, `lokalise`, `transifex`, `weblate`, `lilt`, `matecat`, `omegat`,
`okapi`. They are held for the vendors or their adapter authors (see `extensions/REGISTRY.md`).

## 1. Objects

| Vendor | `project` | `workItem` | Scope kind | Holder kinds | Adapter work needed |
|---|---|---|---|---|---|
| Phrase TMS | Project | Job part (file x language x step) | file, or `beginIndex` to `endIndex` range for split jobs | person, company (vendor) | none; one to one |
| Trados Cloud | Project | Task | files of the task (UNCONFIRMED) | person, group | confirm whether a task is per language |
| memoQ | Server project | Document (or slice) x role | document, slice | person, group, sentinel user for open | one work item per role from the document |
| Wordbee | Project | Job | document x target | company then person | none |
| XTM | Project | Task (bundle x step); job x step when no bundles | segment range | user, LSP, user group | none |
| Smartcat | Project | Document x stage (a task groups them) | document | person, vendor | split the task into documents or keep the task as a scope list |
| Smartling | Job | (job, locale, step) | string set or file | person, agency | synthesize: no object exists; status derived from counts |
| Phrase Strings | Job | Job locale x step (translate, review) | key set | person, team | split translate and review |
| Crowdin | Batch or project | Task | files, directories, branches or strings | person, team, vendor organization | none |
| Lokalise | Task | Task language | key set | person, group, none for AI tasks | none |
| Transifex | Task | Task language (`project:number:lang:step`) | string list | person | none |
| Weblate | Project | Translation (component x language), open pool | query | pool | synthesize; no assignment exists |
| Lilt | Job | Project (language pair) x document x step | document | person | assignment exists only in the UI |
| Matecat | Project | Job x stage | job (link) | pool (link holder) | synthesize |
| OmegaT | none | Project folder or repository mapping | repository include and exclude rules | repository user | package folder (level 0) only |
| Okapi Longhorn | Temporary project | Pipeline run (not a human work item) | input files | none | a converter behind other adapters, not a work source |
| XLIFF 2.2 | `<xliff>` metadata | `<file>` (one target language) | file | none | content only; see `xliff-2.2.md` |

Step kinds: Phrase steps by name; Trados `taskType.key`; memoQ Translator = `translate`, Reviewer1 = `review`,
Reviewer2 = `approve`; Wordbee `TR` = `translate`, `RV` = `review`; XTM `TRANSLATE`, `CORRECT` (`edit`), `REVIEW`,
`LQA` (`qa`); Smartcat `translation`, `editing`, `proofreading` (`approve`), `postediting` (`edit`); Smartling
`TRANSLATION`, `POST_TRANSLATION__EDIT` (`edit`), `PUBLISH` (`approve`); Crowdin `Translate`, `Proofread`
(`review`), `AiPreTranslate`, `MachinePreTranslate`, `TMPreTranslate` (`automatic`); Lokalise `translation`,
`review`, `automatic_translation` (`automatic`), `lqa_by_ai` (`qa`); Transifex `TRANSLATION`, `REVIEW`,
`PROOFREAD` (`approve`), `TQI_*` (`qa`); Matecat Translate, `R1` (`review`), `R2` (`approve`).

## 2. Segment status to neutral

| Vendor | Vendor value | Neutral | Lost in the mapping |
|---|---|---|---|
| XLIFF 2.2 | `initial` / `translated` / `reviewed` / `final` + `subState` | identical | nothing |
| Phrase TMS | no target | `initial` | nothing |
| Phrase TMS | target, `confirmed=false` | `initial` | nothing (origin goes to provenance) |
| Phrase TMS | confirmed at level 1 | `translated`, `confirmedStep` = level 1 | nothing |
| Phrase TMS | confirmed at level 2 to n-1 | `reviewed`, `confirmedStep` | nothing |
| Phrase TMS | confirmed at the last workflow level (n > 1) | `final` | nothing |
| Phrase TMS | `locked=true` | `locked` | lock reason only in `subState` |
| Trados SDLXLIFF | no `conf` / `Unspecified` | `initial` | nothing |
| Trados SDLXLIFF | `Draft` | `initial` + target | nothing |
| Trados SDLXLIFF | `Translated` | `translated` | nothing |
| Trados SDLXLIFF | `RejectedTranslation` | `initial`, `attention=rejected` | which level rejected (in `subState`) |
| Trados SDLXLIFF | `ApprovedTranslation` | `reviewed` | nothing |
| Trados SDLXLIFF | `RejectedSignOff` | `translated`, `attention=rejected` | level, in `subState` |
| Trados SDLXLIFF | `ApprovedSignOff` | `final` | nothing |
| memoQ | Not started | `initial` | nothing |
| memoQ | Edited | `initial` + target | nothing |
| memoQ | Machine translated, Pre-translated | `initial` + target | status carried origin; moves to provenance |
| memoQ | Translator confirmed | `translated` | nothing |
| memoQ | Reviewer 1 confirmed | `reviewed` | nothing |
| memoQ | Reviewer 2 confirmed (proofread) | `final` | nothing |
| memoQ | Rejected | `initial`, `attention=rejected` | which role rejected (UNCONFIRMED in MQXLIFF) |
| memoQ | confirmed by a higher role | `locked=true` for lower roles | the "lower role cannot edit" rule becomes a plain lock |
| Wordbee | no text | `initial` | nothing |
| Wordbee | text, `tsk=TR` | `translated` | nothing |
| Wordbee | text, `tsk=RV` (or a custom review code) | `reviewed` | custom task codes need a table per instance |
| Wordbee | `st=2` Problem | adds `attention=needs_edit` | reason sits in `err` |
| Wordbee | `st=1` Ok / `st=0` None | `attention=none` | Ok vs None (in `subState`) |
| Wordbee | `lck` | `locked` | nothing |
| XTM | `NEW` | `initial` | nothing |
| XTM | `TRANSLATED` | `translated` | nothing |
| XTM | `FINAL` (Proofed) | `reviewed` | XTM calls it final; neutral keeps `final` for signed off |
| XTM | `SIGNED_OFF` (Validated) | `final` | nothing |
| XTM | `NEEDS_REVIEW_TRANSLATION` (Rejected) | `initial`, `attention=rejected` | nothing |
| XTM | `APPROVED` / `NOT_APPROVED` | `subState` only | TM approval has no neutral field |
| Smartling | in Awaiting Authorization | `initial` | the work item's `pending` carries it |
| Smartling | unsaved draft, fuzzy tile | `initial` + target | nothing |
| Smartling | saved in a translation step | `translated` | nothing |
| Smartling | submitted past an edit or review step | `reviewed` | which step (in `confirmedStep`) |
| Smartling | Published | `final` | nothing |
| Smartling | excluded string | `excluded` | nothing |
| Phrase Strings | no translation | `initial` | nothing |
| Phrase Strings | `unverified=true` | `initial`, `attention=needs_edit` | nothing |
| Phrase Strings | `state` "translated" | `translated` | other values of the `state` enum not documented |
| Phrase Strings | `reviewed=true` | `reviewed` | nothing |
| Phrase Strings | `excluded=true` | `excluded` | nothing |
| Crowdin | Untranslated | `initial` | nothing |
| Crowdin | Translated (one or more suggestions) | `translated` | several voted candidates become one target plus proposals |
| Crowdin | Approved | `reviewed` (or `final` with a single approval step) | nothing if `confirmedStep` is set |
| Crowdin | Partially translated / approved (plurals) | lowest state over plural forms | per-form state |
| Crowdin | Hidden | `excluded` | hidden strings are visible to proofreaders |
| Lokalise | empty | `initial` | nothing |
| Lokalise | `is_unverified` / `is_fuzzy` | `initial`, `attention=needs_edit` | nothing |
| Lokalise | translated, verified | `translated` | nothing |
| Lokalise | `is_reviewed` | `reviewed` | nothing |
| Lokalise | custom translation statuses (several) | `subState` | only one `subState`; the rest go to `ext` |
| Transifex | no strings | `initial` | nothing |
| Transifex | `datetime_translated` set | `translated` | nothing |
| Transifex | `reviewed=true` | `reviewed` | nothing |
| Transifex | `proofread=true` or `finalized=true` | `final` | nothing |
| Weblate | `0` untranslated | `initial` | nothing |
| Weblate | `10` needs editing | `initial`, `attention=needs_edit` | nothing |
| Weblate | `20` translated | `translated` | nothing |
| Weblate | `30` approved | `reviewed` | no higher level; a `final` write also becomes `30` |
| Weblate | `100` read-only | `locked` | read-only is permanent; lock is per work item |
| Lilt | `is_confirmed` | `translated` | nothing |
| Lilt | `is_reviewed` | `reviewed` | Analyst Review has no segment flag |
| Matecat | `DRAFT` / `TRANSLATED` / `APPROVED` / `REJECTED` | `initial` / `translated` / `reviewed` (R2 approval `final`, UNCONFIRMED) / `initial` + `rejected` | R1 vs R2 approval (UNCONFIRMED) |
| OmegaT | untranslated / translated | `initial` / `translated` | OmegaT has no review state |
| Okapi | XLIFF 1.2 `approved` | `final` | `state` round trip UNCONFIRMED |

### 2.1 Neutral writes that cannot be stored faithfully

A server lists in the card only the values it can store (spec 8). These are the known gaps:

| Neutral write | Cannot be stored faithfully by |
|---|---|
| `reviewed` vs `final` | Weblate (both are `30`), Lilt, Lokalise, Phrase Strings (one review flag), OmegaT (no review) |
| `attention=rejected` | Weblate (becomes `10`), Lokalise and Phrase Strings (becomes unverified), Crowdin, Transifex, Lilt, OmegaT |
| `translated` without confirming | Lilt (writing a target always confirms) |
| any status by API | Trados, memoQ, XTM, Smartcat (file round trip only: status travels inside the bilingual file) |
| `locked` | Lokalise (task-level lock only), Transifex, Crowdin (not documented) |

## 3. Work item status to neutral

| Vendor (unit) | Vendor value | Neutral | Lost |
|---|---|---|---|
| Phrase TMS (job part) | `NEW` | `assigned` if a provider is set, else `offered` or `pending` | nothing |
| | `ACCEPTED` | `in_progress` | accepted vs started |
| | `DECLINED` | event `declined`, then `offered` | Phrase keeps DECLINED as a lasting state |
| | `REJECTED` | `completed`, `outcome=returned` | nothing |
| | `DELIVERED` | `delivered` | nothing |
| | `EMAILED` | `assigned`, `subState=phrase:EMAILED` | only in `subState` |
| | `COMPLETED` / `CANCELLED` | `completed` / `cancelled` | nothing |
| Trados (task; Studio `TaskStatus`, Cloud enum UNCONFIRMED) | `Created` / `Assigned` / `Started` | `pending` / `assigned` / `in_progress` | nothing |
| | `Rejected` (assignee declined) | event `declined`, then `offered` | nothing |
| | `Completed` | `completed` (+ `outcome`) | nothing |
| | `Cancelled`, `Cancelling` / `Failed`, `Invalid` | `cancelled` / `failed` | in-flight cancel; Invalid vs Failed |
| memoQ (document x role) | FirstAccept not yet accepted | `offered` (with `acceptBy`) | nothing |
| | `TranslationNotStarted` / `TranslationInProgress` | translate item `assigned` / `in_progress` | nothing |
| | `Review1NotStarted` / `Review1InProgress` | translate item `completed`; review item `assigned` / `in_progress` | nothing |
| | `Review2NotStarted` / `Review2InProgress` | same pattern for the approve item | nothing |
| | `Completed` | all items `completed` | nothing |
| | `Unknown` | `pending`, `subState` | nothing usable |
| Wordbee (job) | `0` Draft / `2` Inactive | `pending` | nothing |
| | `1` NotAssigned / `3` Proposal | `offered` (fixed proposal: `assigned`) | fixed vs open proposal in assignment `mode` |
| | `4` NotStarted / `5` InProgress | `assigned` / `in_progress` | nothing |
| | `6` Completed | `delivered` | nothing |
| | `7` Delivered ("Approved") / `8` Archived ("Closed") | `completed` (`8` with `subState=wordbee:Archived`) | closed vs approved |
| | `9` Rejected ("Proposal declined") | event `declined`, then `offered` or `cancelled` | nothing |
| | `10` Cancelled | `cancelled` | nothing |
| XTM (task) | `PLANNED` | `pending` | nothing |
| | acceptance `WAITING` / `ACCEPTED` / `DECLINED` | `assigned` / `in_progress` / event `declined` | nothing |
| | step `NOT_STARTED` / `IN_PROGRESS` / `FINISHED` | `assigned` / `in_progress` / `completed` | nothing |
| | `FINISHED_BY_AI` | `completed`, actor kind `agent` in provenance | nothing |
| | job `ERROR` / `CANCELLED` / `DELETED` | `failed` / `cancelled` / `cancelled` | deleted vs cancelled |
| Smartcat (document stage) | `notAssigned` | `offered` or `pending` | nothing |
| | `assigned` / `inProgress` / `completed` | `assigned` / `in_progress` / `completed` | nothing |
| | task `created` (other values UNCONFIRMED) | `pending` | unknown |
| Smartling (job; applies to every job, locale and step) | `DRAFT` / `AWAITING_AUTHORIZATION` | `pending` (+ `subState`) | nothing |
| | `IN_PROGRESS` | `in_progress` per step, derived from string counts | no per-step status at the vendor |
| | `COMPLETED` / `CLOSED` | `completed` (+ `subState`) | completed vs closed |
| | `CANCELLED`, `DELETED` | `cancelled` | nothing |
| Phrase Strings (job locale) | job `draft` | `pending` | nothing |
| | `in_progress`, locale not completed | `in_progress` (no accept step) | nothing |
| | locale completed / review completed | translate item / review item `completed` | nothing |
| | `jobs:locale:reopened` | back to `in_progress` | nothing |
| Crowdin (task) | `pending` / `todo` / `in_progress` | `pending` / `assigned` / `in_progress` | nothing |
| | `review` (meaning not documented) | `delivered` (UNCONFIRMED) | unknown |
| | `done` / `closed` | `delivered` / `completed` | nothing |
| Lokalise (task language) | `queued` / `created` / `in progress` | `pending` / `assigned` / `in_progress` | nothing |
| | `completed` (closing cannot be undone) | `completed` | neutral allows reopening; Lokalise cannot |
| Transifex (task) | `INITIALIZING` | `pending` | nothing |
| | `PENDING` | `assigned` or `in_progress` (UNCONFIRMED meaning) | assigned vs started |
| | `FINISHED` / `DELETED` | `completed` / `cancelled` | nothing |
| Weblate | no work unit | synthetic item, always `offered`; `completed` when all units are approved | nothing |
| Lilt (project, document) | `creationStatus` not `COMPLETE` / `FAILED` | `pending` / `failed` | quote states go to `subState` |
| | `workflowStatus` `READY_TO_START` / `IN_PROGRESS` / `DONE` | `assigned` / `in_progress` / `completed` | nothing |
| Matecat | analysis `ANALYZING` / `DONE` / `FAIL` | `pending` / `offered` / `failed` | nothing |
| Language Weaver (request) | `INIT` / `TRANSLATING` / `DONE` / `FAILED` | `pending` / `in_progress` / `completed` / `failed` | nothing |

Project status: `pending` = Smartling `DRAFT`, `AWAITING_AUTHORIZATION`, Lilt creation not complete, XTM
`NOT_STARTED`; `open` = Phrase `NEW`, `ASSIGNED`, Smartcat `created`, `inProgress`, XTM `STARTED`, `IN_PROGRESS`,
`PARTIALLY_FINISHED`, memoQ `Live`, Lilt `active`; `completed` = Phrase `COMPLETED`, XTM `FINISHED`, memoQ
`WrappedUp`, Smartling `COMPLETED`, `CLOSED`, Lilt `delivered`; `cancelled` = Phrase `CANCELLED`, Smartcat
`rejected`, `canceled`, Smartling `CANCELLED`. Vendor decisions on a whole project (Phrase `ACCEPTED_BY_VENDOR`,
XTM `PROJECT_ACCEPTED`) are events, not states. The Phrase project status enum is UNCONFIRMED.

## 4. Origin to `origin.kind`

| Vendor value | `origin.kind` |
|---|---|
| Trados `interactive` | `human` |
| Trados `tm`, `document-match` | `tm` (`matchType` context for `document-match`) |
| Trados `mt`, `nmt`, `amt`, `automatic-translation` | `mt` (`amt` = adaptive, in `detail`) |
| Trados `source` / `not-translated` | `copy` / none |
| Trados `auto-propagated` / `auto-aligned` / `Retrofit` | `propagated` / `aligned` / `aligned` |
| Trados `unknown` | `unknown` |
| Trados `OriginBeforeAdaptation` | `before` |
| Wordbee `1` Human / `2`, `3`, `9` RefMaterial / `4` RuleBased / `5` MachineTranslation / `6`, `7` PreviousVersion / `8` MachineCorrection | `human` / `tm` / `rule` / `mt` / `previous_version` / `mt` (post-processed, in `detail`) |
| Phrase TMS `tm` / `mt` / `nt` | `tm` / `mt` / `human` or none (meaning of `nt` UNCONFIRMED) |
| Crowdin null / `tm`, `global_tm` / engine names / `ai` | `human` / `tm` / `mt` (`detail` = engine) / `llm` |
| Transifex `EDITOR`, `API`, `UPLOAD` / `TM` / `MT:*` / `VENDORS:*` / `TX:PROPAGATED` / `AUTOFETCH`, `TX:AUTOMATED` | `human` / `tm` / `mt` / `human` / `propagated` / `unknown` |
| XLIFF `mtc:match` `tm`, `icm`, `idm` / `mt` / `am` / `tb` | `tm` / `mt` / `rule` / `tm` |
| Weblate suggestion from a named LLM service | `llm` (how accepted MT shows is UNCONFIRMED) |
| XTM `FINISHED_BY_AI` | actor kind `agent` at work-item level |
| Smartling, Lokalise, Phrase Strings, Lilt, Smartcat, Matecat | not recorded: the protocol server must keep the receipt itself |

Trados, Wordbee, Crowdin and Transifex can fill `origin` from their own data; Phrase TMS can fill `origin` and
`actor` from MXLIFF; for every other product the adapter writes and stores receipts, because the vendor does not.
No vendor records the AI model on a segment, except Crowdin's `ai` provider with a prompt id.

## 5. Events: where an adapter gets them

| Neutral type | Vendor sources |
|---|---|
| `work.offered` | Phrase `JOB_ASSIGNED`, Trados `PROJECT.TASK.CREATED`, Crowdin `task.added`, Lokalise `project.task.created`; others by polling the work list |
| `work.status_changed` | Phrase `JOB_STATUS_CHANGED`, Phrase Strings `jobs:locale:complete`, Trados `PROJECT.TASK.COMPLETED` and `.ACCEPTED`, memoQ delivery callback, Wordbee "Document workflow - Finished", XTM `JOB_FINISHED`, Smartcat document status, Smartling `translationJob.completed`, Crowdin `task.statusChanged`, Lokalise `project.task.language.closed`, Transifex `translation_completed` (resource level), Lilt `JOB_DELIVER`; else status polling |
| `source.changed` | Phrase `JOB_UPDATED` (UNCONFIRMED), Phrase Strings `keys:update`, Trados `PROJECT.SOURCE.FILE.UPDATED`, XTM `SOURCE_FILE_UPDATED`, Crowdin `file.updated`, `string.updated`, Lokalise `project.key.modified`; else poll |
| `segments.changed` | Phrase `JOB_TARGET_UPDATED`, Phrase Strings `translations:*`, Crowdin `translation.updated`, Lokalise `project.translation.updated`, Weblate change feed |
| `work.due_changed` | Phrase `JOB_DUE_DATE_CHANGED`, Trados `PROJECT.TASK.UPDATED`, XTM `DUE_DATE_CHANGED`, Crowdin `task.updated`, Lilt `JOB_UPDATE` |
| `comment.created` | Phrase Strings `comments:create`, Smartling `sourceIssue.created`, Crowdin `stringComment.created`, Lokalise `project.key.comment.added`; Weblate changes |
| `qa.completed` | Phrase `JOB_AUTO_LQA_FINISHED`, Crowdin `file.qa.finished`, Smartcat LQA report ready |

No two vendors share a single event name. Vendor signing ranges from none (Crowdin webhooks, memoQ, Smartcat,
Wordbee) to shared secrets (Lokalise `X-Secret`, Phrase TMS token header), HMAC (Smartling, Phrase Strings,
Transifex) and RSA (Trados). A native adapter re-signs every event with the scheme of spec 11.5; a manual client polls instead (spec 15.6).

## 6. Sign-in: how each vendor reaches the scope shape

| Vendor | Native methods | Can a linguist hold a credential? | Path to the neutral scope |
|---|---|---|---|
| Phrase TMS | API token, OAuth 2.0 auth code, token exchange, service account; MCP OAuth with PKCE | yes (`LINGUIST` role) | adapter narrows the user's credential |
| Phrase Strings | Platform token, Basic, OAuth | yes (assigned projects) | adapter narrows |
| Trados Cloud | client credentials (service user) only | no ("later" per vendor) | bridge mints narrow credentials |
| memoQ | WS API super-user (key mechanics UNCONFIRMED); Resources API per-user login | only for TM and termbase lookups | bridge |
| Wordbee | per-user API key to session token | yes, if API enabled | adapter narrows |
| XTM | `XTM-Basic` token; OAuth password, auth code with PKCE, refresh; SAML | internal linguists yes; external UNCONFIRMED | adapter narrows |
| Smartcat | Basic with account id and API key | no | bridge |
| Smartling | token pair to bearer and refresh; MCP OAuth 2.1 | not documented | bridge |
| Crowdin | personal access token (resource-limited), OAuth app; MCP | probably (UNCONFIRMED for contributor roles) | adapter narrows |
| Lokalise | API token, OAuth 2; MCP | token needs admin rights | bridge in practice |
| Transifex | personal token; OAuth 2; MCP | yes (role limits not stated) | adapter narrows |
| Weblate | `wlu_`, `wlp_`, `wls_` tokens | yes | adapter narrows (`wlp_` is already one project) |
| Lilt | API key; MCP OAuth | not documented | bridge |
| Matecat | `x-matecat-key`; job links | yes (links need no account) | adapter; links map to a work-item-scoped key |
| OmegaT | repository credentials | yes (repository access) | package folder only |

No vendor documents device code sign-in (RFC 8628) or a credential limited to one assignment; both exist only where
the protocol server (an implementation or a bridge) provides them. A bridge that holds an admin credential and
mints narrow ones sits in the trust path and must meet spec section 20.
