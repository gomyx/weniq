"""weniq: literal score.

Scores the literal values of each TOML table: one point for every value
that is easy to misread, out of the total number of literals.

>>> t = tables('a = 1\\nb = 2024-05-01T10:00:00\\nc = 99999999999999999999\\n')
>>> [(x["name"], x["total"], len(x["risks"])) for x in t]
[('(root)', 3, 2)]
>>> tables('[x]\\n[x]\\n')[1]["risks"][0][1]
'a table cannot be defined twice, even with the same keys'
>>> tables('[a]\\nk = {\\n b = 1 }\\n')[0]["risks"][0][1]
'inline tables cannot span multiple lines in TOML 1.0'
>>> literal("2024-05-01T10:00:00")
'local-datetime'
>>> literal('"x"'), literal("3.5"), literal("true"), literal("[1]")
('string', 'float', 'bool', 'array')
>>> run([])
2
"""
import json
import re
import sys

VERSION = "0.3.6"

LOCAL_DT = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d(\.\d+)?)?")


def literal(v):
    """Classify the right-hand side of a key = value line."""
    if LOCAL_DT.fullmatch(v):
        return "local-datetime"
    if LOCAL_DT.match(v) and re.search(r"(Z|[+-]\d\d:\d\d)$", v):
        return "datetime"
    if re.fullmatch(r"[+-]?\d[\d_]*", v):
        return "int" if -2**63 <= int(v.replace("_", "")) < 2**63 else "big-int"
    if re.fullmatch(r"[+-]?(\d[\d_]*\.\d+([eE][+-]?\d+)?|\d+[eE][+-]?\d+|inf|nan)", v):
        return "float"
    if v in ("true", "false"):
        return "bool"
    if v[:1] in "\"'":
        return "string"
    if v.startswith("["):
        return "array"
    return "inline-table" if v.startswith("{") else "other"


RISK = {"local-datetime": "local date-times carry no offset and are easy to misread as UTC",
        "big-int": "integers are 64-bit, so larger values must be strings"}


def tables(text):
    """Return one dict per table: name, literal total, risks [(line, note, repair)]."""
    out = [{"name": "(root)", "total": 0, "risks": [], "keys": False}]
    seen, depth = set(), 0
    for no, raw in enumerate(text.splitlines(), 1):
        line = raw
        body = re.sub(r'\s#[^"\']*$', "", line).strip() if not line.strip().startswith("#") else ""
        if depth:
            depth = max(0, depth + body.count("{") - body.count("}"))
            continue
        h = re.fullmatch(r"(\[\[?)\s*([^\]]+?)\s*\]\]?", body)
        if h:
            name = h.group(2).strip()
            out.append({"name": name, "total": 0, "risks": [], "keys": True})
            if h.group(1) == "[" and name in seen:
                out[-1]["risks"].append((no, "a table cannot be defined twice, even with the same keys", False))
            seen.add(name)
            continue
        k, eq, v = body.partition("=")
        if not eq:
            continue
        t = out[-1]
        t["keys"] = True
        v = v.strip()
        t["total"] += 1
        if v.startswith("{") and v.count("{") > v.count("}"):
            depth = v.count("{") - v.count("}")
            t["risks"].append((no, "inline tables cannot span multiple lines in TOML 1.0", False))
        elif literal(v) in RISK:
            t["risks"].append((no, RISK[literal(v)], literal(v) == "local-datetime"))
    if len(out) > 1 and out[0]["total"] == 0:
        out.pop(0)
    return out


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    limit, fail_fast, stdin, write, nd = None, False, False, False, False
    files, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--limit":
            i += 1
            if i >= len(argv) or not argv[i].isdigit() or int(argv[i]) < 1:
                print("weniq: --limit needs a positive integer", file=sys.stderr)
                return 2
            limit = int(argv[i])
        elif a == "--fail-fast":
            fail_fast = True
        elif a == "--write":
            write = True
        elif a == "-":
            stdin = True
        elif a == "--format":
            i += 1
            if i >= len(argv) or argv[i] != "ndjson":
                print("weniq: --format only supports ndjson", file=sys.stderr)
                return 2
            nd = True
        elif a.startswith("--"):
            print("weniq: unknown option " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
        i += 1
    if not files and not stdin:
        print("usage: weniq FILE", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if stdin else open(files[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        print("weniq: cannot read " + ("stdin" if stdin else files[0]), file=sys.stderr)
        return 2
    found, repairs = 0, set()
    for n, t in enumerate(tables(text)[:limit], 1):
        risks = t["risks"]
        status = "pass" if not risks else ("repair" if all(r[2] for r in risks) else "note")
        msg = "literal score %d of %d" % (len(risks), t["total"])
        if risks:
            msg += ": " + "; ".join("%s (line %d)" % (r[1], r[0]) for r in risks)
        repairs |= {r[0] for r in risks if r[2]}
        found += bool(risks)
        print(json.dumps({"table": n, "name": t["name"], "status": status, "score": len(risks), "literals": t["total"]}) if nd
              else "weniq [%s] table #%d [%s]: %s" % (status, n, t["name"], msg))
        if fail_fast and risks:
            break
    if write:
        lines = text.splitlines()
        for no in repairs:
            lines[no - 1] = re.sub(r"(\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?)(?=\s*(#.*)?$)", r"\1Z", lines[no - 1])
        data = "\n".join(lines) + "\n"
        if stdin:
            sys.stdout.write(data)
        else:
            with open(files[0] + ".fixed", "w", encoding="utf-8") as f:
                f.write(data)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
