from __future__ import annotations

import re
from typing import Optional

from rf_string.exceptions import (
    InconsistentRfStringDefError,
    LossyPatternError,
    MatchNotFoundError,
)
from rf_string.formatter import StoredFormatter
from rf_string.pattern import ensure_non_lossy, infer_fstring


class RFString:
    def __init__(self, r_string_spec: str, f_string_spec: Optional[str] = None):
        self._r_string = r_string_spec
        ensure_non_lossy(self._r_string)

        if f_string_spec is None:
            self._f_string = infer_fstring(self._r_string)
        else:
            self._f_string = f_string_spec

        self._parser = re.compile(self._r_string)
        self._formatter = StoredFormatter(self._f_string)
        self._validate()

    @property
    def r_string(self) -> str:
        return self._r_string

    @property
    def f_string(self) -> str:
        return self._f_string

    def _test_round_trip(self) -> None:
        field_names = list(self._formatter.get_field_names_spec().keys())
        # Digit strings satisfy common patterns like \\d+ and \\w+ during validation.
        dummy_values = {field: str(idx) for idx, field in enumerate(field_names)}
        try:
            written_str = self.write(dummy_values)
        except (ValueError, TypeError) as exc:
            raise InconsistentRfStringDefError(
                'f-string format specifications that require non-string types are not '
                f'supported yet (parse returns strings). Detail: {exc}. '
                f'f-string={self._f_string!r}'
            ) from exc

        try:
            parsed_values = self.parse(written_str)
        except MatchNotFoundError as exc:
            raise InconsistentRfStringDefError(
                f'r-string definition {self._r_string!r} was not roundtrip compatible '
                f'with f-string definition {self._f_string!r}: wrote {written_str!r} '
                f'from dummy values but parse failed ({exc})'
            ) from exc

        try:
            rewritten_str = self.write(parsed_values)
        except (ValueError, TypeError) as exc:
            raise InconsistentRfStringDefError(
                'f-string format specifications that require non-string types are not '
                f'supported yet (parse returns strings). Detail: {exc}. '
                f'f-string={self._f_string!r}'
            ) from exc

        if rewritten_str != written_str:
            raise InconsistentRfStringDefError(
                f'r-string definition {self._r_string!r} was not roundtrip compatible '
                f'with f-string definition {self._f_string!r}'
            )

    def _validate(self) -> None:
        """Validate that the parser and formatter generated from the r- and f- strings are consistent."""
        formatter_field_specs = self._formatter.get_field_names_spec()
        formatter_field_names = formatter_field_specs.keys()
        parser_fields = self._parser.groupindex.keys()

        if len(parser_fields) == len(formatter_field_names) == 0:
            return

        if len(parser_fields) != len(formatter_field_names):
            raise InconsistentRfStringDefError(
                f'Inconsistent fields provided {parser_fields} in r-string'
                f' and {formatter_field_names} in f-string fields.'
            )

        for parser_field in parser_fields:
            if parser_field not in formatter_field_names:
                raise InconsistentRfStringDefError(
                    f'{parser_field} was specified in r-string but not found in '
                    f'f-string fields {formatter_field_names}'
                )

        for field_name, format_spec in formatter_field_specs.items():
            if format_spec:
                # Fail fast with a clear message for type-oriented specs before round-trip.
                type_code = format_spec[-1]
                if type_code.isalpha() and type_code not in 's':
                    raise InconsistentRfStringDefError(
                        f'format specification {format_spec!r} on field {field_name!r} '
                        'requires typed values; rf-string parse() currently returns strings '
                        'only. Omit the type code or wait for typed converters.'
                    )

        self._test_round_trip()

    def parse(self, string: str) -> dict:
        """Parse string into field values (all values are strings)."""
        if match := self._parser.fullmatch(string):
            return match.groupdict()
        raise MatchNotFoundError(f'{string} does not match pattern {self._parser.pattern}')

    def write(self, field_values: dict) -> str:
        """Write fields to string."""
        return self._formatter.format(**field_values)


# Re-export for callers that import exceptions via this module (legacy tests).
__all__ = [
    'RFString',
    'MatchNotFoundError',
    'InconsistentRfStringDefError',
    'LossyPatternError',
]
