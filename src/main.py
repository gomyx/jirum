"""jirum: key shadow.

Finds TOML keys and tables that shadow one another. Output is grouped by
table; findings inside a table are ordered by line, then by rule name.

>>> r = scan("a = 1\\na = 2\\n")
>>> [(f[1], f[2]) for f in r[0]["finds"]]
[(2, 'duplicate-key')]
>>> scan("a = 1\\n[a]\\n")[1]["finds"][0][2]
'key-vs-table'
>>> scan("[x]\\n[[x]]\\n")[1]["finds"][0][2]
'array-vs-table'
>>> scan("[t]\\nk = {\\n a = 1 }\\n")[0]["finds"][0][2]
'inline-multiline'
>>> fix("a = 1\\na = 2\\n", scan("a = 1\\na = 2\\n"))
'# jirum: shadowed by a later definition\\n# a = 1\\na = 2\\n'
>>> run([])
2
"""
import json
import re
import sys

VERSION = "0.3.6"

NOTES = {
    "duplicate-key": ("repair", "key %r is defined again, shadowing the definition on line %d"),
    "key-vs-table": ("note", "key %r is shadowed by a table with the same name (line %d)"),
    "dotted-vs-header": ("note", "dotted keys and table headers can define the same table in conflicting ways: %r (line %d)"),
    "table-twice": ("note", "a table cannot be defined twice, even with the same keys: %r (line %d)"),
    "array-vs-table": ("note", "arrays of tables ([[x]]) and plain arrays look similar but behave differently: %r (line %d)"),
    "local-datetime": ("note", "local date-times carry no offset and are easy to misread as UTC (line %d)"),
    "big-integer": ("note", "integers are 64-bit, so larger values must be strings (line %d)"),
    "inline-multiline": ("note", "inline tables cannot span multiple lines in TOML 1.0 (line %d)"),
}


def blank(s):
    """Remove strings and comments so structure can be read from the line."""
    s = re.sub(r'"(?:[^"\\]|\\.)*"|\'[^\']*\'', '""', s)
    return s.split("#", 1)[0].strip()


def scan(text):
    """Return a list of tables: {'name', 'finds': [(note_text, line, rule, status)]}."""
    tables = [{"name": "(root)", "finds": [], "has": False}]
    keys, kinds, depth = [{}], {}, 0
    dotted = set()
    for no, raw in enumerate(text.splitlines(), 1):
        body = blank(raw)
        if depth:
            depth = max(0, depth + body.count("{") - body.count("}"))
            continue
        if not body:
            continue
        cur = tables[-1]
        m = re.fullmatch(r"(\[\[?)\s*([^\]]+?)\s*\]\]?", body)
        if m:
            name, arr = re.sub(r"\s*\.\s*", ".", m.group(2)), m.group(1) == "[["
            tables.append({"name": name, "finds": [], "has": True})
            keys.append({})
            new = tables[-1]
            rule = None
            if name in kinds and kinds[name] != ("array" if arr else "table"):
                rule = "array-vs-table"
            elif name in kinds and not arr:
                rule = "table-twice"
            elif name in kinds.get("_keys", {}) or name in dotted:
                rule = "dotted-vs-header" if name in dotted else "key-vs-table"
            if rule:
                new["finds"].append((NOTES[rule][1] % (name, no), no, rule, NOTES[rule][0]))
            kinds.setdefault(name, "array" if arr else "table")
            continue
        k, eq, v = body.partition("=")
        if not eq:
            continue
        cur["has"] = True
        key = k.strip().strip('"')
        path = (cur["name"] + "." if cur["name"] != "(root)" else "") + key
        if "." in key:
            parts = key.split(".")
            base = cur["name"] + "." if cur["name"] != "(root)" else ""
            for n in range(1, len(parts)):
                dotted.add(base + ".".join(parts[:n]))
        seen = keys[-1]
        if key in seen:
            cur["finds"].append((NOTES["duplicate-key"][1] % (key, seen[key]), no, "duplicate-key", "repair"))
            cur.setdefault("dups", []).append(seen[key])
        seen[key] = no
        kinds.setdefault("_keys", {})[path] = no
        v = v.strip()
        rule = None
        if v.startswith("{") and v.count("{") > v.count("}"):
            rule, depth = "inline-multiline", v.count("{") - v.count("}")
        elif re.fullmatch(r"[+-]?\d[\d_]*", v) and not -2**63 <= int(v.replace("_", "")) < 2**63:
            rule = "big-integer"
        elif re.fullmatch(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d(\.\d+)?)?", v):
            rule = "local-datetime"
        if rule:
            cur["finds"].append((NOTES[rule][1] % no, no, rule, "note"))
    if len(tables) > 1 and not tables[0]["has"]:
        tables.pop(0)
    for t in tables:
        t["finds"].sort(key=lambda f: (f[1], f[2]))
    return tables


def fix(text, tables):
    """Comment out each shadowed (earlier) duplicate key line."""
    drop = {n for t in tables for n in t.get("dups", [])}
    lines = text.splitlines()
    out = []
    for no, l in enumerate(lines, 1):
        if no in drop:
            if not out or not out[-1].startswith("# jirum"):
                out.append("# jirum: shadowed by a later definition")
            out.append("# " + l)
        else:
            out.append(l)
    return "\n".join(out) + "\n"


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    limit, fail_fast, stdin, write, silent, nd = None, False, False, False, False, False
    files, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--limit":
            i += 1
            if i >= len(argv) or not argv[i].isdigit() or int(argv[i]) < 1:
                print("jirum: --limit needs a positive integer", file=sys.stderr)
                return 2
            limit = int(argv[i])
        elif a == "--fail-fast":
            fail_fast = True
        elif a == "--write":
            write = True
        elif a == "--silent":
            silent = True
        elif a == "-":
            stdin = True
        elif a == "--format":
            i += 1
            if i >= len(argv) or argv[i] != "ndjson":
                print("jirum: --format only supports ndjson", file=sys.stderr)
                return 2
            nd = True
        elif a.startswith("--"):
            print("jirum: unknown option " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
        i += 1
    if not files and not stdin:
        print("usage: jirum FILE", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if stdin else open(files[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        print("jirum: cannot read " + ("stdin" if stdin else files[0]), file=sys.stderr)
        return 2
    tables = scan(text)
    found = 0
    for n, t in enumerate(tables[:limit], 1):
        rows = [(s, rule, msg) for msg, _, rule, s in t["finds"]] or [("pass", "", "no shadowed keys")]
        for status, rule, msg in rows:
            if not silent:
                print(json.dumps({"table": n, "name": t["name"], "status": status, "rule": rule, "note": msg}) if nd
                      else "jirum [%s] table #%d [%s]: %s" % (status, n, t["name"], msg))
            if status != "pass":
                found += 1
        if fail_fast and found:
            break
    if write:
        data = fix(text, tables)
        if stdin:
            sys.stdout.write(data)
        else:
            with open(files[0] + ".fixed", "w", encoding="utf-8") as f:
                f.write(data)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
