# rf-string

`rf-string` pairs a **regex** (for parsing) with an **f-string-style format** (for writing) so the same structured text can round-trip:

```text
parse:  "user-42"  →  {"name": "user", "id": "42"}
write:  {"name": "user", "id": "42"}  →  "user-42"
```

Use it for general strings that you both match with regex and render with format fields—IDs, log-like lines, tokens, templates—not only filenames.

## Install

```bash
pip install rf-string
```

Requires Python 3.11+.

## Quick start

Provide both the regex and the format string:

```python
from rf_string import RFString

rf = RFString(
    r'(?P<name>[a-z]+)-(?P<id>\d+)',
    '{name}-{id}',
)

rf.parse('alice-7')   # {'name': 'alice', 'id': '7'}
rf.write({'name': 'bob', 'id': '99'})  # 'bob-99'
```

Or provide **only the regex** and let rf-string infer a compatible format string when the pattern is non-lossy:

```python
rf = RFString(r'(?P<digit>\d)hello(?P<character>\w)')
rf.f_string  # '{digit}hello{character}'
rf.write({'digit': '5', 'character': 'Z'})  # '5helloZ'
```

## Rules

### Non-lossy patterns only

At the **top level**, the regex must be a sequence of:

- fixed **literals**, and
- **named** capturing groups `(?P<field>...)`, and
- optional non-consuming anchors/boundaries (`^`, `$`, `\b`, …)

Inside a named group, any regex is allowed (repeats, character classes, alternation, etc.), because the whole match becomes that field’s string value.

These are **rejected at init** (even if you pass an explicit f-string):

| Pattern idea | Example | Why |
| --- | --- | --- |
| Optional structure | `(?P<a>\d+)(?:_suffix)?` | Suffix is not a field; write cannot restore it |
| Alternation | `(?P<a>\d+)` \| `(?P<b>\w+)` | Branch choice is not represented in field values alone |
| Variable gaps | `(?P<a>\d+)\s+(?P<b>\w+)` | Whitespace width is not fixed |
| Unnamed groups | `(\d+)_x` | Fields must be named |
| Top-level repeats of groups | `(?P<a>x)+` | Capture count / last-wins semantics are lossy |

### Parse values are strings

`parse()` always returns **strings** (from `re` group dicts). Typed converters are not implemented yet.

Format specs that need non-string types (for example `{n:04d}`, `{x:.2f}`) are **rejected at init** with a clear error. String-oriented specs without a non-`s` type code may still be used if they round-trip.

### Matching is full-match

`parse()` uses `re.fullmatch`. Partial matches raise `MatchNotFoundError`.

### Greedy fields

Adjacent greedy groups such as `(?P<word>\w+)(?P<number>\d+)` can parse in surprising ways (`hello15` → `word=hello1`, `number=5`) because `\w` includes digits. Prefer tighter classes (e.g. `[a-z]+` and `\d+`) when order matters.

## API

```python
from rf_string import (
    RFString,
    RFStringError,
    InconsistentRfStringDefError,
    LossyPatternError,
    MatchNotFoundError,
)

rf = RFString(r_string_spec, f_string_spec=None)
rf.r_string   # regex pattern
rf.f_string   # format string (inferred or provided)
rf.parse(text) -> dict[str, str]
rf.write(fields) -> str
```

## Development

```bash
pip install pytest
PYTHONPATH=. pytest
```

## License

MIT
