MIN_SENTENCE_LENGTH = 15
INTER_SENTENCE_PAUSE_MS = 250

PAUSE_PERIOD_MS = 200  # Reduced from 450ms - let StyleTTS 2's natural "breath tail" complete the pause
PAUSE_EXCLAMATION_MS = 350  # Reduced from 400ms for consistency
PAUSE_QUESTION_MS = 350  # Reduced from 400ms for consistency
PAUSE_COMMA_MS = 150  # Already appropriate
PAUSE_ELLIPSIS_MS = 600  # Increased from 0ms - ellipsis represents hesitation/trailing thought, needs longest pause

SENTENCE_END_PATTERN = r"[.!?](?:\s+|$)"
