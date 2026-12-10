"""Analyze regex patterns for non-lossy rf-string use and f-string inference."""

from __future__ import annotations

from re import _parser

from rf_string.exceptions import LossyPatternError

# Top-level ops that do not consume characters and are safe to ignore for formatting.
_NON_CONSUMING = {_parser.AT}


def _group_names_by_number(parsed: _parser.SubPattern) -> dict[int, str]:
    return {number: name for name, number in parsed.state.groupdict.items()}


def _describe_opcode(opcode: int) -> str:
    for name in dir(_parser):
        if name.isupper() and getattr(_parser, name) == opcode:
            return name
    return str(opcode)


def ensure_non_lossy(pattern: str) -> None:
    """Reject patterns whose top-level structure cannot round-trip through field values.

    Allowed at the top level: fixed literals, named capturing groups, and non-consuming
    anchors/boundaries. Named-group *interiors* may use any regex (optional, alternation,
    repeats, etc.) because the full match becomes the field value.

    Rejected at the top level: alternation, optional/variable repeats, character classes,
    unnamed capturing groups, backreferences, assertions, and similar constructs.
    """
    infer_fstring(pattern)


def infer_fstring(pattern: str) -> str:
    """Build an f-string from a non-lossy regex, or raise LossyPatternError."""
    try:
        parsed = _parser.parse(pattern)
    except _parser.error as exc:
        raise LossyPatternError(f'invalid regex pattern: {exc}') from exc

    group_names = _group_names_by_number(parsed)
    parts: list[str] = []

    for opcode, arg in parsed:
        if opcode == _parser.LITERAL:
            char = chr(arg)
            # Escape braces so inferred text is safe for str.format.
            if char in '{}':
                parts.append(char * 2)
            else:
                parts.append(char)
            continue

        if opcode in _NON_CONSUMING:
            continue

        if opcode == _parser.SUBPATTERN:
            group, _add_flags, _del_flags, _sub = arg
            if group is None:
                raise LossyPatternError(
                    'non-capturing groups with non-literal content are not supported '
                    'at the top level of an rf-string pattern; use literals or named groups'
                )
            name = group_names.get(group)
            if name is None:
                raise LossyPatternError(
                    'unnamed capturing groups are not supported; '
                    'use (?P<name>...) named groups only'
                )
            parts.append('{' + name + '}')
            continue

        op_name = _describe_opcode(opcode)
        raise LossyPatternError(
            f'lossy or unsupported regex construct at top level ({op_name}): '
            f'rf-string patterns must be a sequence of fixed literals and named '
            f'capturing groups only (no top-level optional parts, alternation, '
            f'character classes, or repeats). Pattern: {pattern!r}'
        )

    return ''.join(parts)
