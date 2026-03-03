"""
Emotion to Professional Tone Parameter Mapping Constants.

These weights map DistilRoBERTa emotion probabilities to professional tone parameters.

RESEARCH FINDINGS:
- Schröder (2004) PAD model: Arousal increases pitch and speech rate; Pleasure/Dominance affect pitch range
- Nature Human Behaviour (2022): Emotion-prosody mappings vary across individuals and cultures
- Recent TTS research (2021-2024): Use hierarchical/multi-scale emotion modeling, not fixed mappings
- Most proven approaches: Learn mappings from data (hierarchical emotion distributions, multi-scale modeling)

CURRENT STATUS:
These values are HEURISTIC (not proven). Research shows:
1. Fixed mappings are suboptimal - individual/cultural variation exists
2. Data-driven approaches (hierarchical emotion modeling) perform better
3. Multi-scale modeling (coarse + fine-grained) is more effective

RECOMMENDATION:
- Use these as starting point for professional context
- Tune based on user feedback and A/B testing
- Consider implementing hierarchical emotion modeling (future improvement)
- Note: Research shows mappings should be learned, not fixed

References:
- Schröder, M. (2004). Speech and Emotion Research. Speech Communication.
- Inoue et al. (2024). Hierarchical Emotion Prediction and Control. arXiv:2405.09171
- Zhu et al. (2023). METTS: Multilingual Emotional TTS. arXiv:2307.15951
"""

# Joy emotion contributions
JOY_TO_CONFIDENCE = 0.6
JOY_TO_WARMTH = 0.8
JOY_TO_EMPATHY = 0.3
JOY_TO_EMPHASIS = 0.4
JOY_TO_ENTHUSIASM = 0.7

# Neutral emotion contributions
# Research: Neutral speech has baseline prosody (no emotion modulation)
# PAD model: Neutral = medium pleasure, low arousal → baseline pitch/rate
NEUTRAL_TO_CONFIDENCE = 0.3  # Heuristic: moderate baseline confidence
NEUTRAL_TO_WARMTH = 0.2       # Heuristic: minimal warmth in neutral
NEUTRAL_TO_EMPATHY = 0.2      # Heuristic: minimal empathy in neutral
NEUTRAL_TO_NEUTRAL = 0.8      # Heuristic: neutral emotion → high neutral score

# Sadness emotion contributions
# Research: Sadness typically decreases pitch (low arousal), slower rate
# PAD model: Low pleasure + low arousal → lower pitch, slower speech
SADNESS_TO_EMPATHY = 0.7  # Heuristic: sadness strongly triggers empathy
SADNESS_TO_CONCERN = 0.6  # Heuristic: sadness indicates concern
SADNESS_TO_WARMTH = 0.4   # Heuristic: moderate warmth (compassionate response)

# Anger emotion contributions
# Research: Anger increases pitch variation and intensity (high arousal)
# PAD model: Low pleasure + high arousal → higher pitch, faster rate, more variation
ANGER_TO_EMPHASIS = 0.6        # Heuristic: anger increases emphasis/intensity
ANGER_TO_CONCERN = 0.5          # Heuristic: anger can indicate concern
ANGER_TO_CONFIDENCE = 0.2       # Heuristic: low confidence (anger ≠ confidence)
ANGER_REDUCE_WARMTH = 0.3       # Heuristic: anger reduces warmth

# Fear emotion contributions
# Research: Fear increases pitch (high arousal), faster rate, more variation
# PAD model: Low pleasure + high arousal → higher pitch, faster speech
FEAR_TO_CONCERN = 0.7   # Heuristic: fear strongly indicates concern
FEAR_TO_EMPATHY = 0.5   # Heuristic: moderate empathy (understanding fear)
FEAR_TO_EMPHASIS = 0.3  # Heuristic: moderate emphasis (urgency)

# Surprise emotion contributions
# Research: Surprise increases pitch significantly (high arousal, variable)
# PAD model: Variable pleasure + high arousal → high pitch, variable rate
SURPRISE_TO_EMPHASIS = 0.7      # Heuristic: surprise strongly emphasizes
SURPRISE_TO_CONFIDENCE = 0.5    # Heuristic: moderate confidence
SURPRISE_TO_ENTHUSIASM = 0.5    # Heuristic: surprise can be enthusiastic

# Disgust emotion contributions
DISGUST_TO_CONCERN = 0.5
DISGUST_TO_NEUTRAL = 0.6
DISGUST_REDUCE_WARMTH = 0.2

# Enthusiasm calculation
ENTHUSIASM_FROM_WARMTH_CONFIDENCE = 0.3

# Neutral score calculation
NEUTRAL_FROM_LOW_EMOTION = 0.5

# Punctuation adjustments
EXCLAMATION_EMPHASIS_BOOST = 0.1
EXCLAMATION_WARMTH_BOOST = 0.05
QUESTION_CONCERN_BOOST = 0.05
QUESTION_EMPATHY_BOOST = 0.05

