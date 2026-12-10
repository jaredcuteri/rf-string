class RFStringError(Exception):
    """RFString Errors"""


class InconsistentRfStringDefError(RFStringError):
    """RFstr definition is inconsistent."""


class LossyPatternError(RFStringError):
    """Regex pattern is lossy or unsupported for rf-string round-tripping."""


class MatchNotFoundError(RFStringError):
    """Match not found for string sample."""
