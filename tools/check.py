"""Checks for the Localization Exchange and Context Protocol draft package.

NAME: 'Localization Exchange and Context Protocol' and 'lxcp' are placeholders (see README.md).

Run from anywhere:  python tools/check.py
Needs: PyYAML, jsonschema (4.18 or newer, with referencing).

What it checks:
  1. Every file in schema/ is a valid JSON Schema 2020-12 document and every $ref resolves.
  2. Every example request and response body validates against its schema, normally and in strict mode
     (strict mode forbids members the schema does not name, to catch typos in examples).
  3. The level 0 package folder example: manifests validate, every listed file exists with the stated
     sha256 and size, every JSONL line validates.
  4. The discovery card example is at most 8192 bytes.
  5. The OpenAPI file parses, says 3.1.x, has unique operationIds, every operation has responses, and
     every $ref (internal or to schema/) resolves.
  6. The Arazzo file parses and names only operationIds that exist in the OpenAPI file.
  7. No em dash anywhere, and no product or company names of the authors outside the implementations table.
  8. Every LXCP manual in examples/manuals/ validates against schema/manual.json (normally and strict) and is
     consistent: every core operation is mapped or explicitly unsupported; the required ones are mapped;
     status tables map to valid LXCP values; every lookup, shared map, join, step reference, URL placeholder,
     ${VARIABLE} and JSONPath root resolves; every call goes to a declared host; the capabilities agree with
     the operations. Since 0.3 also: the session block ($.session), $.client, $.loop and $.expand references,
     typed variables and where each variable form may appear, the customer key's context, expect.errors rows,
     staleCheck covers, output context (getPackage only), plain http for loopback hosts only, and
     verification.proven. Since the 0.3 revision also: header inputs (hyphenated input names are listed in
     header_fields and never used in the URL or as the body), header names that repeat or clash with headers,
     the credential's header or reserved headers, and proposalStatus and actorKind tables (an actorKind default
     is agent). Since 0.4: every manual is first expanded from the compact form (spec 14.17, tools/expand.py);
     the expansion must be a fixed point of the expander, and the checks above run on the expansion.
"""
from __future__ import annotations

import copy
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

sys.path.insert(0, str(Path(__file__).resolve().parent))
from expand import CompactError, expand  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
BASE = "https://lxcp.org/schema/0.4/"
FAILS: list[str] = []


def fail(msg: str) -> None:
    FAILS.append(msg)
    print("FAIL", msg)


def load_schemas(strict: bool) -> dict[str, dict]:
    out = {}
    for p in sorted(SCHEMA_DIR.glob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        if strict:
            doc = make_strict(copy.deepcopy(doc))
        out[p.name] = doc
    return out


def make_strict(node):
    """Add additionalProperties false to object schemas reached through properties, items and $defs.
    Does not descend into if/then/else/allOf/anyOf, so conditional schemas keep working."""
    if not isinstance(node, dict):
        return node
    if "properties" in node and "additionalProperties" not in node and node.get("type") == "object":
        node["additionalProperties"] = False
    for key in ("properties", "$defs"):
        if isinstance(node.get(key), dict):
            for k, v in node[key].items():
                if key == "properties" and k in ("ext", "data", "props", "originalData"):
                    continue
                node[key][k] = make_strict(v)
    if isinstance(node.get("items"), dict):
        node["items"] = make_strict(node["items"])
    return node


def registry_for(schemas: dict[str, dict]) -> Registry:
    resources = [(BASE + name, Resource(contents=doc, specification=DRAFT202012)) for name, doc in schemas.items()]
    return Registry().with_resources(resources)


def walk_refs(node, base: str, resolver, where: str):
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str):
            try:
                resolver.lookup(ref)
            except Exception as exc:  # noqa: BLE001
                fail(f"{where}: $ref {ref} does not resolve ({exc.__class__.__name__})")
        for v in node.values():
            walk_refs(v, base, resolver, where)
    elif isinstance(node, list):
        for v in node:
            walk_refs(v, base, resolver, where)


def check_schemas() -> tuple[Registry, Registry]:
    schemas = load_schemas(strict=False)
    reg = registry_for(schemas)
    for name, doc in schemas.items():
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:  # noqa: BLE001
            fail(f"schema/{name}: not a valid 2020-12 schema: {exc}")
        if doc.get("$id") != BASE + name:
            fail(f"schema/{name}: $id should be {BASE + name}")
        resolver = reg.resolver(base_uri=BASE + name)
        walk_refs(doc, BASE + name, resolver, f"schema/{name}")
    print(f"ok   {len(schemas)} schemas parsed and checked")
    return reg, registry_for(load_schemas(strict=True))


def validate(instance, ref: str, reg: Registry, where: str) -> None:
    validator = Draft202012Validator({"$ref": BASE + ref}, registry=reg, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    for e in errors[:5]:
        fail(f"{where}: {'/'.join(str(x) for x in e.absolute_path)}: {e.message[:200]}")


def check_examples(reg: Registry, strict: Registry) -> None:
    n = 0
    for p in sorted((ROOT / "examples" / "exchange").glob("*.json")):
        ex = json.loads(p.read_text(encoding="utf-8"))
        for side in ("request", "response"):
            ref = (ex.get("schemas") or {}).get(side)
            body = (ex.get(side) or {}).get("body")
            if ref and body is not None:
                validate(body, ref, reg, f"{p.name} {side}")
                validate(body, ref, strict, f"{p.name} {side} (strict)")
                n += 1
            elif body is not None and side == "response" and not ref:
                fail(f"{p.name}: response body without a schema name")
        if p.name.startswith("01-"):
            raw = json.dumps(ex["response"]["body"], separators=(",", ":")).encode("utf-8")
            if len(raw) > 8192:
                fail(f"card example is {len(raw)} bytes, over 8192")
            else:
                print(f"ok   card example is {len(raw)} bytes (limit 8192)")
    print(f"ok   {n} example bodies validated")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_contents(folder: Path, contents: list, where: str) -> None:
    for item in contents:
        rel = item["path"]
        if ".." in rel.split("/"):
            fail(f"{where}: path {rel} contains ..")
            continue
        f = folder / rel
        if not f.is_file():
            fail(f"{where}: listed file {rel} is missing")
            continue
        if sha(f) != item["sha256"]:
            fail(f"{where}: sha256 of {rel} is {sha(f)}, manifest says {item['sha256']}")
        if f.stat().st_size != item["bytes"]:
            fail(f"{where}: size of {rel} is {f.stat().st_size}, manifest says {item['bytes']}")


def check_package_folder(reg: Registry, strict: Registry) -> None:
    root = ROOT / "examples" / "package-folder"
    for folder in sorted(x for x in root.iterdir() if x.is_dir()):
        man_path = folder / "lxcp-manifest.json"
        man = json.loads(man_path.read_text(encoding="utf-8"))
        validate(man, "package-manifest.json", strict, f"{folder.name}/lxcp-manifest.json")
        check_contents(folder, man["contents"], f"{folder.name}/lxcp-manifest.json")
        roles = {c["role"]: c["path"] for c in man["contents"]}
        validate(json.loads((folder / roles["work-item"]).read_text(encoding="utf-8")), "work-item.json", strict, "work.json")
        if "context" in roles:
            validate(json.loads((folder / roles["context"]).read_text(encoding="utf-8")), "context.json", strict, "context.json")
        for i, line in enumerate((folder / roles["units"]).read_text(encoding="utf-8").splitlines()):
            if line.strip():
                validate(json.loads(line), "unit.json", strict, f"units.jsonl line {i + 1}")
        res_path = folder / "result" / "lxcp-result.json"
        if res_path.is_file():
            res = json.loads(res_path.read_text(encoding="utf-8"))
            validate(res, "result-manifest.json", strict, "result/lxcp-result.json")
            if res["packageManifestSha256"] != sha(man_path):
                fail("result/lxcp-result.json: packageManifestSha256 does not match lxcp-manifest.json")
            check_contents(folder / "result", res["contents"], "result/lxcp-result.json")
            for c in res["contents"]:
                if c["role"] == "deliveries":
                    for i, line in enumerate((folder / "result" / c["path"]).read_text(encoding="utf-8").splitlines()):
                        if line.strip():
                            validate(json.loads(line), "delivery-request.json#/$defs/entry", strict, f"deliveries line {i + 1}")
                if c["role"] == "receipts":
                    for i, line in enumerate((folder / "result" / c["path"]).read_text(encoding="utf-8").splitlines()):
                        if line.strip():
                            validate(json.loads(line), "receipt.json", strict, f"receipts line {i + 1}")
        print(f"ok   package folder {folder.name} checked")


def resolve_pointer(doc, pointer: str):
    node = doc
    for part in [p for p in pointer.lstrip("/").split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[part]
    return node


def check_openapi() -> set[str]:
    path = ROOT / "openapi" / "lxcp-0.4.openapi.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not str(doc.get("openapi", "")).startswith("3.1"):
        fail("openapi: version is not 3.1.x")
    for key in ("info", "paths", "components"):
        if key not in doc:
            fail(f"openapi: missing {key}")
    ops: set[str] = set()
    for p, item in doc["paths"].items():
        for method, op in item.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            oid = op.get("operationId")
            if not oid:
                fail(f"openapi: {method.upper()} {p} has no operationId")
            elif oid in ops:
                fail(f"openapi: duplicate operationId {oid}")
            ops.add(oid)
            if not op.get("responses"):
                fail(f"openapi: {oid} has no responses")

    def walk(node, where):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                target, _, frag = ref.partition("#")
                try:
                    if target:
                        file = (path.parent / target).resolve()
                        tdoc = json.loads(file.read_text(encoding="utf-8")) if file.suffix == ".json" else yaml.safe_load(file.read_text(encoding="utf-8"))
                    else:
                        tdoc = doc
                    resolve_pointer(tdoc, frag)
                except Exception as exc:  # noqa: BLE001
                    fail(f"openapi: $ref {ref} at {where} does not resolve ({exc.__class__.__name__})")
            for k, v in node.items():
                walk(v, f"{where}/{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{where}/{i}")

    walk(doc, "")
    print(f"ok   openapi parsed: {len(ops)} operations")
    return ops


def check_arazzo(ops: set[str]) -> None:
    path = ROOT / "openapi" / "lxcp-0.4.arazzo.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not str(doc.get("arazzo", "")).startswith("1.0"):
        fail("arazzo: version is not 1.0.x")
    n = 0
    for wf in doc.get("workflows", []):
        ids = set()
        for step in wf.get("steps", []):
            sid = step.get("stepId")
            if sid in ids:
                fail(f"arazzo: duplicate stepId {sid}")
            ids.add(sid)
            oid = step.get("operationId")
            if oid:
                name = oid.split(".")[-1]
                if name not in ops:
                    fail(f"arazzo: step {sid} names unknown operation {oid}")
            n += 1
    print(f"ok   arazzo parsed: {n} steps")


def check_text() -> None:
    banned = ["localization os", "locos", "patois", "loc-tms", "loc studio"]
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix not in (".md", ".json", ".yaml", ".jsonl", ".py", ".xlf", ".txt"):
            continue
        text = p.read_text(encoding="utf-8")
        if chr(0x2014) in text:
            fail(f"{p.relative_to(ROOT)}: contains an em dash")
        if p.name == "check.py":
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            for word in banned:
                if word in low and not (p.name == "README.md" and p.parent == ROOT and line.startswith("|")):
                    fail(f"{p.relative_to(ROOT)}:{line_no}: names '{word}' outside the implementations table")
    print("ok   text checks done")


def check_webhook_vector() -> None:
    import base64
    import hmac

    ex = json.loads((ROOT / "examples" / "exchange" / "18-webhook-push.json").read_text(encoding="utf-8"))
    h = ex["request"]["headers"]
    raw = ex["request"]["rawBody"]
    if json.loads(raw) != ex["request"]["body"]:
        fail("webhook example: rawBody and body differ")
    key = base64.b64decode(ex["testVector"]["secret"].removeprefix("whsec_"))
    msg = f"{h['webhook-id']}.{h['webhook-timestamp']}.{raw}".encode("utf-8")
    want = "v1," + base64.b64encode(hmac.new(key, msg, hashlib.sha256).digest()).decode()
    if not hmac.compare_digest(want, h["webhook-signature"]):
        fail("webhook example: signature does not verify")
    else:
        print("ok   webhook test vector verifies")


def check_xml() -> None:
    import xml.etree.ElementTree as ET

    for p in ROOT.rglob("*.xlf"):
        try:
            ET.parse(p)
        except ET.ParseError as exc:
            fail(f"{p.relative_to(ROOT)}: not well-formed XML ({exc})")
    print("ok   XLIFF examples are well-formed XML (not validated against the XLIFF 2.2 schemas)")


# ---------------------------------------------------------------------------------------------------------------
# LXCP manuals (spec section 14)

CORE_OPS = ["whoami", "listWork", "getWorkItem", "accept", "decline", "getPackage", "deliverSegments",
            "deliverFile", "submit", "events"]
REQUIRED_MAPPED = ["listWork", "getPackage"]
CONTEXT_ROOTS = {"vars", "session", "client", "input", "steps", "response", "item", "each", "loop", "expand", "join"}
SESSION_ROOTS = {"vars", "client", "session"}
CUSTOMER_KEY_ROOTS = {"item", "expand", "session", "vars"}
CLIENT_MEMBERS = {"name", "version", "session"}
LOOP_MEMBERS = {"operation", "step"}
DELIVERY_OPS = {"deliverSegments", "deliverFile"}
LOOPBACK = {"127.0.0.1", "::1", "localhost"}
RESERVED_VARS = {"LXCP_TOKEN", "LXCP_CREDENTIAL"}
TABLE_FIELDS = {
    "workItemStatus": {"status", "outcome", "subState", "event", "hide"},
    "segmentStatus": {"state", "attention", "locked", "excluded", "subState"},
    "stepKind": {"kind"},
    "projectStatus": {"status", "subState"},
    "proposalStatus": {"status"},
    "actorKind": {"kind"},
}
# Headers a manual never sets itself (spec 14.5); the credential's header is checked per call.
RESERVED_HEADERS = {"host", "content-length", "content-type", "transfer-encoding", "connection"}
PLACEHOLDER = re.compile(r"(?<!\$)\{([A-Za-z][A-Za-z0-9_]*)\}")
VARIABLE = re.compile(r"\$\{([A-Za-z0-9_]+)\}")
TEMPLATE_PATH = re.compile(r"\{(\$[^{}]*)\}")
STEP_REF = re.compile(r"\$\.steps\.([A-Za-z][A-Za-z0-9_]*)")
SESSION_REF = re.compile(r"\$\.session\.([A-Za-z][A-Za-z0-9_]*)")
VARS_REF = re.compile(r"\$\.vars\.([A-Za-z][A-Za-z0-9_]*)(\[)?")
CLIENT_REF = re.compile(r"\$\.client(?:\.([A-Za-z][A-Za-z0-9_]*))?")
LOOP_REF = re.compile(r"\$\.loop(?:\.([A-Za-z][A-Za-z0-9_]*))?")
ROOT_REF = re.compile(r"\$\.([A-Za-z_]+)")
EXPAND_REF = re.compile(r"\$\.expand\b")
TEXT_MEMBERS = {"notes", "description", "howToObtain", "label", "reason", "summary"}
JOIN_REF = re.compile(r"\$\.join\.([A-Za-z][A-Za-z0-9_]*)")


def var_text(value) -> str:
    """A variable value in ${NAME} text form: lists joined with commas, integers in decimal."""
    if isinstance(value, list):
        return ",".join(str(x) for x in value)
    return str(value)


def is_unsupported(op) -> bool:
    return isinstance(op, dict) and op.get("unsupported") is True


def walk_strings(node, path=""):
    """Yield (path, string) for every string value and every object key."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield f"{path}/{k}", k
            yield from walk_strings(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_strings(v, f"{path}/{i}")
    elif isinstance(node, str):
        yield path, node


def walk_dicts(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk_dicts(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk_dicts(v)


def jsonpath_ok(expr: str) -> str | None:
    """A light syntax check of an RFC 9535 query against the manual's evaluation context."""
    if not expr.startswith("$."):
        return "must start with $. and name a context root"
    root = re.match(r"\$\.([A-Za-z_]+)", expr)
    if not root or root.group(1) not in CONTEXT_ROOTS:
        return f"unknown context root (allowed: {', '.join(sorted(CONTEXT_ROOTS))})"
    if expr.count("[") != expr.count("]") or expr.count("(") != expr.count(")"):
        return "unbalanced brackets"
    if ".." in expr.replace("[*]", ""):
        return "descendant segments (..) are not allowed in manuals"
    return None


def host_matches(host: str, patterns: list[str]) -> bool:
    for pat in patterns:
        pat_host = "::1" if pat.startswith("[::1]") else pat.split(":")[0].lower()
        if pat_host.startswith("*."):
            if host.endswith(pat_host[1:]) and host != pat_host[2:]:
                return True
        elif fnmatch.fnmatchcase(host, pat_host):
            return True
    return False


def all_steps(manual: dict):
    """Yield (group name, step) for every step in the manual. The group bounds $.steps references."""
    for s in (manual.get("session") or {}).get("steps", []):
        yield "session", s
    for i, entry in enumerate(manual.get("signIn", [])):
        for s in (entry.get("tokenExchange") or {}).get("steps", []):
            yield f"signIn/{i}", s
    for name, op in (manual.get("operations") or {}).items():
        if is_unsupported(op):
            continue
        for s in op.get("steps", []):
            yield f"operations/{name}", s
        frt = op.get("fileRoundTrip") or {}
        for part in ("download", "upload"):
            for s in frt.get(part, []):
                yield f"operations/{name}", s


def check_headers(where: str, group: str, step: dict, manual: dict) -> None:
    """Header inputs and header names of one call (spec 14.5)."""
    call = step["call"]
    sw = f"{where}/{group} step {step['id']}"
    header_fields = list(call.get("header_fields") or [])
    for name in (step.get("inputs") or {}):
        if "-" not in name:
            continue
        if name not in header_fields:
            fail(f"{sw}: input {name} has a hyphen, so it is a header input and must be listed in header_fields")
        if name == call.get("body_field"):
            fail(f"{sw}: header input {name} cannot be the body_field")
    for name in re.findall(r"(?<!\$)\{([A-Za-z][A-Za-z0-9_-]*)\}", call["url"]):
        if "-" in name:
            fail(f"{sw}: URL placeholder {{{name}}} has a hyphen; hyphenated inputs are headers only")
    seen: dict[str, str] = {}
    for name in header_fields + list((call.get("headers") or {}).keys()):
        low = name.lower()
        if low in seen:
            fail(f"{sw}: header {name} is set twice (as {seen[low]} and {name}; header names ignore case)")
        seen[low] = name
        if low in RESERVED_HEADERS:
            fail(f"{sw}: header {name} is set by the client, never by a manual")
    auths = [call["auth"]] if call.get("auth") else [e["auth"] for e in manual.get("signIn", []) if e.get("auth")]
    for auth in auths:
        if auth.get("location", "header") == "header" and auth.get("var_name"):
            cred = auth["var_name"].lower()
            if cred in seen:
                fail(f"{sw}: header {seen[cred]} is the header the credential is sent in")
        elif auth.get("auth_type") in ("basic", "oauth2") and "authorization" in seen:
            fail(f"{sw}: header {seen['authorization']} is the header the credential is sent in")


def check_manual(path: Path, manual: dict) -> int:
    where = f"examples/manuals/{path.name}"
    n_fail = len(FAILS)
    variables = manual.get("variables") or {}
    hosts = manual.get("hosts") or []
    tables = manual.get("statusTables") or {}
    maps = manual.get("maps") or {}
    ops = manual.get("operations") or {}
    caps = manual.get("capabilities") or {}

    # Variables: every ${NAME} is declared or reserved, and each form appears only where it may (spec 14.6).
    def is_secret(name: str) -> bool:
        return name in RESERVED_VARS or bool((variables.get(name) or {}).get("secret"))

    for name, v in variables.items():
        vtype = v.get("type", "string")
        for key in ("default", "example"):
            if key not in v:
                continue
            val = v[key]
            ok = (isinstance(val, str) if vtype == "string" else
                  isinstance(val, int) and not isinstance(val, bool) if vtype == "integer" else
                  isinstance(val, list))
            if not ok:
                fail(f"{where}/variables/{name}: {key} is not a {vtype}")
        if v.get("secret") and vtype != "string":
            fail(f"{where}/variables/{name}: a secret variable must be a string")
    for p, s in walk_strings(manual):
        parts = p.split("/")
        text = any(x in TEXT_MEMBERS for x in parts)
        for var in VARIABLE.findall(s):
            if var not in variables and var not in RESERVED_VARS:
                fail(f"{where}{p}: variable ${{{var}}} is not declared in variables")
                continue
            if text:
                continue
            in_call = "call" in parts or ("auth" in parts and parts[1] == "signIn")
            if in_call and parts[-1] == "url" and is_secret(var):
                fail(f"{where}{p}: secret ${{{var}}} in a URL; send it in a header or auth instead")
            elif not in_call and not is_secret(var):
                fail(f"{where}{p}: ${{{var}}} in an expression; read it as $.vars.{var}")
            elif not in_call and "inputs" not in parts:
                fail(f"{where}{p}: secret ${{{var}}} may appear only in a call template or a step input")
        if not text:
            for var, bracket in VARS_REF.findall(s):
                if var not in variables:
                    fail(f"{where}{p}: $.vars.{var} is not a declared variable")
                elif is_secret(var):
                    fail(f"{where}{p}: $.vars.{var} reads a secret; secrets are never in $.vars")
                elif bracket and variables[var].get("type", "string") != "list":
                    fail(f"{where}{p}: $.vars.{var} is indexed but is not a list variable")
            for member in CLIENT_REF.findall(s):
                if member and member not in CLIENT_MEMBERS:
                    fail(f"{where}{p}: $.client.{member} is not a client member ({', '.join(sorted(CLIENT_MEMBERS))})")
            for member in LOOP_REF.findall(s):
                if member not in LOOP_MEMBERS:
                    fail(f"{where}{p}: $.loop needs a member ({', '.join(sorted(LOOP_MEMBERS))})")

    # JSONPath roots and syntax, in plain expressions, condition keys and template parts.
    for p, s in walk_strings(manual):
        exprs = []
        if s.startswith("$") and not s.startswith("${"):
            exprs.append(s)
        exprs += TEMPLATE_PATH.findall(s)
        for e in exprs:
            problem = jsonpath_ok(e)
            if problem:
                fail(f"{where}{p}: JSONPath {e!r}: {problem}")

    # Status tables: valid LXCP values (the schema checks this too; this gives clearer messages).
    common = json.loads((SCHEMA_DIR / "common.json").read_text(encoding="utf-8"))["$defs"]
    enums = {
        "state": set(common["segmentState"]["enum"]),
        "attention": set(common["attention"]["enum"]),
        "workItemStatus": set(common["workItemStatus"]["enum"]),
        "kind": set(common["stepKind"]["enum"]),
        "projectStatus": {"pending", "open", "completed", "cancelled"},
        "proposalStatus": set(json.loads((SCHEMA_DIR / "segment.json").read_text(encoding="utf-8"))
                              ["$defs"]["proposal"]["properties"]["status"]["enum"]),
        "actorKind": set(common["actorKind"]["enum"]),
    }
    prefixed = re.compile(common["prefixedValue"]["pattern"])
    produced_states: set[str] = set()
    produced_kinds: set[str] = set()
    for tname, table in tables.items():
        kind = table["kind"]
        rows = [r["set"] for r in table["rows"]] + ([table["default"]] if "default" in table else [])
        for i, s in enumerate(rows):
            tw = f"{where}/statusTables/{tname}/{'default' if i == len(table['rows']) else 'rows/' + str(i)}"
            for k, v in s.items():
                if k not in TABLE_FIELDS[kind]:
                    fail(f"{tw}: member {k} is not valid in a {kind} table")
                elif k == "status" and kind == "workItemStatus" and v not in enums["workItemStatus"]:
                    fail(f"{tw}: status {v!r} is not an LXCP work item status")
                elif k == "status" and kind == "projectStatus" and v not in enums["projectStatus"]:
                    fail(f"{tw}: status {v!r} is not an LXCP project status")
                elif k == "status" and kind == "proposalStatus" and v not in enums["proposalStatus"]:
                    fail(f"{tw}: status {v!r} is not an LXCP proposal status")
                elif k == "kind" and kind == "actorKind":
                    if v not in enums["actorKind"]:
                        fail(f"{tw}: kind {v!r} is not an LXCP actor kind")
                    elif i == len(table["rows"]) and v != "agent":
                        fail(f"{tw}: an actorKind default must be agent (spec 14.8)")
                elif k == "state" and v not in enums["state"]:
                    fail(f"{tw}: state {v!r} is not an LXCP segment state")
                elif k == "attention" and v not in enums["attention"]:
                    fail(f"{tw}: attention {v!r} is not an LXCP attention value")
                elif k == "kind" and v not in enums["kind"]:
                    fail(f"{tw}: kind {v!r} is not an LXCP step kind")
                elif k == "subState" and not prefixed.match(v):
                    fail(f"{tw}: subState {v!r} is not a prefixed value")
                elif k == "outcome" and v not in ("done", "returned") and not prefixed.match(v):
                    fail(f"{tw}: outcome {v!r} is not done, returned or a prefixed value")
            if kind == "workItemStatus" and "outcome" in s and s.get("status") != "completed":
                fail(f"{tw}: outcome is only valid with status completed")
            if kind == "segmentStatus" and "state" in s:
                produced_states.add(s["state"])
            if kind == "stepKind" and i < len(table["rows"]):
                produced_kinds.add(s["kind"])
        if not any("lookup" in d and d["lookup"] == tname for d in walk_dicts(manual)):
            fail(f"{where}/statusTables/{tname}: table is never used")

    # Lookups and shared maps resolve.
    for d in walk_dicts(manual):
        if "lookup" in d and isinstance(d["lookup"], str):
            t = tables.get(d["lookup"])
            if t is None:
                fail(f"{where}: lookup names unknown table {d['lookup']!r}")
            elif "field" in d and d["field"] not in TABLE_FIELDS[t["kind"]]:
                fail(f"{where}: lookup {d['lookup']!r} asks for field {d['field']!r}, not in a {t['kind']} table")
        if "mapRef" in d and isinstance(d["mapRef"], str) and d["mapRef"] not in maps:
            fail(f"{where}: mapRef names unknown map {d['mapRef']!r}")

    # Joins used by a map are defined by the output that uses it.
    for d in walk_dicts(manual):
        if not ("map" in d or "mapRef" in d) or not isinstance(d.get("map", d.get("mapRef")), (dict, str)):
            continue
        if "items" not in d and "joins" not in d and "mapRef" not in d and "next" not in d and "where" not in d:
            continue
        body = maps.get(d["mapRef"], {}) if "mapRef" in d else d.get("map", {})
        used = {m for _, s in walk_strings(body) for m in JOIN_REF.findall(s)}
        missing = used - set((d.get("joins") or {}).keys())
        if missing:
            fail(f"{where}: an output uses $.join.{sorted(missing)[0]} but defines no such join")

    # Steps: unique ids per group, $.steps references, placeholders, hosts.
    groups: dict[str, list[dict]] = {}
    for group, step in all_steps(manual):
        groups.setdefault(group, []).append(step)
    for group, steps in groups.items():
        ids = [s["id"] for s in steps]
        for sid in {x for x in ids if ids.count(x) > 1}:
            fail(f"{where}/{group}: duplicate step id {sid}")
        subtree = manual
        for part in group.split("/"):
            subtree = subtree[int(part)] if isinstance(subtree, list) else subtree[part]
        for p, s in walk_strings(subtree):
            for ref in STEP_REF.findall(s):
                if ref not in ids:
                    fail(f"{where}/{group}{p}: $.steps.{ref} names no step of this operation")
        for s in steps:
            call = s["call"]
            inputs = set((s.get("inputs") or {}).keys())
            used = set(PLACEHOLDER.findall(call["url"]))
            for name in used - inputs:
                fail(f"{where}/{group} step {s['id']}: URL placeholder {{{name}}} is not an input")
            named = set()
            if "body_field" in call:
                named.add(call["body_field"])
            named |= set(call.get("header_fields") or [])
            for name in named - inputs:
                fail(f"{where}/{group} step {s['id']}: {name} is used as body or header but is not an input")
            for name in inputs - used - named:
                fail(f"{where}/{group} step {s['id']}: input {name} is never used by the call")
            check_headers(where, group, s, manual)
            url = VARIABLE.sub(lambda m: var_text((variables.get(m.group(1)) or {}).get("default", "x")), call["url"])
            host = (urlsplit(url).hostname or "").lower()
            if not host_matches(host, hosts):
                fail(f"{where}/{group} step {s['id']}: host {host} is not listed in hosts")
            if s.get("forEach") and not s["forEach"].endswith("]"):
                fail(f"{where}/{group} step {s['id']}: forEach should select list elements (end with [*] or a filter)")
            if urlsplit(url).scheme == "http" and host not in LOOPBACK:
                fail(f"{where}/{group} step {s['id']}: plain http is allowed only for a loopback host, not {host}")
            if not s.get("forEach") and any("$.loop.step" in x for _, x in walk_strings({k: v for k, v in s.items() if k != "notes"})):
                fail(f"{where}/{group} step {s['id']}: uses $.loop.step but has no forEach")
            exp = s.get("expect") or {}
            ok_status = set(exp.get("status") or [])
            op_name = group.split("/")[1] if group.startswith("operations/") else None
            for j, row in enumerate(exp.get("errors") or []):
                st = row["status"] if isinstance(row["status"], list) else [row["status"]]
                for code in sorted(set(st) & ok_status):
                    fail(f"{where}/{group} step {s['id']}: expect.errors row {j} maps {code}, which expect.status calls success")
                if row["code"] == "stale" and op_name not in DELIVERY_OPS:
                    fail(f"{where}/{group} step {s['id']}: only a delivery step can map an error to stale")
                if "stale" in row and row["code"] != "stale":
                    fail(f"{where}/{group} step {s['id']}: expect.errors row {j} lists stale entries but its code is {row['code']}")

    # The session block: no outputs, only earlier session steps, only session roots (spec 14.15).
    session = manual.get("session") or {}
    session_ids: list[str] = []
    for s in session.get("steps", []):
        if "output" in s:
            fail(f"{where}/session step {s['id']}: session steps have no output")
        for p, x in walk_strings({k: v for k, v in s.items() if k != "notes"}):
            for root in ROOT_REF.findall(x):
                if root not in SESSION_ROOTS and not x.startswith("${"):
                    fail(f"{where}/session step {s['id']}{p}: $.{root} is not available in the session block")
            for ref in SESSION_REF.findall(x):
                if ref not in session_ids:
                    fail(f"{where}/session step {s['id']}{p}: $.session.{ref} names no earlier session step")
        session_ids.append(s["id"])
    all_ids = [s["id"] for s in session.get("steps", [])]
    for p, x in walk_strings({k: v for k, v in manual.items() if k != "session"}):
        for ref in SESSION_REF.findall(x):
            if ref not in all_ids:
                fail(f"{where}{p}: $.session.{ref} names no step of the session block")

    # The customer key: evaluated in an output's context (spec 14.7, 15.3).
    cust = manual.get("customer") or {}
    if "key" in cust:
        roots = {r for _, x in walk_strings(cust["key"]) for r in ROOT_REF.findall(x)}
        for r in sorted(roots - CUSTOMER_KEY_ROOTS):
            fail(f"{where}/customer/key: $.{r} is not available to the customer key (allowed: {', '.join(sorted(CUSTOMER_KEY_ROOTS))})")
        if cust.get("credentialSpansCustomers") and not roots & {"item", "expand"}:
            fail(f"{where}/customer/key: a credential that spans customers needs a key read from the work item ($.item)")

    # $.expand only inside an output that expands; $.loop.operation only in an operation with forEach.
    for d in walk_dicts(manual):
        if not ("map" in d or "mapRef" in d) or "call" in d:
            continue
        body = maps.get(d["mapRef"], {}) if isinstance(d.get("mapRef"), str) else d.get("map", {})
        if any(EXPAND_REF.search(x) for _, x in walk_strings(body)) and "expand" not in d:
            fail(f"{where}: an output uses $.expand but has no expand")
    for name, op in ops.items():
        if is_unsupported(op) or op.get("forEach"):
            continue
        if any("$.loop.operation" in x for _, x in walk_strings(op)):
            fail(f"{where}/operations/{name}: uses $.loop.operation but the operation has no forEach")
        for s in op.get("steps", []):
            if "context" in (s.get("output") or {}) and name != "getPackage":
                fail(f"{where}/operations/{name} step {s['id']}: output context is for getPackage only")

    # Verification: proven duties are tool-enforced and come from a live run.
    ver = manual.get("verification") or {}
    if ver.get("proven"):
        if ver.get("status") != "tested" or not ver.get("report"):
            fail(f"{where}/verification: proven needs status tested and a report")
        for duty in ver["proven"]:
            if (manual.get("enforcement") or {}).get(duty) != "tool":
                fail(f"{where}/verification: {duty} is listed as proven but its enforcement is not tool")

    if manual["binding"] == "native":
        for key in ("api", "card"):
            h = (urlsplit(manual[key]).hostname or "").lower()
            if not host_matches(h, hosts):
                fail(f"{where}: {key} host {h} is not listed in hosts")
        for k, v in (manual.get("enforcement") or {}).items():
            if v != "server":
                fail(f"{where}: a native manual has server enforcement for {k}, not {v}")
        return len(FAILS) - n_fail

    # Mapped: every core operation present, required ones mapped, capabilities agree.
    for name in CORE_OPS:
        if name not in ops:
            fail(f"{where}: core operation {name} is missing (map it or mark it unsupported)")
    for name in REQUIRED_MAPPED:
        if is_unsupported(ops.get(name)):
            fail(f"{where}: {name} must be mapped; it cannot be unsupported")
    seg_ok = not is_unsupported(ops.get("deliverSegments"))
    file_ok = not is_unsupported(ops.get("deliverFile"))
    if not (seg_ok or file_ok):
        fail(f"{where}: at least one of deliverSegments and deliverFile must be mapped")
    if seg_ok and "steps" not in ops["deliverSegments"]:
        fail(f"{where}: deliverSegments is mapped but has no steps")
    if file_ok and "fileRoundTrip" not in ops["deliverFile"] and "steps" not in ops["deliverFile"]:
        fail(f"{where}: deliverFile is mapped but has neither fileRoundTrip nor steps")
    for name in ("deliverSegments", "deliverFile"):
        op = ops.get(name)
        if op and not is_unsupported(op):
            for key in ("modes", "staleCheck"):
                if key not in op:
                    fail(f"{where}: {name} must state {key}")
            if "propose" in op.get("modes", []) and "proposeAs" not in op:
                fail(f"{where}: {name} offers propose but does not say proposeAs")
            sc = op.get("staleCheck") or {}
            if sc.get("method") == "native_precondition":
                steps = list(op.get("steps", [])) + [x for part in ("download", "upload") for x in (op.get("fileRoundTrip") or {}).get(part, [])]
                if not any(r["code"] == "stale" for x in steps for r in (x.get("expect") or {}).get("errors") or []):
                    fail(f"{where}: {name} uses a native precondition but no step maps the tool's refusal to stale (expect.errors)")
    enf = manual.get("enforcement") or {}
    if enf.get("staleWrites") == "tool" and not any(
            (ops.get(n) or {}).get("staleCheck", {}).get("method") == "native_precondition"
            for n in DELIVERY_OPS if not is_unsupported(ops.get(n))):
        fail(f"{where}: enforcement.staleWrites is tool but no delivery operation uses a native precondition")
    ev = ops.get("events")
    if ev and not is_unsupported(ev) and ev.get("via") == "poll":
        target = ev.get("pollOperation")
        if not target or is_unsupported(ops.get(target)):
            fail(f"{where}: events polls {target}, which is not mapped")
    if not ops.get("getPackage", {}).get("pagination") and not is_unsupported(ops.get("getPackage")):
        fail(f"{where}: getPackage must state its pagination (style none if it has none)")

    delivery = caps.get("delivery") or {}
    if bool(delivery.get("segments")) != seg_ok:
        fail(f"{where}: capabilities.delivery.segments disagrees with deliverSegments")
    if bool(delivery.get("fileFormats")) != file_ok:
        fail(f"{where}: capabilities.delivery.fileFormats disagrees with deliverFile")
    if bool(delivery.get("submit")) != (not is_unsupported(ops.get("submit"))):
        fail(f"{where}: capabilities.delivery.submit disagrees with submit")
    claiming = caps.get("claiming") or {}
    for name in ("accept", "decline"):
        if bool(claiming.get(name)) != (not is_unsupported(ops.get(name))):
            fail(f"{where}: capabilities.claiming.{name} disagrees with the {name} operation")
    modes = set(delivery.get("modes") or [])
    op_modes = set()
    for name in ("deliverSegments", "deliverFile"):
        if ops.get(name) and not is_unsupported(ops[name]):
            op_modes |= set(ops[name].get("modes", []))
    if modes != op_modes:
        fail(f"{where}: capabilities.delivery.modes {sorted(modes)} differ from the delivery operations' {sorted(op_modes)}")
    states = set((caps.get("segmentStatus") or {}).get("states") or [])
    for s in sorted(produced_states - states):
        fail(f"{where}: status tables produce state {s!r}, not listed in capabilities.segmentStatus.states")
    kinds = set(caps.get("stepKinds") or [])
    for k in sorted(produced_kinds - kinds):
        fail(f"{where}: step kind tables produce {k!r}, not listed in capabilities.stepKinds")
    for entry in manual.get("signIn", []):
        auth = entry.get("auth") or {}
        secret = auth.get("api_key") or auth.get("password") or ""
        if auth and "${LXCP_TOKEN}" not in secret:
            fail(f"{where}: signIn {entry['id']} does not send ${{LXCP_TOKEN}}")
    return len(FAILS) - n_fail


def check_manuals(reg: Registry, strict: Registry) -> None:
    folder = ROOT / "examples" / "manuals"
    paths = sorted(folder.glob("*.json"))
    if not paths:
        fail("examples/manuals: no manuals found")
    for p in paths:
        raw = json.loads(p.read_text(encoding="utf-8"))
        try:
            manual = expand(raw)
        except CompactError as e:
            fail(f"examples/manuals/{p.name}: compact form does not expand: {e}")
            continue
        if expand(manual) != manual:
            fail(f"examples/manuals/{p.name}: the expansion is not a fixed point of the expander")
            continue
        before = len(FAILS)
        validate(manual, "manual.json", reg, f"examples/manuals/{p.name}")
        validate(manual, "manual.json", strict, f"examples/manuals/{p.name} (strict)")
        if len(FAILS) > before:
            continue
        check_manual(p, manual)
        unconfirmed = sum(1 for _, s in walk_strings(raw) if "UNCONFIRMED" in s)
        if manual.get("verification", {}).get("status") == "tested" and unconfirmed:
            fail(f"examples/manuals/{p.name}: marked tested but still has {unconfirmed} UNCONFIRMED notes")
        ops = manual.get("operations") or {}
        mapped = [n for n in CORE_OPS if n in ops and not is_unsupported(ops[n])]
        if manual["binding"] == "native":
            print(f"ok   manual {p.name}: native identity manual")
        else:
            size = f"{len(json.dumps(raw, separators=(',', ':')))} chars compact, " \
                   f"{len(json.dumps(manual, separators=(',', ':')))} expanded"
            print(f"ok   manual {p.name}: {size}; {len(mapped)} of {len(CORE_OPS)} core operations mapped, "
                  f"{len(CORE_OPS) - len(mapped)} unsupported, {unconfirmed} UNCONFIRMED notes")


def main() -> int:
    reg, strict = check_schemas()
    check_examples(reg, strict)
    check_package_folder(reg, strict)
    check_manuals(reg, strict)
    check_webhook_vector()
    check_xml()
    ops = check_openapi()
    check_arazzo(ops)
    check_text()
    print()
    print("FAILED" if FAILS else "ALL CHECKS PASSED", f"({len(FAILS)} problems)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
