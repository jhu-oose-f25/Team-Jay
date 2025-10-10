# tests/test_ranking.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bandit import classic_score

def test_classic_scoring_synthetic():
    profile = {"music": 1.0, "arts": 0.6, "tech": 0.0}
    event_a = {"music": 1.0, "arts": 0.5}  # strong match
    event_b = {"tech": 1.0}                # weak match

    # No feedback, near-term (recency small), close distance
    s_a = classic_score(profile, event_a, recency=12.0, distance=1.0, feedback_component=0.0)
    s_b = classic_score(profile, event_b, recency=12.0, distance=1.0, feedback_component=0.0)
    assert s_a > s_b

    # Positive feedback for music should push A up further
    s_a_fb = classic_score(profile, event_a, recency=12.0, distance=1.0, feedback_component=+0.8)
    assert s_a_fb > s_a

    # Negative feedback for tech should penalize B
    s_b_fb = classic_score(profile, event_b, recency=12.0, distance=1.0, feedback_component=-0.8)
    assert s_b_fb < s_b
