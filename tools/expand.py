"""Expand a compact LXCP manual into the long form (spec section 14.17).

    python tools/expand.py manual.json [out.json]

The long form is what every other rule of the spec (and schema/manual.json) describes. Expansion is
deterministic and needs no network and no tool: the same compact manual always gives the same long
manual, and a long manual expands to itself. A client expands a manual once, after it has read and
pinned the bytes (spec 14.2, 15.7), and then runs the long form.

Python standard library only, so a client can copy this file as it is.
"""
from __future__ import annotations

import copy
import json
import re
import sys

OPERATOR_KEYS = {"const", "template", "object", "array", "list", "lookup", "all", "coalesce", "concat", "hash",
                 "languageTag", "number", "joinWith"}
LIST_OPERANDS = {"array", "coalesce", "concat", "hash"}
ONE_OPERAND = {"list", "languageTag", "number"}
CLIENT_ACTIONS = ("skip", "refuse", "ask_person")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
DEFAULT_KEYS = {"base", "status", "inputs"}
NAME = r"[A-Za-z][A-Za-z0-9_]*"
LET_EXACT = re.compile(rf"^\$({NAME})$")
LET_PREFIX = re.compile(rf"\$({NAME})(?=[.\[])")
CALL_STRING = re.compile(r"^(GET|POST|PUT|PATCH|DELETE) (\S+)$")
ERROR_STRING = re.compile(r"^([3-5][0-9][0-9]) ([A-Za-z][A-Za-z0-9_:.-]*)$")
UNSUPPORTED_STRING = re.compile(r"^(skip|refuse|ask_person): (.+)$", re.S)
PLACEHOLDER = re.compile(r"(?<!\$)\{([A-Za-z][A-Za-z0-9_]*)\}")
PROSE = "notes"


class CompactError(ValueError):
    """The compact manual cannot be expanded (an undefined let, a bad shorthand, a clash)."""


# ------------------------------------------------------------------------------------------------- let
def _lets(raw) -> dict:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise CompactError("let must be an object")
    for name in raw:
        if not re.fullmatch(NAME, name):
            raise CompactError(f"let name {name!r} must match {NAME}")
    for name in raw:  # every value must resolve, even one nobody uses: a cycle or unknown name is an error
        _subst(raw[name], raw, (name,))
    return raw


def _subst(node, lets: dict, stack: tuple = ()):
    """Replace let references: a string that is exactly $name becomes a copy of the let's value (spliced
    into a list when the value is a list and the reference is a list element); $name followed by '.' or
    '[' inside any string or member name is replaced by the let's string value. Never inside const or
    notes."""
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            m = LET_EXACT.match(k)
            k2 = _value(m.group(1), lets, stack) if m else _text(k, lets, stack)
            if not isinstance(k2, str):
                raise CompactError(f"{k} is used as a member name but its value is not a string")
            if k in ("const", PROSE):
                out[k2] = copy.deepcopy(v)
            else:
                out[k2] = _subst(v, lets, stack)
        return out
    if isinstance(node, list):
        out = []
        for v in node:
            m = LET_EXACT.match(v) if isinstance(v, str) else None
            if m and isinstance(lets.get(m.group(1)), list):
                out.extend(_subst(_value(m.group(1), lets, stack), lets, stack + (m.group(1),)))
            else:
                out.append(_subst(v, lets, stack))
        return out
    if isinstance(node, str):
        m = LET_EXACT.match(node)
        if m:
            return _subst(_value(m.group(1), lets, stack), lets, stack + (m.group(1),))
        return _text(node, lets, stack)
    return node


def _value(name: str, lets: dict, stack: tuple):
    if name not in lets:
        raise CompactError(f"${name} names no let")
    if name in stack:
        raise CompactError(f"let {name} refers to itself ({' -> '.join(stack + (name,))})")
    return copy.deepcopy(lets[name])


def _text(s: str, lets: dict, stack: tuple) -> str:
    def repl(m):
        name = m.group(1)
        val = _value(name, lets, stack)
        if not isinstance(val, str):
            raise CompactError(f"${name} is used inside a string but its value is not a string")
        return _text(val, lets, stack + (name,))

    return LET_PREFIX.sub(repl, s)


# ------------------------------------------------------------------------------------------- expressions
def expr(x, member: str | None = None):
    """One value expression (spec 14.6) from its compact form."""
    if isinstance(x, str):
        if x.startswith("$") and not x.startswith("${"):
            return x
        if "{$" in x or "${" in x:
            return {"template": x}
        return {"const": x}
    if x is None or isinstance(x, (bool, int, float)):
        return {"const": x}
    if isinstance(x, list):
        return {"const": x}
    if not isinstance(x, dict):
        raise CompactError(f"not a value expression: {x!r}")
    if not (x.keys() & OPERATOR_KEYS):
        return {"object": {k: expr(v, k) for k, v in x.items()}}
    out = dict(x)
    if "object" in x:
        out["object"] = {k: expr(v, k) for k, v in x["object"].items()}
    for k in LIST_OPERANDS & x.keys():
        out[k] = [expr(v) for v in x[k]]
    for k in ONE_OPERAND & x.keys():
        out[k] = expr(x[k])
    if "joinWith" in x:
        out["values"] = expr(x["values"])
    if "lookup" in x:
        if "from" in x:
            out["from"] = expr(x["from"])
        else:
            out["from"] = "$.item"
            if "field" not in x:
                if member is None:
                    raise CompactError(f"lookup {x['lookup']!r} without from and field must be the value of a named member")
                out["field"] = member
    return out


def _field_map(m: dict) -> dict:
    return {path: expr(v, path.split(".")[-1]) for path, v in m.items()}


def _output(out: dict) -> None:
    if "map" in out:
        out["map"] = _field_map(out["map"])
    if "next" in out:
        out["next"] = expr(out["next"])
    for name, v in list((out.get("context") or {}).items()):
        out["context"][name] = expr(v)
    for j in (out.get("joins") or {}).values():
        j["equals"] = expr(j["equals"])


# ------------------------------------------------------------------------------------------------- steps
def _step(step: dict, defaults: dict, where: str) -> None:
    call = step.get("call")
    if isinstance(call, str):
        m = CALL_STRING.match(call)
        if not m:
            raise CompactError(f"{where}: call {call!r} is not 'METHOD url'")
        call = {"call_template_type": "http", "http_method": m.group(1), "url": m.group(2)}
    elif isinstance(call, dict):
        call = dict(call)
        call.setdefault("call_template_type", "http")
        call = {"call_template_type": call.pop("call_template_type"), **call}
    else:
        raise CompactError(f"{where}: step has no call")
    if call["url"].startswith("/"):
        if "base" not in defaults:
            raise CompactError(f"{where}: url {call['url']} is relative but defaults has no base")
        call["url"] = defaults["base"] + call["url"]
    inputs = dict(step.get("inputs") or {})
    if "body" in step:
        if "body" in inputs:
            raise CompactError(f"{where}: step has both body and an input named body")
        if call.get("body_field", "body") != "body":
            raise CompactError(f"{where}: step has body but its call names body_field {call['body_field']!r}")
        inputs["body"] = step.pop("body")
        call["body_field"] = "body"
        call.setdefault("content_type", "application/json")
    for name in PLACEHOLDER.findall(call["url"]):
        if name not in inputs and name in (defaults.get("inputs") or {}):
            inputs[name] = copy.deepcopy(defaults["inputs"][name])
    if inputs:
        step["inputs"] = {k: expr(v) for k, v in inputs.items()}
    step["call"] = call
    exp = step.get("expect")
    if exp is not None or "status" in defaults:
        exp = dict(exp or {})
        if "status" not in exp and "status" in defaults:
            exp["status"] = copy.deepcopy(defaults["status"])
        if isinstance(exp.get("status"), int):
            exp["status"] = [exp["status"]]
        rows = []
        for row in exp.get("errors") or []:
            if isinstance(row, str):
                m = ERROR_STRING.match(row)
                if not m:
                    raise CompactError(f"{where}: error row {row!r} is not 'STATUS code'")
                row = {"status": int(m.group(1)), "code": m.group(2)}
            elif "stale" in row:
                row = dict(row)
                row["stale"] = dict(row["stale"])
                row["stale"]["unit"] = expr(row["stale"]["unit"])
                if "segment" in row["stale"]:
                    row["stale"]["segment"] = expr(row["stale"]["segment"])
            rows.append(row)
        if "errors" in exp:
            exp["errors"] = rows
        step["expect"] = {k: exp[k] for k in ("status", "errors") if k in exp} | {k: v for k, v in exp.items() if k not in ("status", "errors")}
    if "output" in step:
        _output(step["output"])
    order = ["id", "if", "forEach", "inputs", "call", "expect", "output"]
    rest = {k: v for k, v in step.items() if k not in order}
    new = {k: step[k] for k in order if k in step} | rest
    step.clear()
    step.update(new)


def _all_steps(doc: dict):
    for i, s in enumerate((doc.get("session") or {}).get("steps", [])):
        yield f"session/steps/{i}", s
    for i, entry in enumerate(doc.get("signIn") or []):
        for j, s in enumerate((entry.get("tokenExchange") or {}).get("steps", [])):
            yield f"signIn/{i}/tokenExchange/steps/{j}", s
    for name, op in (doc.get("operations") or {}).items():
        if not isinstance(op, dict):
            continue
        for j, s in enumerate(op.get("steps") or []):
            yield f"operations/{name}/steps/{j}", s
        frt = op.get("fileRoundTrip") or {}
        for part in ("download", "upload"):
            for j, s in enumerate(frt.get(part) or []):
                yield f"operations/{name}/fileRoundTrip/{part}/{j}", s


# ---------------------------------------------------------------------------------------------- manual
def expand(manual: dict) -> dict:
    """The long form of a manual. A long manual comes back equal to itself."""
    doc = copy.deepcopy(manual)
    lets = _lets(doc.pop("let", None))
    defaults = doc.pop("defaults", None) or {}
    if not isinstance(defaults, dict) or set(defaults) - DEFAULT_KEYS:
        raise CompactError(f"defaults may hold only {sorted(DEFAULT_KEYS)}")
    doc = _subst(doc, lets)
    defaults = _subst(defaults, lets)
    if isinstance(defaults.get("status"), int):
        defaults["status"] = [defaults["status"]]
    for name, op in list((doc.get("operations") or {}).items()):
        if isinstance(op, str):
            m = UNSUPPORTED_STRING.match(op)
            if not m:
                raise CompactError(f"operations/{name}: {op[:40]!r} is not 'clientAction: reason'")
            doc["operations"][name] = {"unsupported": True, "reason": m.group(2), "clientAction": m.group(1)}
    for where, step in _all_steps(doc):
        _step(step, defaults, where)
    for name, m in (doc.get("maps") or {}).items():
        doc["maps"][name] = _field_map(m)
    for name, table in (doc.get("statusTables") or {}).items():
        columns = table.pop("columns", None)
        rows = []
        for row in table.get("rows") or []:
            if isinstance(row, list):
                if not (isinstance(columns, list) and row and len(row) - 1 <= len(columns)):
                    raise CompactError(f"statusTables/{name}: a list row needs columns and at most one value per column")
                row = {"when": row[0], "set": {c: v for c, v in zip(columns, row[1:]) if v is not None}}
            rows.append(row)
        if "rows" in table:
            table["rows"] = rows
        on = table.pop("on", None)
        if on is None:
            continue
        if not (isinstance(on, str) and on.startswith("$.")):
            raise CompactError(f"statusTables/{name}: on must be a query")
        for row in table["rows"]:
            w = row["when"]
            if not (isinstance(w, dict) and any(k.startswith("$") for k in w)):
                row["when"] = {on: w}
    if "key" in (doc.get("customer") or {}):
        doc["customer"]["key"] = expr(doc["customer"]["key"])
    for entry in doc.get("signIn") or []:
        te = entry.get("tokenExchange")
        if te:
            for k in ("accessToken", "expiresIn"):
                if k in te:
                    te[k] = expr(te[k])
    for op in (doc.get("operations") or {}).values():
        for w in ((op.get("fileRoundTrip") or {}).get("edit") or {}).get("writes") or []:
            w["set"] = {k: expr(v, k) for k, v in w["set"].items()}
    return doc


# Spec 14.13: the default mapping of a native status no expect.errors row matches.
DEFAULT_CODES = {400: "invalid", 401: "unauthenticated", 403: "forbidden", 404: "not_found", 409: "wrong_status",
                 413: "too_large", 422: "invalid", 429: "rate_limited"}


def default_code(status: int) -> str | None:
    if 500 <= status <= 599:
        return "unavailable"
    if 400 <= status <= 499:
        return DEFAULT_CODES.get(status, "invalid")
    return None


def _statuses(row: dict) -> set:
    return set(row["status"]) if isinstance(row["status"], list) else {row["status"]}


def canonical(manual: dict) -> dict:
    """A long manual reduced to what it means, for comparing two manuals. Two changes, neither of which
    alters what a client does:
    - each step's body input is renamed to body (the name of the input that carries the body is never
      sent; the compact body member always uses the name body);
    - an expect.errors row is dropped when it only repeats the default mapping of spec 14.13 (one status,
      the default code, no when, stale or retryable) and no later row of the step names that status;
      an empty errors list and an empty expect are dropped too."""
    doc = copy.deepcopy(manual)
    for _, step in _all_steps(doc):
        call = step.get("call") or {}
        bf = call.get("body_field") if isinstance(call, dict) else None
        if bf and bf != "body" and "body" not in (step.get("inputs") or {}):
            inputs = step["inputs"]
            step["inputs"] = {("body" if k == bf else k): v for k, v in inputs.items()}
            call["body_field"] = "body"
        exp = step.get("expect")
        if not isinstance(exp, dict):
            continue
        rows = exp.get("errors")
        if isinstance(rows, list):
            kept = []
            for i, row in enumerate(rows):
                later = set().union(*(_statuses(r) for r in rows[i + 1:])) if rows[i + 1:] else set()
                plain = set(row) - {"notes"} == {"status", "code"} and isinstance(row["status"], int)
                if plain and row["code"] == default_code(row["status"]) and row["status"] not in later:
                    continue
                kept.append(row)
            if kept:
                exp["errors"] = kept
            else:
                del exp["errors"]
        if not exp:
            del step["expect"]
    return doc


def is_compact(manual: dict) -> bool:
    """True when the manual uses any compact construct (it differs from its own expansion)."""
    return expand(manual) != manual


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        long = expand(json.load(f))
    text = json.dumps(long, indent=2, ensure_ascii=False) + "\n"
    if len(argv) > 1:
        with open(argv[1], "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
