# weniq

Small TypeScript command for xpath probe across XML documents, written so the output can be committed and diffed.

weniq - xpath probe for XML documents, in TypeScript

## More docs

- [Usage](./USAGE.md)
- [Design](./DESIGN.md)

## Running it

```sh
npx weniq sample.xml
```

From code:

```ts
import { run } from "./index";

process.exitCode = run(["--write", "sample.xml"]);
```

Exit codes: 0 clean, 1 findings, 2 unreadable input.

## Motivation

The short version: an XML declaration's encoding must match the actual bytes. Also, namespace prefixes are arbitrary; only the URI identifies the namespace.

## Getting it

```sh
npm install github:gomyx/weniq
```

Single file, standard library only. Works on Node 20 or newer.

## What it catches

- Attribute order is not significant, so canonical form needs sorting.
- External entities can read local files if the parser resolves them (XXE).
- CDATA sections and escaped text are equivalent after parsing.

## Flags

| Option | Effect |
|---|---|
| `--write` | save a repaired copy as <input>.fixed |
| `--format ndjson` | one JSON object per finding |
| `--silent` | suppress output; rely on the exit code |

## Known gaps

Malformed elements are flagged, not repaired.

## Questions

**How big can inputs be?**
Inputs are processed element by element, so size is bounded by disk, not memory.

**Why one file?**
So it can be vendored into a repo and reviewed in a few minutes.

**Will it modify my XML documents?**
No. `--write` creates a separate file and leaves the original alone.


## Helping out

If it mis-reports something, attach the input; that is all I need.

## Notes on XML documents

An XML declaration's encoding must match the actual bytes. Namespace prefixes are arbitrary; only the URI identifies the namespace. Attribute order is not significant, so canonical form needs sorting. External entities can read local files if the parser resolves them (XXE). CDATA sections and escaped text are equivalent after parsing. Whitespace between elements may or may not be significant.

## Sample output

```
weniq [pass] element #1: an XML declaration's encoding must match the actual bytes
weniq [repair] element #2: namespace prefixes are arbitrary; only the URI identifies th
weniq [repair] element #3: attribute order is not significant, so canonical form needs 
weniq [note] element #4: external entities can read local files if the parser resolve
weniq [repair] element #5: CDATA sections and escaped text are equivalent after parsing
```

## Tests

Each rule has a fixture under tests/ and an expected report; the runner diffs them exactly. A fixed bug gets a new fixture.

## Choices made

Findings go to stdout, diagnostics to stderr. Strict by default, with flags to loosen. Output is ordered and reproducible.

## History

- main: work in progress.
