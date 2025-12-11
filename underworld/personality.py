"""
UNDERWORLD v0.1 - Personality System
Defines personality traits that influence agent behavior.
"""
from dataclasses import dataclass
import random
from .config import config


@dataclass
class Personality:
    """
    Agent personality with 5 active traits, each 0.0-1.0.
    Traits are immutable after creation (personality is stable).
    """
    discipline: float    # work vs waste_time, resist temptation
    greed: float         # prioritize money actions, job search urgency
    curiosity: float     # learn action utility, skill growth bonus
    optimism: float      # mood recovery, risk tolerance
    ambition: float      # job advancement, goal-setting

    def __post_init__(self):
        """Clamp all traits to 0-1 range."""
        self.discipline = max(0.0, min(1.0, self.discipline))
        self.greed = max(0.0, min(1.0, self.greed))
        self.curiosity = max(0.0, min(1.0, self.curiosity))
        self.optimism = max(0.0, min(1.0, self.optimism))
        self.ambition = max(0.0, min(1.0, self.ambition))

    @classmethod
    def generate_random(cls) -> "Personality":
        """Generate a random personality with gaussian distribution."""
        def rand_trait() -> float:
            value = random.gauss(config.TRAIT_MEAN, config.TRAIT_STD)
            return max(0.0, min(1.0, value))

        return cls(
            discipline=rand_trait(),
            greed=rand_trait(),
            curiosity=rand_trait(),
            optimism=rand_trait(),
            ambition=rand_trait(),
        )

    def get_action_affinity(self, action: str) -> float:
        """
        Calculate personality affinity for a given action.
        Returns a score 0-1 indicating how much this personality likes the action.
        """
        affinities = {
            "work": (self.discipline * 0.6 + self.greed * 0.3 + self.ambition * 0.1),
            "rest": (1 - self.discipline) * 0.5 + self.optimism * 0.3 + 0.2,
            "learn": (self.curiosity * 0.6 + self.ambition * 0.3 + self.discipline * 0.1),
            "waste_time": ((1 - self.discipline) * 0.5 + (1 - self.ambition) * 0.3 +
                          self.optimism * 0.2),
            "job_search": (self.greed * 0.4 + self.ambition * 0.4 + self.discipline * 0.2),
            "quit_job": ((1 - self.discipline) * 0.3 + (1 - self.greed) * 0.3 +
                        self.optimism * 0.2 + 0.2),
        }
        return affinities.get(action, 0.5)

    def describe(self) -> str:
        """Get a human-readable personality description."""
        traits = []
        if self.discipline > 0.7:
            traits.append("disciplined")
        elif self.discipline < 0.3:
            traits.append("impulsive")

        if self.greed > 0.7:
            traits.append("money-driven")
        elif self.greed < 0.3:
            traits.append("content")

        if self.curiosity > 0.7:
            traits.append("curious")
        elif self.curiosity < 0.3:
            traits.append("practical")

        if self.optimism > 0.7:
            traits.append("optimistic")
        elif self.optimism < 0.3:
            traits.append("pessimistic")

        if self.ambition > 0.7:
            traits.append("ambitious")
        elif self.ambition < 0.3:
            traits.append("laid-back")

        return ", ".join(traits) if traits else "balanced"

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "discipline": round(self.discipline, 3),
            "greed": round(self.greed, 3),
            "curiosity": round(self.curiosity, 3),
            "optimism": round(self.optimism, 3),
            "ambition": round(self.ambition, 3),
        }
