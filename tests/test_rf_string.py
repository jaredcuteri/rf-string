from contextlib import nullcontext
import pytest

from rf_string import RFString, exceptions, rf_string


@pytest.mark.parametrize('r_string, f_string, valid', (
        (r'hello_world', 'hello_world', True),
        (r'(?P<number>\d+)_test', '{number}_test', True),
        (r'(?P<word>\w+)_test', '{word}_test', True),
        (r'(?P<number>\d+)_test', 'bad_test', False),
        (r'(?P<number>\d+)_test', '05_test_{number}', False),
    ),
    ids=(
        'no-groups',
        'matching-int',
        'matching-word',
        'missing-f-param',
        'bad-roundtrip',
    )
)
def test_validation(r_string, f_string, valid):
    test_context = nullcontext() if valid else pytest.raises(exceptions.RFStringError)
    with test_context:
        RFString(r_string, f_string)


def test_match_not_found():
    rf_stringer = RFString(
        r'(?P<word>\w+)(?P<number>\d+)',
        '{word}{number}',
    )
    with pytest.raises(exceptions.MatchNotFoundError):
        rf_stringer.parse('15hello')


def test_redefining_values():
    rf_stringer = RFString(
        r'(?P<word>\w+)(?P<number>\d+)',
        '{word}{number}',
    )
    values = rf_stringer.parse('hello15')
    values['number'] = 16
    values['word'] = 'goodbye'
    return_sample = rf_stringer.write(values)
    assert return_sample == 'goodbye16'


@pytest.mark.parametrize('r_string, f_string, sample', [
    (
        r'(?P<word>\w+)(?P<number>\d+)',
        '{word}{number}',
        'hello15',
    ),
    (
        r'(?P<number1>\d+)_(?P<number2>\d)(?P<word>\w+)(?P<number3>\d)',
        '{number1}_{number2}{word}{number3}',
        '1234_5hello6',
    ),
])
def test_roundtrip(r_string, f_string, sample):
    rf_stringer = RFString(r_string, f_string)
    values = rf_stringer.parse(sample)
    roundtrip_sample = rf_stringer.write(values)
    assert sample == roundtrip_sample


def test_fstring_inference():
    rstring = r'(?P<digit>\d)hello(?P<character>\w)'
    rf_stringer = RFString(rstring)
    assert rf_stringer.f_string == '{digit}hello{character}'
    assert rf_stringer.parse('5helloZ') == {'digit': '5', 'character': 'Z'}
    assert rf_stringer.write({'digit': '9', 'character': 'a'}) == '9helloa'


def test_fstring_inference_with_anchors():
    rf_stringer = RFString(r'^(?P<id>\d+)$')
    assert rf_stringer.f_string == '{id}'
    assert rf_stringer.write({'id': '42'}) == '42'


@pytest.mark.parametrize('pattern', [
    r'(?P<a>\d+)(?:_suffix)?',
    r'(?P<a>\d+)|(?P<b>\w+)',
    r'(?P<a>\d+)\s+(?P<b>\w+)',
    r'(\d+)_test',
    r'(?P<a>\d+)(?P=a)',
    r'(?P<a>x)+',
], ids=[
    'optional-suffix',
    'alternation',
    'variable-whitespace',
    'unnamed-group',
    'backreference',
    'repeated-named-group',
])
def test_lossy_patterns_rejected(pattern):
    with pytest.raises(exceptions.LossyPatternError):
        RFString(pattern)


def test_lossy_rejected_even_with_explicit_fstring():
    with pytest.raises(exceptions.LossyPatternError):
        RFString(r'(?P<a>\d+)(?:_suffix)?', '{a}')


def test_typed_format_spec_rejected():
    with pytest.raises(exceptions.InconsistentRfStringDefError, match='typed values'):
        RFString(r'(?P<number>\d+)_x', '{number:04d}_x')


def test_parse_values_are_strings():
    rf_stringer = RFString(r'(?P<number>\d+)', '{number}')
    values = rf_stringer.parse('42')
    assert values == {'number': '42'}
    assert isinstance(values['number'], str)


def test_module_legacy_import_path():
    # Existing import style used in earlier tests/docs.
    assert rf_string.RFString is RFString
