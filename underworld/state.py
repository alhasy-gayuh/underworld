"""
UNDERWORLD v0.1 - Agent State
Mutable internal state: money, energy, mood, skill, job, reputation.
Includes debt stress mechanics and tracking.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from .config import config


class JobLevel(Enum):
    """Job progression levels."""
    UNEMPLOYED = "unemployed"
    WORKER = "worker"
    SKILLED_WORKER = "skilled_worker"
    PROFESSIONAL = "professional"

    def next_level(self) -> Optional["JobLevel"]:
        """Get the next job level, or None if at max."""
        levels = list(JobLevel)
        idx = levels.index(self)
        if idx < len(levels) - 1:
            return levels[idx + 1]
        return None

    def prev_level(self) -> Optional["JobLevel"]:
        """Get the previous job level, or None if at min."""
        levels = list(JobLevel)
        idx = levels.index(self)
        if idx > 0:
            return levels[idx - 1]
        return None


class DebtLevel(Enum):
    """Debt severity levels."""
    NONE = "none"
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    CRITICAL = "critical"


@dataclass
class State:
    """
    Agent's mutable internal state.
    All bounded values are clamped automatically.
    Includes tracking for behavioral patterns.
    """
    money: float = field(default_factory=lambda: config.STARTING_MONEY)
    energy: float = 70.0
    mood: float = 50.0  # Neutral starting mood
    skill: float = 10.0
    reputation: float = 50.0
    job: JobLevel = JobLevel.UNEMPLOYED

    # Tracking for realism
    consecutive_rest_days: int = 0
    days_since_quit: int = 999  # Large number = can quit
    days_unemployed: int = 0
    total_days_in_debt: int = 0
    times_quit: int = 0  # Track quit history for job search penalty

    def _clamp(self, value: float, min_val: float, max_val: float) -> float:
        """Clamp value to range."""
        return max(min_val, min(max_val, value))

    def apply_changes(
        self,
        energy_delta: float = 0,
        money_delta: float = 0,
        mood_delta: float = 0,
        skill_delta: float = 0,
        reputation_delta: float = 0,
    ) -> dict:
        """
        Apply changes to state and return what actually changed.
        Values are clamped to their bounds.
        Applies debt penalties to energy recovery and skill growth.
        """
        changes = {}

        # Apply debt penalty to energy recovery
        if energy_delta > 0 and self.is_in_debt:
            energy_delta *= config.DEBT_ENERGY_RECOVERY_PENALTY

        # Apply debt penalty to skill growth
        if skill_delta > 0 and self.debt_level in (DebtLevel.SEVERE, DebtLevel.CRITICAL):
            skill_delta *= config.DEBT_SKILL_GROWTH_PENALTY

        old_energy = self.energy
        self.energy = self._clamp(
            self.energy + energy_delta,
            config.MIN_ENERGY,
            config.MAX_ENERGY
        )
        if self.energy != old_energy:
            changes["energy"] = (old_energy, self.energy)

        old_money = self.money
        self.money += money_delta  # Money can go negative (debt)
        if self.money != old_money:
            changes["money"] = (old_money, self.money)

        old_mood = self.mood
        # Diminishing returns on mood recovery above threshold
        if mood_delta > 0 and self.mood > config.MOOD_RECOVERY_DIMINISHING_THRESHOLD:
            mood_delta *= config.MOOD_RECOVERY_DIMINISHING_FACTOR

        self.mood = self._clamp(
            self.mood + mood_delta,
            config.MIN_MOOD,
            config.MAX_MOOD
        )
        if self.mood != old_mood:
            changes["mood"] = (old_mood, self.mood)

        old_skill = self.skill
        self.skill = self._clamp(
            self.skill + skill_delta,
            config.MIN_SKILL,
            config.MAX_SKILL
        )
        if self.skill != old_skill:
            changes["skill"] = (old_skill, self.skill)

        old_reputation = self.reputation
        self.reputation = self._clamp(
            self.reputation + reputation_delta,
            config.MIN_REPUTATION,
            config.MAX_REPUTATION
        )
        if self.reputation != old_reputation:
            changes["reputation"] = (old_reputation, self.reputation)

        return changes

    def daily_decay(self) -> None:
        """Apply natural daily decay to energy and mood, plus situational penalties."""
        base_mood_decay = config.DAILY_MOOD_DECAY
        base_energy_decay = config.DAILY_ENERGY_DECAY
        reputation_decay = 0.0

        # Unemployment stress
        if not self.is_employed:
            self.days_unemployed += 1
            base_mood_decay += config.UNEMPLOYMENT_MOOD_PENALTY
        else:
            self.days_unemployed = 0

        # Exhaustion makes mood drop faster
        if self.energy < 20:
            base_mood_decay += config.EXHAUSTION_MOOD_PENALTY

        # Debt stress
        debt_level = self.debt_level
        if debt_level == DebtLevel.MILD:
            base_mood_decay += config.DEBT_MOOD_PENALTY_MILD
        elif debt_level == DebtLevel.MODERATE:
            base_mood_decay += config.DEBT_MOOD_PENALTY_MODERATE
        elif debt_level == DebtLevel.SEVERE:
            base_mood_decay += config.DEBT_MOOD_PENALTY_SEVERE
            reputation_decay += config.DEBT_REPUTATION_PENALTY_SEVERE
        elif debt_level == DebtLevel.CRITICAL:
            base_mood_decay += config.DEBT_MOOD_PENALTY_CRITICAL
            reputation_decay += config.DEBT_REPUTATION_PENALTY_CRITICAL

        # Track debt days
        if self.is_in_debt:
            self.total_days_in_debt += 1

        # Increment quit cooldown
        self.days_since_quit += 1

        self.apply_changes(
            energy_delta=-base_energy_decay,
            mood_delta=-base_mood_decay,
            reputation_delta=-reputation_decay
        )

    def get_wage(self) -> float:
        """Calculate current wage based on job and skill."""
        base_wage = config.JOB_WAGES.get(self.job.value, 0)
        # Formula: wage = base * (1 + skill/100) for strong skill payoff
        skill_bonus = 1.0 + (self.skill / 100.0) * config.SKILL_WAGE_BONUS
        return base_wage * skill_bonus

    def get_cost_of_living(self) -> float:
        """Get cost of living based on job level."""
        if self.job == JobLevel.PROFESSIONAL:
            return config.COST_OF_LIVING_PROFESSIONAL
        elif self.job == JobLevel.SKILLED_WORKER:
            return config.COST_OF_LIVING_SKILLED
        elif self.job == JobLevel.WORKER:
            return config.COST_OF_LIVING_WORKER
        else:
            return config.COST_OF_LIVING_UNEMPLOYED

    @property
    def has_quit_recently(self) -> bool:
        """Check if agent quit a job recently (affects job search)."""
        return self.days_since_quit < config.QUIT_JOB_COOLDOWN_DAYS * 2

    def promote(self) -> bool:
        """Try to promote to next job level. Returns success."""
        next_job = self.job.next_level()
        if next_job:
            self.job = next_job
            return True
        return False

    def demote(self) -> bool:
        """Demote to previous job level. Returns success."""
        prev_job = self.job.prev_level()
        if prev_job:
            self.job = prev_job
            return True
        return False

    # ========== Debt Properties ==========
    @property
    def debt_level(self) -> DebtLevel:
        """Get current debt severity level."""
        if self.money >= 0:
            return DebtLevel.NONE
        elif self.money >= config.DEBT_THRESHOLD_MILD:
            return DebtLevel.NONE  # Minor negative is still "none"
        elif self.money >= config.DEBT_THRESHOLD_MODERATE:
            return DebtLevel.MILD
        elif self.money >= config.DEBT_THRESHOLD_SEVERE:
            return DebtLevel.MODERATE
        elif self.money >= config.DEBT_THRESHOLD_CRITICAL:
            return DebtLevel.SEVERE
        else:
            return DebtLevel.CRITICAL

    @property
    def is_in_debt(self) -> bool:
        return self.money < 0

    @property
    def is_severely_in_debt(self) -> bool:
        return self.debt_level in (DebtLevel.SEVERE, DebtLevel.CRITICAL)

    @property
    def debt_stress_level(self) -> float:
        """Returns 0-1 stress level based on debt."""
        if self.money >= 0:
            return 0.0
        # Normalize debt to 0-1 range (critical at -800 = 1.0)
        return min(1.0, abs(self.money) / abs(config.DEBT_THRESHOLD_CRITICAL))

    # ========== Derived Properties ==========
    @property
    def is_tired(self) -> bool:
        return self.energy < 30

    @property
    def is_exhausted(self) -> bool:
        return self.energy < 15

    @property
    def is_broke(self) -> bool:
        return self.money < 0

    @property
    def is_poor(self) -> bool:
        return self.money < 50

    @property
    def is_happy(self) -> bool:
        return self.mood > 70

    @property
    def is_sad(self) -> bool:
        return self.mood < 30

    @property
    def is_employed(self) -> bool:
        return self.job != JobLevel.UNEMPLOYED

    @property
    def is_skilled(self) -> bool:
        return self.skill > 50

    @property
    def has_good_reputation(self) -> bool:
        return self.reputation > 70

    @property
    def has_bad_reputation(self) -> bool:
        return self.reputation < 30

    @property
    def can_quit_job(self) -> bool:
        """Check if agent can quit (cooldown check)."""
        return self.days_since_quit >= config.QUIT_JOB_COOLDOWN_DAYS

    @property
    def is_resting_too_much(self) -> bool:
        """Check if agent has been resting excessively."""
        return self.consecutive_rest_days >= config.REST_STREAK_PENALTY_THRESHOLD

    def describe(self) -> str:
        """Get a human-readable state description."""
        debt_indicator = ""
        if self.debt_level == DebtLevel.MILD:
            debt_indicator = " 💸"
        elif self.debt_level == DebtLevel.MODERATE:
            debt_indicator = " 💸💸"
        elif self.debt_level == DebtLevel.SEVERE:
            debt_indicator = " 💸💸💸"
        elif self.debt_level == DebtLevel.CRITICAL:
            debt_indicator = " 🔥DEBT"

        parts = [
            f"${self.money:.0f}{debt_indicator}",
            f"⚡{self.energy:.0f}%",
            f"😊{self.mood:.0f}%",
            f"📚{self.skill:.0f}",
            f"⭐{self.reputation:.0f}",
            f"💼{self.job.value}",
        ]
        return " | ".join(parts)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "money": round(self.money, 2),
            "energy": round(self.energy, 1),
            "mood": round(self.mood, 1),
            "skill": round(self.skill, 1),
            "reputation": round(self.reputation, 1),
            "job": self.job.value,
            "debt_level": self.debt_level.value,
            "days_unemployed": self.days_unemployed,
            "total_days_in_debt": self.total_days_in_debt,
        }
