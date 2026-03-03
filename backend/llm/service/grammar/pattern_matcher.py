import re
from typing import Optional
from ...config.grammar_patterns import (
    ABBREVIATION_PATTERN,
    DECIMAL_PATTERN,
    URL_PATTERN,
    EMAIL_PATTERN,
    ELLIPSIS_PATTERN,
)


class PatternMatcher:
    def __init__(self):
        self.abbreviation = re.compile(ABBREVIATION_PATTERN, re.IGNORECASE)
        self.decimal = re.compile(DECIMAL_PATTERN)
        self.url = re.compile(URL_PATTERN)
        self.email = re.compile(EMAIL_PATTERN)
        self.ellipsis = re.compile(ELLIPSIS_PATTERN)

    def is_abbreviation(self, text: str, pos: int) -> bool:
        context = text[max(0, pos - 10) : pos + 1]
        return bool(self.abbreviation.search(context))

    def is_decimal(self, text: str, pos: int) -> bool:
        context = text[max(0, pos - 5) : min(len(text), pos + 5)]
        return bool(self.decimal.search(context))

    def is_url(self, text: str, pos: int) -> bool:
        context = text[max(0, pos - 20) : min(len(text), pos + 20)]
        return bool(self.url.search(context))

    def is_email(self, text: str, pos: int) -> bool:
        context = text[max(0, pos - 20) : min(len(text), pos + 20)]
        return bool(self.email.search(context))

    def is_url_or_email(self, text: str, pos: int) -> bool:
        return self.is_url(text, pos) or self.is_email(text, pos)

    def is_ellipsis(self, text: str, pos: int) -> bool:
        context = text[max(0, pos - 3) : min(len(text), pos + 3)]
        return bool(self.ellipsis.search(context))









