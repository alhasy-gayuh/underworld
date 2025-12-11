"""
UNDERWORLD v0.2 - Emotions Module
Confidence and emotional momentum system.
"""
from dataclasses import dataclass, field
from typing import Optional, List
import random


@dataclass
class EmotionalState:
    """
    Agent's emotional state including confidence and momentum.
    Tracks success/failure streaks and affects decision-making.
    """
    confidence: float = 50.0        # 0-100, affects risk-taking and success
    streak_success: int = 0         # Consecutive successes
    streak_failure: int = 0         # Consecutive failures
    last_strategy: str = ""         # Last approach tried
    strategy_attempts: int = 0      # Times tried current strategy

    # Emotional history (last N significant emotions)
    recent_emotions: List[str] = field(default_factory=list)

    # Thresholds
    MOMENTUM_THRESHOLD: int = 3     # Streak length to trigger change
    MAX_RECENT_EMOTIONS: int = 10

    def record_outcome(self, action: str, success: bool, impact: float = 1.0) -> Optional[str]:
        """
        Record an action outcome and update emotional state.
        Returns narrative trigger if significant event occurs.
        """
        narrative_trigger = None

        if success:
            # Success handling
            self.streak_success += 1
            self.streak_failure = 0

            # Confidence boost
            confidence_gain = 3.0 * impact
            if self.streak_success >= self.MOMENTUM_THRESHOLD:
                confidence_gain *= 1.5
                narrative_trigger = "confidence_high"

            self.confidence = min(100, self.confidence + confidence_gain)

            # Track strategy success
            if action == self.last_strategy:
                self.strategy_attempts += 1
            else:
                self.last_strategy = action
                self.strategy_attempts = 1

            self._add_emotion("satisfied" if impact < 1.5 else "happy")

        else:
            # Failure handling
            self.streak_failure += 1
            self.streak_success = 0

            # Confidence loss
            confidence_loss = 2.0 * impact
            self.confidence = max(0, self.confidence - confidence_loss)

            # Momentum check - try new strategy after repeated failures
            if self.streak_failure >= self.MOMENTUM_THRESHOLD:
                narrative_trigger = "trying_new_approach"
                self.strategy_attempts = 0
                self._add_emotion("frustrated")

            # Deep despair check
            if self.streak_failure >= self.MOMENTUM_THRESHOLD * 2:
                narrative_trigger = "despair"
                self._add_emotion("desperate")
            else:
                self._add_emotion("disappointed")

        return narrative_trigger

    def _add_emotion(self, emotion: str) -> None:
        """Add emotion to recent history."""
        self.recent_emotions.append(emotion)
        if len(self.recent_emotions) > self.MAX_RECENT_EMOTIONS:
            self.recent_emotions.pop(0)

    def should_try_new_strategy(self) -> bool:
        """Check if agent should try a different approach."""
        return self.streak_failure >= self.MOMENTUM_THRESHOLD

    def get_strategy_boost(self, action: str) -> float:
        """
        Get utility boost for trying new strategy after failures.
        Returns positive modifier for actions DIFFERENT from last strategy.
        """
        if not self.should_try_new_strategy():
            return 0.0

        if action != self.last_strategy:
            # Boost for trying something new
            return 0.15 + (self.streak_failure - self.MOMENTUM_THRESHOLD) * 0.05
        else:
            # Penalty for repeating failed strategy
            return -0.1

    def get_confidence_modifier(self) -> float:
        """
        Get decision-making modifier based on confidence.
        Returns -0.15 to +0.15 affecting action success and risk-taking.
        """
        normalized = (self.confidence - 50) / 50  # -1 to 1
        return normalized * 0.15

    def get_risk_tolerance(self) -> float:
        """
        Get risk tolerance based on emotional state.
        High confidence = more risk-taking.
        Desperation (many failures) = also more risk-taking.
        """
        base_tolerance = self.confidence / 100

        # Desperation increases risk-taking
        if self.streak_failure >= self.MOMENTUM_THRESHOLD:
            desperation_boost = min(0.3, self.streak_failure * 0.05)
            base_tolerance += desperation_boost

        return max(0.1, min(0.9, base_tolerance))

    def daily_decay(self) -> None:
        """Daily emotional state normalization."""
        # Confidence tends toward 50 (neutral)
        self.confidence += (50 - self.confidence) * 0.03

        # Streaks only matter if recent
        if self.streak_success > 0:
            self.streak_success = max(0, self.streak_success - 0.1)
        if self.streak_failure > 0:
            self.streak_failure = max(0, self.streak_failure - 0.1)

    def describe(self) -> str:
        """Human-readable emotional state."""
        if self.confidence > 75:
            state = "percaya diri tinggi"
        elif self.confidence > 55:
            state = "cukup percaya diri"
        elif self.confidence > 40:
            state = "netral"
        elif self.confidence > 25:
            state = "kurang percaya diri"
        else:
            state = "tidak percaya diri"

        if self.streak_failure >= 3:
            state += " (sedang berjuang)"
        elif self.streak_success >= 3:
            state += " (momentum positif)"

        return state

    def to_dict(self) -> dict:
        return {
            "confidence": round(self.confidence, 1),
            "streak_success": self.streak_success,
            "streak_failure": self.streak_failure,
            "last_strategy": self.last_strategy,
            "recent_emotions": self.recent_emotions[-5:],
            "description": self.describe(),
        }
