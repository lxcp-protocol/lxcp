# Extension prefix registry (Localization Exchange and Context Protocol 0.2, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders (see README.md).

Prefixes mark vendor- or implementation-specific values (spec section 17). Short prefixes are assigned here, first
come, first served, by pull request. Reverse-DNS prefixes (`com.example.tool`) need no entry.

Rules: lowercase letters, digits, dots and hyphens; 2 to 63 characters; starts with a letter. A prefix names who
defines its values; it does not grant any right in a trademark.

## Reserved

| Prefix or name | Status | Use |
|---|---|---|
| `lxcp` and every prefix starting with `lxcp` | reserved | Official extensions and metadata categories of this protocol (for example `lxcp:reason` notes). |
| `lxcp-memory` | reserved, not defined | A future optional extension for session summaries and learned patterns. Not defined yet; must not be used until defined. |
| `xlf`, `xlf12` | reserved | XLIFF 2 reserves `xlf` in `subState`; `xlf12` carries XLIFF 1.2 values when reading 1.2 files. |

## Held provisionally for vendor mappings

Held so that adapters written from `mappings/vendors.md` agree on spelling. Each is released to the vendor (or an
adapter author the vendor names) on request.

`phrase`, `phrasestrings`, `trados`, `memoq`, `wordbee`, `xtm`, `smartcat`, `smartling`, `crowdin`, `lokalise`,
`transifex`, `weblate`, `lilt`, `matecat`, `omegat`, `okapi`

## Assigned

| Prefix | Holder | Contact | Date |
|---|---|---|---|
| (none yet) | | | |
