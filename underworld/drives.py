"""
UNDERWORLD v0.2 - Drives Module
Core life motivations that shape long-term agent behavior.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Dict, TYPE_CHECKING
import random

if TYPE_CHECKING:
    from .personality import Personality


class DriveType(Enum):
    """Core life motivations."""
    SECURITY = "security"   # Wants stability, avoids risk
    STATUS = "status"       # Wants promotion, reputation
    WEALTH = "wealth"       # Maximizes money accumulation
    SOCIAL = "social"       # Prioritizes relationships
    GROWTH = "growth"       # Skill and learning focused


# Action preferences for each drive type
DRIVE_ACTION_PREFERENCES: Dict[DriveType, Dict[str, float]] = {
    DriveType.SECURITY: {
        "work": 0.15,
        "rest": 0.10,
        "learn": 0.05,
        "waste_time": -0.15,
        "job_search": 0.20,
        "quit_job": -0.30,
    },
    DriveType.STATUS: {
        "work": 0.20,
        "rest": -0.10,
        "learn": 0.15,
        "waste_time": -0.20,
        "job_search": 0.10,
        "quit_job": -0.15,
    },
    DriveType.WEALTH: {
        "work": 0.25,
        "rest": -0.05,
        "learn": 0.10,
        "waste_time": -0.25,
        "job_search": 0.15,
        "quit_job": -0.20,
    },
    DriveType.SOCIAL: {
        "work": 0.0,
        "rest": 0.10,
        "learn": 0.05,
        "waste_time": 0.10,
        "job_search": 0.05,
        "quit_job": 0.0,
    },
    DriveType.GROWTH: {
        "work": 0.10,
        "rest": -0.05,
        "learn": 0.30,
        "waste_time": -0.15,
        "job_search": 0.05,
        "quit_job": -0.05,
    },
}


@dataclass
class AgentDrives:
    """
    Agent's life motivations derived from personality.
    Primary drive is strongest, secondary provides nuance.
    """
    primary: DriveType
    secondary: DriveType
    drive_strength: float = 0.7  # How strongly drives affect decisions

    # Satisfaction tracking
    primary_satisfaction: float = 50.0   # 0-100
    secondary_satisfaction: float = 50.0

    @classmethod
    def from_personality(cls, personality: "Personality") -> "AgentDrives":
        """Derive drives from personality traits."""
        # Calculate drive scores
        scores = {
            DriveType.SECURITY: (
                (1 - personality.optimism) * 0.3 +
                personality.discipline * 0.3 +
                (1 - personality.ambition) * 0.2 +
                random.gauss(0, 0.1)
            ),
            DriveType.STATUS: (
                personality.ambition * 0.5 +
                personality.discipline * 0.2 +
                random.gauss(0, 0.1)
            ),
            DriveType.WEALTH: (
                personality.greed * 0.5 +
                personality.discipline * 0.2 +
                random.gauss(0, 0.1)
            ),
            DriveType.SOCIAL: (
                personality.optimism * 0.3 +
                (1 - personality.discipline) * 0.2 +
                (1 - personality.greed) * 0.2 +
                random.gauss(0, 0.1)
            ),
            DriveType.GROWTH: (
                personality.curiosity * 0.5 +
                personality.ambition * 0.2 +
                random.gauss(0, 0.1)
            ),
        }

        # Sort by score
        sorted_drives = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        primary = sorted_drives[0][0]
        secondary = sorted_drives[1][0]

        # Drive strength based on how differentiated the scores are
        strength = 0.5 + (sorted_drives[0][1] - sorted_drives[2][1]) * 0.3
        strength = max(0.4, min(0.9, strength))

        return cls(primary=primary, secondary=secondary, drive_strength=strength)

    def get_action_modifier(self, action: str) -> float:
        """
        Get utility modifier for an action based on drives.
        Returns value to ADD to base utility.
        """
        primary_pref = DRIVE_ACTION_PREFERENCES.get(self.primary, {}).get(action, 0)
        secondary_pref = DRIVE_ACTION_PREFERENCES.get(self.secondary, {}).get(action, 0)

        modifier = (
            primary_pref * self.drive_strength * 0.7 +
            secondary_pref * self.drive_strength * 0.3
        )

        return modifier

    def update_satisfaction(
        self,
        action: str,
        success: bool,
        money_change: float = 0,
        skill_change: float = 0,
        reputation_change: float = 0,
    ) -> None:
        """Update drive satisfaction based on outcomes."""
        # Primary drive satisfaction
        if self.primary == DriveType.WEALTH:
            if money_change > 20:
                self.primary_satisfaction = min(100, self.primary_satisfaction + 3)
            elif money_change < -20:
                self.primary_satisfaction = max(0, self.primary_satisfaction - 2)

        elif self.primary == DriveType.GROWTH:
            if skill_change > 0:
                self.primary_satisfaction = min(100, self.primary_satisfaction + skill_change * 0.5)
            if action == "learn" and success:
                self.primary_satisfaction = min(100, self.primary_satisfaction + 2)

        elif self.primary == DriveType.STATUS:
            if reputation_change > 0:
                self.primary_satisfaction = min(100, self.primary_satisfaction + reputation_change * 0.3)
            if action == "work" and success:
                self.primary_satisfaction = min(100, self.primary_satisfaction + 1)

        elif self.primary == DriveType.SECURITY:
            if action == "work" and success:
                self.primary_satisfaction = min(100, self.primary_satisfaction + 2)
            if money_change < -30:
                self.primary_satisfaction = max(0, self.primary_satisfaction - 3)

        elif self.primary == DriveType.SOCIAL:
            # Social satisfaction updated by social module
            pass

        # Natural decay toward neutral
        self.primary_satisfaction += (50 - self.primary_satisfaction) * 0.02
        self.secondary_satisfaction += (50 - self.secondary_satisfaction) * 0.02

    def get_mood_modifier(self) -> float:
        """Get mood modifier based on drive satisfaction."""
        avg_satisfaction = (self.primary_satisfaction + self.secondary_satisfaction) / 2
        # -5 to +5 based on satisfaction
        return (avg_satisfaction - 50) / 10

    def describe(self) -> str:
        """Human-readable drive description."""
        drive_names = {
            DriveType.SECURITY: "pencari keamanan",
            DriveType.STATUS: "pencari status",
            DriveType.WEALTH: "pencari kekayaan",
            DriveType.SOCIAL: "pencari koneksi",
            DriveType.GROWTH: "pencari ilmu",
        }
        return f"{drive_names[self.primary]} (sekunder: {self.secondary.value})"

    def to_dict(self) -> dict:
        return {
            "primary": self.primary.value,
            "secondary": self.secondary.value,
            "drive_strength": round(self.drive_strength, 3),
            "primary_satisfaction": round(self.primary_satisfaction, 1),
            "secondary_satisfaction": round(self.secondary_satisfaction, 1),
        }
