# jirum

I wrote jirum after the third time key shadow in TOML files broke a release; it is one Python file.

jirum - key shadow for TOML files, in Python


## Links

- [Releases](https://github.com/gomyx/jirum/releases) and [wiki](https://github.com/gomyx/jirum/wiki)

## Getting it

```sh
pip install git+https://github.com/gomyx/jirum
```

Single file, standard library only. Works on Python 3.10 or newer. Without installing, run the file from a checkout:

```sh
python3 src/main.py sample.toml
```

## Motivation

Background. Dotted keys and table headers can define the same table in conflicting ways. On top of that, a table cannot be defined twice, even with the same keys.

Most TOML parsers refuse such files with a single error and a line number. jirum instead reads the file with a forgiving line scanner and lists every place where one definition hides or collides with another, grouped by table, so you can fix a whole file in one pass.

## Running it

```sh
python -m jirum sample.toml
```

Take this `sample.toml`:

```toml
name = "svc"
name = "svc2"
limits = 5

[limits]
max = 1

[server]
host = "a"
started = 2024-05-01 10:00:00
big = 99999999999999999999

[[peer]]
[peer]

[server]
```

jirum prints one line for each finding, grouped by table. Tables are numbered from 1 in file order, and the keys that sit before the first header form the `(root)` table, which is only counted if it has any keys.

```
jirum [repair] table #1 [(root)]: key 'name' is defined again, shadowing the definition on line 1
jirum [note] table #2 [limits]: key 'limits' is shadowed by a table with the same name (line 5)
jirum [note] table #3 [server]: local date-times carry no offset and are easy to misread as UTC (line 10)
jirum [note] table #3 [server]: integers are 64-bit, so larger values must be strings (line 11)
jirum [pass] table #4 [peer]: no shadowed keys
jirum [note] table #5 [peer]: arrays of tables ([[x]]) and plain arrays look similar but behave differently: 'peer' (line 14)
jirum [note] table #6 [server]: a table cannot be defined twice, even with the same keys: 'server' (line 16)
```

The exit status is 1. A table without findings gets a single `pass` line.

Exit codes: 0 clean, 1 findings, 2 unreadable input. Exit code 2 also covers an unknown option and a bad `--limit` or `--format` value.

## What it catches

| Rule | Label | What triggers it |
|---|---|---|
| `duplicate-key` | `repair` | the same key twice in one table |
| `key-vs-table` | `note` | a key such as `limits = 5` and later a header `[limits]` |
| `dotted-vs-header` | `note` | a dotted key such as `a.b = 1` and a header `[a]` for the same table |
| `table-twice` | `note` | the same `[table]` header twice |
| `array-vs-table` | `note` | `[x]` and `[[x]]` for the same name |
| `local-datetime` | `note` | a date-time with no offset, like `2024-05-01 10:00:00` |
| `big-integer` | `note` | an integer outside the 64-bit signed range |
| `inline-multiline` | `note` | an inline table that is not closed on its line |

Only `duplicate-key` is a `repair`, which is what `--write` acts on. Findings inside one table are ordered by line, then by rule name.

## Flags

| Option | Effect |
|---|---|
| `--fail-fast` | stop at the first finding |
| `--write` | save a repaired copy as <input>.fixed |
| `--limit N` | inspect at most N tables |
| `--silent` | suppress output; rely on the exit code |
| `--format ndjson` | one JSON object per finding |

A lone `-` reads the file from standard input.

### Writing a repaired copy

```sh
python3 src/main.py --write --silent sample.toml
head -5 sample.toml.fixed
```

```
# jirum: shadowed by a later definition
# name = "svc"
name = "svc2"
limits = 5

```

The earlier of two definitions is commented out, with a one-line marker above it, and the later one stays. Nothing else in the file is touched, and the original file is never modified. With `-` the repaired text goes to stdout instead of a `.fixed` file, which pairs well with `--silent`.

### Machine-readable output

```sh
python3 src/main.py --limit 2 --format ndjson sample.toml
```

```
{"table": 1, "name": "(root)", "status": "repair", "rule": "duplicate-key", "note": "key 'name' is defined again, shadowing the definition on line 1"}
{"table": 2, "name": "limits", "status": "note", "rule": "key-vs-table", "note": "key 'limits' is shadowed by a table with the same name (line 5)"}
```

Each object carries the table number and name, the status, the rule name and the text. A table with no findings produces one object with the status `pass` and an empty rule. `--limit 2` stops after the second table.

### Stopping early

`--fail-fast` ends the run after the table in which the first finding appears, so all findings of that table are still printed:

```sh
python3 src/main.py --fail-fast sample.toml
```

```
jirum [repair] table #1 [(root)]: key 'name' is defined again, shadowing the definition on line 1
```

### Dotted keys against headers

A dotted key already defines the tables along its path, so a header for one of them later in the file is a conflict. This file:

```toml
fruit.apple.color = "red"

[fruit.apple]
size = 3
```

gives:

```
jirum [pass] table #1 [(root)]: no shadowed keys
jirum [note] table #2 [fruit.apple]: dotted keys and table headers can define the same table in conflicting ways: 'fruit.apple' (line 3)
```

The finding is attached to the header, because that is the line you would normally change. Moving `size = 3` up to a dotted key, `fruit.apple.size = 3`, resolves it. A file with only separate tables, such as `[owner]` and `[server]`, gets two `pass` lines and exit status 0.

## From code

```python
import sys
sys.path.insert(0, "src")
from main import run, scan

code = run(["--fail-fast", "sample.toml"])
raise SystemExit(code)
```

`scan(text)` returns a list of dictionaries, one per table, with a `name` and a `finds` list of `(text, line, rule, status)` tuples. `run(argv)` returns the exit code and never calls `sys.exit`.

## In pipelines

Gate a merge on a clean file, with output only when something is wrong:

```sh
python3 src/main.py --silent config.toml || python3 src/main.py config.toml
```

Check a file produced by another step:

```sh
printf '[a]\nx = 1\n' | python3 src/main.py -
```

```
jirum [pass] table #1 [a]: no shadowed keys
```

## Questions

**Is the ordering deterministic?**
Findings are ordered by position, then by rule name.

**Does it work in pipelines?**
That is the main use. Check the exit code, or parse the ndjson.

**Why one file?**
So it can be vendored into a repo and reviewed in a few minutes.

**Will it modify my TOML files?**
No. `--write` creates a separate file and leaves the original alone.

**Is it a TOML validator?**
No. It looks for shadowing and a few related traps, and ignores the rest of the grammar.

## Known gaps

Values are recognised by simple patterns, not by a full TOML grammar. Multi-line strings and multi-line arrays are read line by line, so a line inside one that looks like `key = value` can be reported by mistake.

## Troubleshooting

**`usage: jirum FILE`.** No input was named. Give a path or `-`.

**`cannot read`.** The file is missing, a directory, or not UTF-8.

**Nothing is printed.** Either `--silent` is set, or the file has no tables and no keys.

## Helping out

Patches with a fixture are easy to merge.

## Notes on TOML files

Dotted keys and table headers can define the same table in conflicting ways. A table cannot be defined twice, even with the same keys. Arrays of tables ([[x]]) and plain arrays look similar but behave differently. Local date-times carry no offset and are easy to misread as UTC. Integers are 64-bit, so larger values must be strings. Inline tables cannot span multiple lines in TOML 1.0.

## Tests

The tests are doctests in `src/main.py`:

```sh
python3 -m doctest src/main.py
```

No output means every example passed.

## Choices made

Findings go to stdout, diagnostics to stderr. Strict by default, with flags to loosen. Ambiguity is reported, never guessed.

## History

- v0.1.0: initial tagged release.
