# Package folder binding: level 0 (Localization Exchange and Context Protocol 0.4, draft)

> **NAME note.** "Localization Exchange and Context Protocol" and `lxcp` are placeholders. The manifest file names
> `lxcp-manifest.json` and `lxcp-result.json` change with a rename (see README.md).

Status: normative for level 0. This is the cheapest way to adopt the protocol: a tool with no API (a desktop CAT
tool, a watched folder, a script, an email attachment) exchanges work as a folder of files with the same objects
as the HTTP binding. A worked example is in `examples/package-folder/wi_456/`.

## 1. Layout

```
<package folder>/                 any name; the work item id is a good choice
  lxcp-manifest.json               REQUIRED, written last by the producer
  work.json                       REQUIRED: the work item (schema/work-item.json)
  units.jsonl                     REQUIRED: one unit per line (schema/unit.json), in document order
  context.json                    OPTIONAL: terms, style, notes, comments, references (schema/context.json)
  files/                          OPTIONAL: the bilingual file(s), for example XLIFF 2.2
  reference/                      OPTIONAL: reference files
  result/                         written by the worker, never by the producer
    lxcp-result.json               REQUIRED in a result, written last by the worker
    deliveries.jsonl              delivery entries, one per line (schema/delivery-request.json#/$defs/entry)
    files/                        OPTIONAL: returned bilingual file(s)
    receipts.jsonl                OPTIONAL: receipts the worker's tool recorded (schema/receipt.json)
```

JSON files are UTF-8 without a byte order mark. JSONL files have one JSON object per line, LF line ends.

## 2. Package manifest

`lxcp-manifest.json` (schema `schema/package-manifest.json`):

| Member | Rule |
|---|---|
| `version` | Protocol version, `"0.3"`. |
| `kind` | `"package"`. |
| `id` | Package id, unique per producer. |
| `created` | Time. |
| `producer` | Tool name and version. |
| `server` | The `api` URL the package came from, if any. |
| `workItem` | The work item id. |
| `contents` | Every file in the package except the manifest: `path` (relative, forward slashes), `role` (`work-item`, `context`, `units`, `file`, `reference`), `mediaType`, `sha256`, `bytes`. |
| `returnInstructions` | One plain sentence for a person about where the result goes. |

## 3. Result manifest

`result/lxcp-result.json` (schema `schema/result-manifest.json`):

| Member | Rule |
|---|---|
| `version`, `kind` (`"result"`), `created` | As above. |
| `package` | The package id it answers. |
| `packageManifestSha256` | SHA-256 of the `lxcp-manifest.json` bytes the worker received. Binds the result to that exact package. |
| `mode` | `propose` or `commit`, as in an HTTP delivery. |
| `submitted` | `true` when the worker says the work item is done (same as submit). |
| `actor` | Who did the work, as declared by the worker's tool. |
| `contents` | Files in `result/`, with roles `deliveries`, `returned-file`, `receipts`, and their hashes. |
| `note` | Optional note to the project manager. |

## 4. Rules

Producer:

1. Write every file first, then `lxcp-manifest.json` last (write to a temporary name in the same folder, then
   rename), so that a folder with a manifest is complete.
2. List every file with its hash and size. Never put a credential in any file.
3. Record each segment's `revision` in `units.jsonl` and, if a bilingual file is included, inside it.

Worker:

4. Check every hash and size before use. Refuse paths containing `..`, absolute paths, and links that leave the
   folder.
5. Never change package files. Write only inside `result/`.
6. Every delivery entry carries `expectedRevision` (the revision from `units.jsonl`) and `reason`.
7. Write `result/lxcp-result.json` last, the same way as the producer's manifest.

Importer (the server or tool that reads the result back):

8. Check `packageManifestSha256` against the package it issued, and every hash in the result manifest.
9. Apply `deliveries.jsonl` with the same rules as an HTTP delivery: permission for the `mode`, stale check per
   entry, all or nothing, locked and excluded segments refused, and a receipt per change. A stale result is
   refused as a whole and the importer tells the person which segments changed (for example in a
   `result.why.txt` file beside the folder, or in its own interface).
10. Import each result at most once (the package id and the result manifest hash act as the idempotency key).
11. Actor: a folder carries no credential. The importer records the actor as the person or tool that imported it
    (for example the watched folder's owner) and keeps the declared `actor` from the result manifest as declared,
    not verified.

## 5. Zipped form

A package or a package with its result MAY travel as one ZIP file with the extension `.lxcp.zip`, holding the
folder's contents at the root of the archive. Readers apply rule 4 to every archive entry and SHOULD limit the
total uncompressed size and the number of entries.

## 6. Relation to the other bindings

- `lxcp pull` writes this layout; `lxcp deliver --from DIR` reads `result/deliveries.jsonl` (see `cli.md`).
- A level 0 server (a watched folder) can sit in front of a native level 2 server: it turns HTTP packages into folders
  and results back into deliveries, with no change to either side.
- Events and open links do not exist at level 0.
- Unchanged since 0.1 apart from the version string. A manual client can write this layout too (`lxcp pull` through a
  manual), so a desktop tool with no network can work on content from any tool that has a manual.
