"""
UNDERWORLD v0.1 - Decision Engine
Probabilistic decision-making using linear weighted utility.
Includes survival mode logic and harsher state modifiers.
"""
from dataclasses import dataclass
from typing import List, Dict, Tuple, TYPE_CHECKING
import random
import math

from .config import config
from .memory import MemorySystem

if TYPE_CHECKING:
    from .personality import Personality
    from .state import State
    from .goals import Goals


@dataclass
class DecisionResult:
    """Result of a decision with reasoning trace."""
    chosen_action: str
    confidence: float
    reasoning: str
    all_utilities: Dict[str, float]


class DecisionEngine:
    """
    Probabilistic decision-making engine.
    Uses linear weighted utility: personality + need + memory + noise
    In survival mode, needs dominate and risk-taking is reduced.
    """

    AVAILABLE_ACTIONS = ["work", "rest", "learn", "waste_time", "job_search", "quit_job"]

    def __init__(
        self,
        personality: "Personality",
        goals: "Goals",
        memory: MemorySystem,
    ):
        self.personality = personality
        self.goals = goals
        self.memory = memory

    def decide(self, state: "State") -> DecisionResult:
        """
        Make a decision based on current state.
        Returns chosen action with reasoning.
        """
        # Get available actions (filtered by requirements)
        available = self._get_available_actions(state)

        if not available:
            # Fallback to rest if nothing available
            return DecisionResult(
                chosen_action="rest",
                confidence=1.0,
                reasoning="No other options available",
                all_utilities={"rest": 1.0},
            )

        # Calculate utility for each action
        utilities = {}
        for action in available:
            utilities[action] = self._calculate_utility(action, state)

        # Adjust temperature based on stress level (more stressed = more deterministic)
        base_temperature = 0.5
        if state.is_severely_in_debt:
            temperature = 0.25  # Much more deterministic in crisis
        elif state.is_in_debt:
            temperature = 0.35
        else:
            temperature = base_temperature

        # Apply softmax to get probabilities
        probabilities = self._softmax(utilities, temperature)

        # Sample action based on probabilities
        chosen_action = self._weighted_random_choice(probabilities)

        # Calculate confidence as the probability of chosen action
        confidence = probabilities[chosen_action]

        # Generate reasoning
        reasoning = self._generate_reasoning(chosen_action, utilities, state)

        return DecisionResult(
            chosen_action=chosen_action,
            confidence=confidence,
            reasoning=reasoning,
            all_utilities=utilities,
        )

    def _get_available_actions(self, state: "State") -> List[str]:
        """Filter actions by their requirements."""
        available = []

        for action in self.AVAILABLE_ACTIONS:
            if self._can_do_action(action, state):
                available.append(action)

        return available

    def _can_do_action(self, action: str, state: "State") -> bool:
        """Check if an action is available given current state."""
        if action == "work":
            return state.is_employed and state.energy >= 10
        elif action == "learn":
            # Allow learning unless in severe/critical debt (strivers can still learn)
            if state.is_severely_in_debt:
                return False
            return state.money >= 6 and state.energy >= 8
        elif action == "waste_time":
            # Need positive money to waste time
            if state.money < 15:
                return False
            return True
        elif action == "job_search":
            return not state.is_employed and state.energy >= 5
        elif action == "quit_job":
            # Must be employed AND can quit (cooldown check)
            if not state.is_employed:
                return False
            if not state.can_quit_job:
                return False
            # Can't quit if in severe debt
            if state.is_severely_in_debt:
                return False
            return True
        elif action == "rest":
            return True  # Always available

        return True

    def _calculate_utility(self, action: str, state: "State") -> float:
        """
        Calculate utility score using linear weighted formula:
        utility = w1*personality + w2*need + w3*memory + noise
        """
        # 1. Personality score (0-1)
        personality_score = self.personality.get_action_affinity(action)

        # 2. Need score (0-1)
        need_score = self.goals.get_action_need_score(action, state)

        # 3. Memory bias (-0.5 to 0.5)
        memory_bias = self.memory.get_action_memory_bias(action)
        mood_bias = self.memory.get_recent_mood_bias()
        memory_score = 0.5 + (memory_bias + mood_bias * 0.3) / 2
        memory_score = max(0.0, min(1.0, memory_score))

        # 4. Noise (reduced when in survival mode)
        noise_scale = 0.1
        if state.is_severely_in_debt:
            noise_scale = 0.03  # Less randomness in crisis
        elif state.is_in_debt:
            noise_scale = 0.06
        noise = random.gauss(0, noise_scale)

        # Adjust weights based on survival mode
        if state.is_severely_in_debt:
            # In crisis: needs dominate, personality matters less
            weight_personality = config.WEIGHT_PERSONALITY * 0.5
            weight_need = config.WEIGHT_NEED * 1.4
            weight_memory = config.WEIGHT_MEMORY * 0.7
        else:
            weight_personality = config.WEIGHT_PERSONALITY
            weight_need = config.WEIGHT_NEED
            weight_memory = config.WEIGHT_MEMORY

        # Linear combination
        utility = (
            weight_personality * personality_score +
            weight_need * need_score +
            weight_memory * memory_score +
            config.WEIGHT_NOISE * noise
        )

        # State-based modifiers (multiplicative adjustments)
        utility = self._apply_state_modifiers(utility, action, state)

        return utility

    def _apply_state_modifiers(self, utility: float, action: str, state: "State") -> float:
        """Apply state-based modifiers to utility."""

        # ========== Exhaustion modifiers ==========
        if state.is_exhausted:
            if action == "rest":
                utility *= 1.8  # Desperately need rest
            elif action in ["work", "learn"]:
                utility *= 0.3  # Can barely function
        elif state.is_tired:
            if action == "rest":
                utility *= 1.3
            elif action in ["work", "learn"]:
                utility *= 0.7

        # ========== Financial stress modifiers ==========
        if state.is_severely_in_debt:
            # CRITICAL DEBT - Survival mode
            if action == "work":
                utility *= 1.8  # Work is essential
            elif action == "job_search":
                utility *= 2.0  # Getting a job is critical
            elif action == "learn":
                utility *= 0.3  # Luxury we can't afford
            elif action == "quit_job":
                utility *= 0.1  # Almost unthinkable
            elif action == "rest":
                utility *= 0.6  # Only rest if truly exhausted
        elif state.is_in_debt:
            # IN DEBT - Prioritize income
            if action == "work":
                utility *= 1.5
            elif action == "job_search":
                utility *= 1.6
            elif action in ["waste_time"]:
                utility *= 0.2
            elif action == "learn":
                utility *= 0.5
            elif action == "quit_job":
                utility *= 0.3
        elif state.is_poor:
            # LOW ON MONEY - Be careful
            if action == "work":
                utility *= 1.2
            elif action == "waste_time":
                utility *= 0.5
            elif action == "quit_job":
                utility *= 0.6

        # ========== Mood modifiers (reduced impact in crisis) ==========
        if not state.is_severely_in_debt:
            if state.is_sad:
                if action == "rest":
                    utility *= 1.1
                elif action == "work":
                    utility *= 0.9

        # ========== Reputation modifiers ==========
        if state.has_bad_reputation:
            if action == "job_search":
                utility *= 0.6  # Less hopeful about job search
            if action == "quit_job":
                utility *= 0.5  # Can't afford more reputation damage

        # ========== Rest streak penalty ==========
        if state.is_resting_too_much and action == "rest":
            utility *= 0.7  # Discourage excessive resting

        # ========== Quit job additional penalties ==========
        if action == "quit_job":
            # Base discouragement
            utility *= 0.6
            # Even more if not optimistic
            if self.personality.optimism < 0.5:
                utility *= 0.7

        return utility

    def _softmax(self, utilities: Dict[str, float], temperature: float = 0.5) -> Dict[str, float]:
        """
        Apply softmax to convert utilities to probabilities.
        Lower temperature = more deterministic.
        """
        # Shift utilities to prevent overflow
        max_util = max(utilities.values())
        shifted = {k: v - max_util for k, v in utilities.items()}

        # Calculate exponentials
        exp_utils = {k: math.exp(v / temperature) for k, v in shifted.items()}

        # Normalize
        total = sum(exp_utils.values())
        if total == 0:
            # Equal probability fallback
            n = len(utilities)
            return {k: 1.0 / n for k in utilities}

        return {k: v / total for k, v in exp_utils.items()}

    def _weighted_random_choice(self, probabilities: Dict[str, float]) -> str:
        """Choose an action based on probability weights."""
        actions = list(probabilities.keys())
        weights = [probabilities[a] for a in actions]

        return random.choices(actions, weights=weights, k=1)[0]

    def _generate_reasoning(
        self,
        chosen_action: str,
        utilities: Dict[str, float],
        state: "State"
    ) -> str:
        """Generate a human-readable reasoning for the decision."""
        sorted_utils = sorted(utilities.items(), key=lambda x: x[1], reverse=True)
        top_action, top_util = sorted_utils[0]

        reasons = []

        # Survival mode indicator
        if state.is_severely_in_debt:
            reasons.append("SURVIVAL MODE")
        elif state.is_in_debt:
            reasons.append("in debt")

        # Personality influence
        affinity = self.personality.get_action_affinity(chosen_action)
        if affinity > 0.6:
            reasons.append("fits personality")

        # Need influence
        if state.is_exhausted:
            reasons.append("exhausted" if chosen_action == "rest" else "despite exhaustion")
        elif state.is_tired:
            reasons.append("tired" if chosen_action == "rest" else "despite tiredness")

        if not state.is_employed and chosen_action == "job_search":
            reasons.append("need a job")

        # Memory influence
        mood_bias = self.memory.get_recent_mood_bias()
        if mood_bias < -0.3:
            reasons.append("stressed")
        elif mood_bias > 0.3 and not state.is_in_debt:
            reasons.append("optimistic")

        if not reasons:
            reasons.append("seemed best")

        if chosen_action != top_action:
            reasons.append(f"over {top_action}")

        return f"Chose '{chosen_action}' ({', '.join(reasons)})"
