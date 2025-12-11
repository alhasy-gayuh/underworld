"""
UNDERWORLD v0.1 - Goals and Needs System
Evaluates agent needs and returns normalized urgency scores.
Includes debt-driven survival mode and economic pressure.
"""
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from .config import config

if TYPE_CHECKING:
    from .state import State, DebtLevel
    from .personality import Personality


class NeedType(Enum):
    """Types of needs agents can have."""
    SURVIVAL = "survival"      # Energy needs
    SECURITY = "security"      # Money/stability needs
    GROWTH = "growth"          # Skill/advancement needs


@dataclass
class NeedScore:
    """A need with its urgency score (0-1, higher = more urgent)."""
    need_type: NeedType
    urgency: float

    def __post_init__(self):
        self.urgency = max(0.0, min(1.0, self.urgency))


class Goals:
    """
    Evaluates agent needs and calculates urgency scores.
    Goal weights are influenced by personality.
    In survival mode (severe debt), security dominates all other needs.
    """

    def __init__(self, personality: "Personality"):
        self.personality = personality

        # Calculate goal weights based on personality
        self.security_weight = 0.35 + personality.greed * 0.35
        self.growth_weight = 0.2 + personality.curiosity * 0.25 + personality.ambition * 0.15
        self.survival_weight = 1.0 - (personality.discipline * 0.2)

        # Normalize weights
        total = self.security_weight + self.growth_weight + self.survival_weight
        self.security_weight /= total
        self.growth_weight /= total
        self.survival_weight /= total

    def evaluate_needs(self, state: "State") -> dict[NeedType, float]:
        """
        Evaluate all needs and return normalized 0-1 urgency scores.
        Higher score = more urgent need.
        """
        base_needs = {
            NeedType.SURVIVAL: self._evaluate_survival(state),
            NeedType.SECURITY: self._evaluate_security(state),
            NeedType.GROWTH: self._evaluate_growth(state),
        }

        # In survival mode (severe/critical debt), security DOMINATES
        if state.is_severely_in_debt:
            # Suppress growth need, amplify security
            base_needs[NeedType.GROWTH] *= 0.2
            base_needs[NeedType.SECURITY] = min(1.0, base_needs[NeedType.SECURITY] * 1.5)

        return base_needs

    def _evaluate_survival(self, state: "State") -> float:
        """
        Survival need based on energy.
        Low energy = high urgency.
        """
        urgency = 1.0 - (state.energy / 100.0)

        # Exponential curve - urgency spikes when very low
        if state.energy < 30:
            urgency = 0.7 + (30 - state.energy) / 100.0

        # Exhaustion is critical
        if state.energy < 15:
            urgency = 0.9 + (15 - state.energy) / 150.0

        return max(0.0, min(1.0, urgency))

    def _evaluate_security(self, state: "State") -> float:
        """
        Security need based on money and job stability.
        Debt creates exponentially increasing urgency.
        """
        # Money component with debt levels
        if state.money >= config.DEBT_THRESHOLD_CRITICAL:
            if state.money < config.DEBT_THRESHOLD_SEVERE:
                # Critical debt - maximum urgency
                money_urgency = 1.0
            elif state.money < config.DEBT_THRESHOLD_MODERATE:
                # Severe debt
                money_urgency = 0.95
            elif state.money < config.DEBT_THRESHOLD_MILD:
                # Moderate debt
                money_urgency = 0.85
            elif state.money < 0:
                # Mild debt
                money_urgency = 0.75
            elif state.money < 50:
                money_urgency = 0.5 + (50 - state.money) / 100
            elif state.money < 150:
                money_urgency = 0.25 + (150 - state.money) / 400
            else:
                money_urgency = max(0.05, 0.25 - (state.money - 150) / 1000)
        else:
            # Below critical threshold
            money_urgency = 1.0

        # Job component - unemployment is stressful
        job_urgency = 0.0
        if not state.is_employed:
            # Urgency increases with days unemployed
            job_urgency = min(0.8, 0.4 + state.days_unemployed * 0.05)

        # Combine with personality weight (greedy people feel it more)
        urgency = (money_urgency * 0.65 + job_urgency * 0.35) * (1 + self.personality.greed * 0.2)

        return max(0.0, min(1.0, urgency))

    def _evaluate_growth(self, state: "State") -> float:
        """
        Growth need based on skill level and ambition.
        Lower skill + high ambition = high urgency.
        Growth is SUPPRESSED when in financial distress.
        """
        # Base skill deficit
        skill_urgency = 1.0 - (state.skill / 100.0)

        # Ambitious and curious people want growth more
        ambition_modifier = 0.5 + self.personality.ambition * 0.5
        curiosity_modifier = 0.5 + self.personality.curiosity * 0.5

        urgency = skill_urgency * ambition_modifier * curiosity_modifier

        # High skill = lower growth need
        if state.skill > 70:
            urgency *= 0.5

        # Financial distress suppresses growth need (survival first)
        if state.is_in_debt:
            debt_suppression = 1.0 - (state.debt_stress_level * 0.7)
            urgency *= debt_suppression

        # Unemployment suppresses growth (need job first)
        if not state.is_employed:
            urgency *= 0.6

        return max(0.0, min(1.0, urgency))

    def get_action_need_score(self, action: str, state: "State") -> float:
        """
        Calculate how well an action addresses current needs.
        Returns 0-1 score. Changes based on financial situation.
        """
        needs = self.evaluate_needs(state)

        # Dynamic action-need mapping based on situation
        action_need_map = self._get_situational_action_map(state)

        action_scores = action_need_map.get(action, {})

        # Calculate weighted score based on need urgency
        score = 0.0
        for need_type, need_urgency in needs.items():
            action_contribution = action_scores.get(need_type, 0.0)
            weight = getattr(self, f"{need_type.value}_weight", 0.33)
            score += need_urgency * action_contribution * weight

        # Normalize to 0-1
        return max(0.0, min(1.0, (score + 0.5)))

    def _get_situational_action_map(self, state: "State") -> dict:
        """Get action-need mapping adjusted for current situation."""

        # Base mappings
        action_need_map = {
            "work": {
                NeedType.SECURITY: 0.85,
                NeedType.SURVIVAL: -0.2,
                NeedType.GROWTH: 0.15,
            },
            "rest": {
                NeedType.SURVIVAL: 0.85,
                NeedType.SECURITY: -0.1,  # Rest doesn't help security
                NeedType.GROWTH: -0.1,
            },
            "learn": {
                NeedType.GROWTH: 0.9,
                NeedType.SURVIVAL: -0.15,
                NeedType.SECURITY: 0.25,  # Long-term payoff
            },
            "waste_time": {
                NeedType.SURVIVAL: 0.2,
                NeedType.SECURITY: -0.4,  # Waste time hurts security
                NeedType.GROWTH: -0.3,
            },
            "job_search": {
                NeedType.SECURITY: 0.8,
                NeedType.SURVIVAL: -0.1,
                NeedType.GROWTH: 0.1,
            },
            "quit_job": {
                NeedType.SURVIVAL: 0.1,
                NeedType.SECURITY: -0.8,  # Quitting REALLY hurts security
                NeedType.GROWTH: 0.0,
            },
        }

        # Situational adjustments
        if state.is_in_debt:
            # Work becomes more attractive when in debt
            action_need_map["work"][NeedType.SECURITY] = 0.95
            # Job search becomes critical when unemployed and in debt
            if not state.is_employed:
                action_need_map["job_search"][NeedType.SECURITY] = 0.95
            # Waste time becomes very unappealing
            action_need_map["waste_time"][NeedType.SECURITY] = -0.6
            # Rest is only for energy, not security
            action_need_map["rest"][NeedType.SECURITY] = -0.15

        if state.is_severely_in_debt:
            # Quit becomes almost unthinkable
            action_need_map["quit_job"][NeedType.SECURITY] = -1.0
            # Learn is a luxury
            action_need_map["learn"][NeedType.GROWTH] = 0.3

        return action_need_map

    def describe_priorities(self, state: "State") -> str:
        """Describe current goal priorities."""
        needs = self.evaluate_needs(state)
        sorted_needs = sorted(needs.items(), key=lambda x: x[1], reverse=True)

        descriptions = []
        for need_type, urgency in sorted_needs:
            if urgency > 0.8:
                level = "CRITICAL"
            elif urgency > 0.6:
                level = "high"
            elif urgency > 0.4:
                level = "moderate"
            else:
                level = "low"
            descriptions.append(f"{need_type.value}: {level} ({urgency:.2f})")

        # Add survival mode indicator
        if state.is_severely_in_debt:
            descriptions.insert(0, "⚠️ SURVIVAL MODE")

        return " | ".join(descriptions)
