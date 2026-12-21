# Mapping to TBX and TMX (Localization Exchange and Context Protocol 0.3, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

Status: informative. Terms in a package are TBX-shaped and TM matches are TMX-shaped, so a server can fill them
from TBX and TMX files and a client can write them back out without loss of the fields listed here. TBX version:
ISO 30042:2019 (TBX 3), TBX-Basic dialect. TMX version: 1.4b.

## 1. Terms and TBX

| Protocol (`schema/term.json`) | TBX-Basic |
|---|---|
| `id` | `conceptEntry/@id` |
| `subjectField` | `conceptEntry/descrip[@type="subjectField"]` |
| `definition` | `descrip[@type="definition"]` (concept or language level) |
| `note` | `note` |
| `languages[].language` | `langSec/@xml:lang` |
| `languages[].terms[].text` | `termSec/term` |
| `terms[].partOfSpeech` | `termSec/termNote[@type="partOfSpeech"]` |
| `terms[].status` | `termSec/termNote[@type="administrativeStatus"]`: `preferred` = `preferredTerm-admn-sts`, `admitted` = `admittedTerm-admn-sts`, `deprecated` = `deprecatedTerm-admn-sts`, `superseded` = `supersededTerm-admn-sts` |
| `terms[].note` | `termSec/note` |
| `termbase` | The TBX file's title (`tbxHeader/fileDesc/titleStmt/title`) |
| `terms[].subState` | Vendor statuses with no TBX value, for example `xtm:FORBIDDEN` (mapped to `deprecated`) |
| `doNotTranslate` | No TBX-Basic data category. UNCONFIRMED: a `descrip` or `note` the termbase defines for it; when exporting, a target `langSec` whose term equals the source term carries the same meaning for most tools. |

Rules:

- A `deprecated` term MUST NOT be used in a target (spec 7.4). Clients SHOULD treat `superseded` the same way
  unless the step's instructions say otherwise.
- An entry with `doNotTranslate` keeps its source term unchanged in the target (spec 7.4). A tool's "forbidden"
  translation is a term with status `deprecated`, not a separate flag.
- A server MAY attach the full termbase for the work item as a TBX file in `context.references`; the `terms` list
  then carries only the entries that occur in the package (`termRefs`).

Example: the entry `t12` from `examples/exchange/09-package.json` as TBX-Basic:

```xml
<conceptEntry id="t12">
  <langSec xml:lang="en-US">
    <termSec><term>Save</term><termNote type="partOfSpeech">verb</termNote>
      <termNote type="administrativeStatus">preferredTerm-admn-sts</termNote></termSec>
  </langSec>
  <langSec xml:lang="de-DE">
    <termSec><term>Speichern</term><termNote type="partOfSpeech">verb</termNote>
      <termNote type="administrativeStatus">preferredTerm-admn-sts</termNote></termSec>
    <termSec><term>Sichern</term>
      <termNote type="administrativeStatus">deprecatedTerm-admn-sts</termNote>
      <note>Old UI label, do not use.</note></termSec>
  </langSec>
</conceptEntry>
```

## 2. TM matches and TMX

| Protocol (`schema/tm-match.json`) | TMX 1.4b |
|---|---|
| `source`, `target` | `tu/tuv[@xml:lang]/seg` (inline codes: XLIFF inline elements map to TMX `bpt`/`ept`/`ph`/`it` by pairing; lossy for `mrk`) |
| `sourceLanguage`, `targetLanguage` | `tuv/@xml:lang` |
| `created`, `createdBy` | `tu/@creationdate` (TMX basic format `YYYYMMDDThhmmssZ`), `tu/@creationid` |
| `changed`, `changedBy` | `tu/@changedate`, `tu/@changeid` |
| `usageCount` | `tu/@usagecount` |
| `props` | `tu/prop[@type]` |
| `origin` | `header/@srctool` or the TM name the server knows; `tu/@creationtool` |
| `similarity`, `type` | Not in TMX (computed at lookup time); `type` is `tm` for TMX sources |
| `id` | `tu/@tuid` when present |

## 3. Writing TM back

TM write policy (what is stored, when, whether unedited MT is stored) is server policy and out of scope. A client
never writes to a TM through this protocol; committed targets and their receipts are what a server uses to decide.
