import re
from typing import Optional, Tuple
from .pattern_matcher import PatternMatcher
from ...config.sentence_constants import MIN_SENTENCE_LENGTH, SENTENCE_END_PATTERN


class SentenceDetector:
    def __init__(self):
        self.buffer = ""
        self.pattern_matcher = PatternMatcher()
        self.min_length = MIN_SENTENCE_LENGTH
        self.end_pattern = re.compile(SENTENCE_END_PATTERN)

    def add_token(self, token: str) -> Optional[Tuple[str, str]]:
        self.buffer += token
        match = self.end_pattern.search(self.buffer)
        if match:
            pos = match.start()
            if self._is_valid_sentence_end(pos):
                sentence = self.buffer[: match.end()].strip()
                if len(sentence) >= self.min_length:
                    punctuation = self.buffer[match.start()]
                    self.buffer = self.buffer[match.end() :].lstrip()
                    return (sentence, punctuation)
        return None

    def get_remaining(self) -> str:
        return self.buffer.strip()

    def reset(self) -> None:
        self.buffer = ""

    def _is_valid_sentence_end(self, pos: int) -> bool:
        return not (
            self.pattern_matcher.is_abbreviation(self.buffer, pos)
            or self.pattern_matcher.is_decimal(self.buffer, pos)
            or self.pattern_matcher.is_url_or_email(self.buffer, pos)
            or self.pattern_matcher.is_ellipsis(self.buffer, pos)
        )

