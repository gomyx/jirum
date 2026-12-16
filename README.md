# jirum

I wrote jirum after the third time key shadow in TOML files broke a release; it is one Python file.

jirum - key shadow for TOML files, in Python


## Links

- [Releases](https://github.com/gomyx/jirum/releases) and [wiki](https://github.com/gomyx/jirum/wiki)

## Getting it

```sh
pip install git+https://github.com/gomyx/jirum
```

Single file, standard library only. Works on Python 3.10 or newer.

## Running it

```sh
python -m jirum sample.toml
```

From code:

```python
from main import run

code = run(["--fail-fast", "sample.toml"])
raise SystemExit(code)
```

Exit codes: 0 clean, 1 findings, 2 unreadable input.

## Flags

| Option | Effect |
|---|---|
| `--fail-fast` | stop at the first finding |
| `--write` | save a repaired copy as <input>.fixed |
| `--limit N` | inspect at most N tables |
| `--silent` | suppress output; rely on the exit code |
| `--format ndjson` | one JSON object per finding |

## Motivation

Background. Dotted keys and table headers can define the same table in conflicting ways. On top of that, a table cannot be defined twice, even with the same keys.

## What it catches

- Arrays of tables ([[x]]) and plain arrays look similar but behave differently.
- Local date-times carry no offset and are easy to misread as UTC.
- Integers are 64-bit, so larger values must be strings.
- Inline tables cannot span multiple lines in TOML 1.0.

## Questions

**Is the ordering deterministic?**
Findings are ordered by position, then by rule name.

**Does it work in pipelines?**
That is the main use. Check the exit code, or parse the ndjson.

**Why one file?**
So it can be vendored into a repo and reviewed in a few minutes.

**Will it modify my TOML files?**
No. `--write` creates a separate file and leaves the original alone.


## Helping out

Patches with a fixture are easy to merge.

## Notes on TOML files

Dotted keys and table headers can define the same table in conflicting ways. A table cannot be defined twice, even with the same keys. Arrays of tables ([[x]]) and plain arrays look similar but behave differently. Local date-times carry no offset and are easy to misread as UTC. Integers are 64-bit, so larger values must be strings. Inline tables cannot span multiple lines in TOML 1.0.

## Sample output

```
jirum [note] table #1: dotted keys and table headers can define the same table in c
jirum [repair] table #2: a table cannot be defined twice, even with the same keys
jirum [pass] table #3: arrays of tables ([[x]]) and plain arrays look similar but b
jirum [note] table #4: local date-times carry no offset and are easy to misread as 
jirum [pass] table #5: integers are 64-bit, so larger values must be strings
jirum [pass] table #6: inline tables cannot span multiple lines in TOML 1.0
jirum [repair] table #7: dotted keys and table headers can define the same table in c
```

## Tests

Each rule has a fixture under tests/ and an expected report; the runner diffs them exactly. A fixed bug gets a new fixture.

## Choices made

Findings go to stdout, diagnostics to stderr. Strict by default, with flags to loosen. Ambiguity is reported, never guessed.

## History

- v0.1.0: initial tagged release.
