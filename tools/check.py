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
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
BASE = "https://lxcp.org/schema/0.1/"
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
    path = ROOT / "openapi" / "lxcp-0.1.openapi.yaml"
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
    path = ROOT / "openapi" / "lxcp-0.1.arazzo.yaml"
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


def main() -> int:
    reg, strict = check_schemas()
    check_examples(reg, strict)
    check_package_folder(reg, strict)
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
