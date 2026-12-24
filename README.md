# jirum

jirum handles version detect for UUIDs and IDs with no configuration and no third-party packages.

jirum - version detect for UUIDs and IDs, in TypeScript

## More docs

- [Usage](./USAGE.md)
- [Design](./DESIGN.md)

## Running it

```sh
npx jirum sample.uuid
```

From code:

```ts
import { run } from "./index";

process.exitCode = run(["--fail-fast", "sample.uuid"]);
```

Exit codes: 0 clean, 1 findings, 2 unreadable input.

## Motivation

Background. Uppercase and lowercase hex forms denote the same UUID. On top of that, the nil UUID (all zeros) often slips through validation.

## Getting it

```sh
npm install github:gomyx/jirum
```

Single file, standard library only. Works on Node 20 or newer.

## What it catches

- Byte order of UUIDs differs in some Microsoft formats.
- Some systems store UUIDs with braces or without hyphens.
- ULIDs use Crockford base32 and sort lexically by time.

## Flags

| Option | Effect |
|---|---|
| `--silent` | suppress output; rely on the exit code |
| `--format ndjson` | one JSON object per finding |
| `-` | read from stdin |

## Known gaps

Speed is secondary to correct, repeatable results.

## Questions

**Does it work in pipelines?**
That is the main use. Check the exit code, or parse the ndjson.

**Will it modify my UUIDs and IDs?**
No. `--write` creates a separate file and leaves the original alone.


## Helping out

If it mis-reports something, attach the input; that is all I need.

## Notes on UUIDs and IDs

Uppercase and lowercase hex forms denote the same UUID. The nil UUID (all zeros) often slips through validation. Byte order of UUIDs differs in some Microsoft formats. Some systems store UUIDs with braces or without hyphens. ULIDs use Crockford base32 and sort lexically by time. UUID version 7 is time-ordered, version 4 is random.

## Sample output

```
jirum [repair] identifier #1: uppercase and lowercase hex forms denote the same UUID
jirum [note] identifier #2: the nil UUID (all zeros) often slips through validation
jirum [note] identifier #3: byte order of UUIDs differs in some Microsoft formats
jirum [repair] identifier #4: some systems store UUIDs with braces or without hyphens
jirum [repair] identifier #5: ULIDs use Crockford base32 and sort lexically by time
jirum [note] identifier #6: UUID version 7 is time-ordered, version 4 is random
jirum [note] identifier #7: uppercase and lowercase hex forms denote the same UUID
jirum [repair] identifier #8: the nil UUID (all zeros) often slips through validation
```

## Tests

Each rule has a fixture under tests/ and an expected report; the runner diffs them exactly. A fixed bug gets a new fixture.

## Choices made

Findings go to stdout, diagnostics to stderr. Output is ordered and reproducible. Flags only, no config file.

## History

- main: work in progress.
