"""Rewrite a long LXCP manual in the compact form (spec section 14.17).

    python tools/compact.py long.json [compact.json]

A starting point for a publisher, not the only compact form: it applies the mechanical shorthands
(defaults.base, defaults.status, defaults.inputs, call strings, step body, error row strings, bare
literals, templates and objects, lookups that read $.item into a member of the same name, unsupported
strings) and leaves let blocks and notes to the author. It refuses to write a result whose expansion
(tools/expand.py) differs from the input, so what it writes always means the same as what it read.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from expand import OPERATOR_KEYS, PLACEHOLDER, _all_steps, canonical, expand  # noqa: E402


def _is_path(s: str) -> bool:
    return s.startswith("$") and not s.startswith("${")


def cexpr(x, member: str | None = None):
    """The shortest compact form of one long expression that expands back to it."""
    if isinstance(x, str):
        return x
    if not isinstance(x, dict):
        return x
    keys = set(x)
    if keys == {"const"}:
        v = x["const"]
        if isinstance(v, str):
            return v if not (v.startswith("$") or "{$" in v or "${" in v) else x
        if v is None or isinstance(v, (bool, int, float)) or isinstance(v, list):
            return v
        return x
    if keys == {"template"}:
        t = x["template"]
        return t if ("{$" in t or "${" in t) and not _is_path(t) else x
    if keys == {"object"}:
        members = x["object"]
        if members and not (members.keys() & OPERATOR_KEYS):
            return {k: cexpr(v, k) for k, v in members.items()}
        return {"object": {k: cexpr(v, k) for k, v in members.items()}}
    out = dict(x)
    for k in ("array", "coalesce", "concat", "hash"):
        if k in x:
            out[k] = [cexpr(v) for v in x[k]]
    for k in ("list", "languageTag", "number"):
        if k in x:
            out[k] = cexpr(x[k])
    if "joinWith" in x:
        out["values"] = cexpr(x["values"])
    if "lookup" in x:
        out["from"] = cexpr(x["from"])
        if out["from"] == "$.item" and member is not None and x.get("field") == member:
            del out["from"], out["field"]
    return out


def _common_base(urls: list[str]) -> str | None:
    """The URL prefix (ending before a '/') that saves the most characters over all calls."""
    best, best_gain = None, 0
    for cand in {u[:i] for u in urls for i in range(len(u)) if u[i] == "/" and "://" in u[:i] and i > u.index("://") + 3
                 and not PLACEHOLDER.search(u[:i])}:
        n = sum(1 for u in urls if u.startswith(cand + "/"))
        gain = n * len(cand) - len(cand) - 20
        if n >= 2 and (gain > best_gain or (gain == best_gain and best is not None and len(cand) > len(best))):
            best, best_gain = cand, gain
    return best


def _trim(values: list) -> list:
    while values and values[-1] is None:
        values.pop()
    return values


def compact(long: dict) -> dict:
    doc = canonical(long)
    steps = [s for _, s in _all_steps(doc)]
    defaults: dict = {}

    base = _common_base([s["call"]["url"] for s in steps])
    if base:
        defaults["base"] = base
    statuses = [tuple(s.get("expect", {}).get("status") or ()) for s in steps]
    if steps and all(statuses):
        common, n = Counter(statuses).most_common(1)[0]
        if n >= 2:
            defaults["status"] = list(common) if len(common) > 1 else common[0]
    uses = Counter()
    for s in steps:
        for name in set(PLACEHOLDER.findall(s["call"]["url"])):
            if name in (s.get("inputs") or {}):
                uses[(name, json.dumps(s["inputs"][name], sort_keys=True))] += 1
    dinputs = {}
    for (name, val), n in sorted(uses.items(), key=lambda kv: -kv[1]):
        if n >= 2 and name not in dinputs:
            dinputs[name] = json.loads(val)
    if dinputs:
        defaults["inputs"] = {k: cexpr(v) for k, v in dinputs.items()}

    for s in steps:
        call = s["call"]
        inputs = s.get("inputs") or {}
        for name in set(PLACEHOLDER.findall(call["url"])):
            if name in dinputs and inputs.get(name) == dinputs[name]:
                del inputs[name]
        if base and call["url"].startswith(base + "/"):
            call["url"] = call["url"][len(base):]
        bf = call.get("body_field")
        if bf and call.get("content_type") == "application/json" and bf in inputs and (bf == "body" or "body" not in inputs):
            s["body"] = cexpr(inputs.pop(call.pop("body_field")))
            del call["content_type"]
        call.pop("call_template_type", None)
        if set(call) == {"http_method", "url"}:
            s["call"] = f"{call['http_method']} {call['url']}"
        if inputs:
            s["inputs"] = {k: cexpr(v) for k, v in inputs.items()}
        else:
            s.pop("inputs", None)
        exp = s.get("expect")
        if exp:
            st = exp.get("status")
            if "status" in defaults and st is not None and (st == defaults["status"] or st == [defaults["status"]]):
                del exp["status"]
            elif st is not None and len(st) == 1:
                exp["status"] = st[0]
            rows = []
            for row in exp.get("errors") or []:
                if set(row) <= {"status", "code"} and isinstance(row["status"], int):
                    rows.append(f"{row['status']} {row['code']}")
                elif "stale" in row:
                    row["stale"]["unit"] = cexpr(row["stale"]["unit"])
                    if "segment" in row["stale"]:
                        row["stale"]["segment"] = cexpr(row["stale"]["segment"])
                    rows.append(row)
                else:
                    rows.append(row)
            if "errors" in exp:
                exp["errors"] = rows
            if not exp:
                del s["expect"]
        out = s.get("output")
        if out:
            if "map" in out:
                out["map"] = {k: cexpr(v, k.split(".")[-1]) for k, v in out["map"].items()}
            if "next" in out:
                out["next"] = cexpr(out["next"])
            for k, v in list((out.get("context") or {}).items()):
                out["context"][k] = cexpr(v)
            for j in (out.get("joins") or {}).values():
                j["equals"] = cexpr(j["equals"])
        order = ["id", "if", "forEach", "inputs", "call", "body", "expect", "output"]
        new = {k: s[k] for k in order if k in s} | {k: v for k, v in s.items() if k not in order}
        s.clear()
        s.update(new)

    for name, m in (doc.get("maps") or {}).items():
        doc["maps"][name] = {k: cexpr(v, k.split(".")[-1]) for k, v in m.items()}
    for name, table in (doc.get("statusTables") or {}).items():
        keys = {tuple(r["when"]) for r in table["rows"]}
        if len(table["rows"]) >= 2 and len(keys) == 1 and len(next(iter(keys))) == 1:
            on = next(iter(keys))[0]
            for r in table["rows"]:
                r["when"] = r["when"][on]
            table = {"kind": table["kind"], "on": on} | {k: v for k, v in table.items() if k != "kind"}
            columns = []
            for r in table["rows"]:
                columns += [c for c in r["set"] if c not in columns]
            if columns:
                plain = [r for r in table["rows"] if set(r) == {"when", "set"}]
                if len(plain) >= 2:
                    table["columns"] = columns
                    table["rows"] = [[r["when"]] + _trim([r["set"].get(c) for c in columns]) if set(r) == {"when", "set"} else r
                                     for r in table["rows"]]
            doc["statusTables"][name] = table
    if "key" in (doc.get("customer") or {}):
        doc["customer"]["key"] = cexpr(doc["customer"]["key"])
    for entry in doc.get("signIn") or []:
        te = entry.get("tokenExchange")
        if te:
            for k in ("accessToken", "expiresIn"):
                if k in te:
                    te[k] = cexpr(te[k])
    for name, op in (doc.get("operations") or {}).items():
        if op.get("unsupported") and set(op) == {"unsupported", "reason", "clientAction"}:
            doc["operations"][name] = f"{op['clientAction']}: {op['reason']}"
            continue
        for w in ((op.get("fileRoundTrip") or {}).get("edit") or {}).get("writes") or []:
            w["set"] = {k: cexpr(v, k) for k, v in w["set"].items()}

    if defaults:
        keys = list(doc)
        at = keys.index("hosts") + 1 if "hosts" in keys else len(keys)
        doc = {k: doc[k] for k in keys[:at]} | {"defaults": defaults} | {k: doc[k] for k in keys[at:]}
    if canonical(expand(doc)) != canonical(long):
        raise SystemExit("internal error: the compact form does not expand to the input")
    return doc


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    long = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    if expand(long) != long:
        raise SystemExit(f"{argv[0]} is already compact; expand it first")
    text = json.dumps(compact(long), indent=2, ensure_ascii=False) + "\n"
    if len(argv) > 1:
        Path(argv[1]).write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
