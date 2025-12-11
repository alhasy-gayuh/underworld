"""
UNDERWORLD v0.1 - Actions System
Balanced economy update: better job search rates, productive mood bonuses,
stricter quit penalties, and natural archetype emergence.
"""
from dataclasses import dataclass
from typing import Tuple, Optional
import random

from .config import config
from .state import State, JobLevel
from .memory import MemorySystem, EventType
from .personality import Personality


@dataclass
class ActionResult:
    """Result of performing an action."""
    action: str
    success: bool
    description: str
    state_changes: dict
    emotional_weight: float
    special_event: Optional[str] = None


class ActionSystem:
    """
    Handles action execution and effects.
    Balanced for social mobility and varied outcomes.
    """

    def __init__(self, personality: Personality):
        self.personality = personality

    def execute(
        self,
        action: str,
        state: State,
        memory: MemorySystem,
        day: int,
    ) -> ActionResult:
        """Execute an action and return the result."""
        method = getattr(self, f"_do_{action}", None)
        if method is None:
            return ActionResult(
                action=action,
                success=False,
                description=f"Unknown action: {action}",
                state_changes={},
                emotional_weight=0,
            )

        result = method(state, day)

        # Update rest streak tracking
        if action == "rest":
            state.consecutive_rest_days += 1
        else:
            state.consecutive_rest_days = 0

        # Record to memory
        memory.create_and_add(
            day=day,
            event_type=EventType.ACTION,
            description=result.description,
            emotional_weight=result.emotional_weight,
            details={"action": action, "changes": result.state_changes},
        )

        # Record special events
        if result.special_event:
            memory.create_and_add(
                day=day,
                event_type=self._get_special_event_type(result.special_event),
                description=result.special_event,
                emotional_weight=result.emotional_weight * 1.5,
                details={"action": action},
            )

        return result

    def _get_special_event_type(self, event: str) -> EventType:
        """Determine event type for special events."""
        event_lower = event.lower()
        if "job" in event_lower or "promot" in event_lower or "quit" in event_lower:
            return EventType.JOB_CHANGE
        elif "skill" in event_lower or "learn" in event_lower:
            return EventType.LEARNING
        elif "money" in event_lower or "earn" in event_lower or "debt" in event_lower:
            return EventType.FINANCIAL
        else:
            return EventType.MILESTONE

    def _apply_base_effects(self, action: str, state: State) -> dict:
        """Apply base effects from config and return changes."""
        effects = config.ACTION_EFFECTS.get(action, {})
        return state.apply_changes(
            energy_delta=effects.get("energy", 0),
            money_delta=effects.get("money", 0),
            mood_delta=effects.get("mood", 0),
            skill_delta=effects.get("skill", 0),
            reputation_delta=effects.get("reputation", 0),
        )

    def _do_work(self, state: State, day: int) -> ActionResult:
        """Work at current job - provides purpose and income."""
        if not state.is_employed:
            return ActionResult(
                action="work",
                success=False,
                description="Can't work without a job",
                state_changes={},
                emotional_weight=-0.1,
            )

        # Calculate wage with skill bonus
        wage = state.get_wage()

        # Apply base effects
        base_changes = self._apply_base_effects("work", state)

        # Add wage
        wage_change = state.apply_changes(money_delta=wage)
        base_changes.update(wage_change)

        # Productive action mood bonus + personality variance
        mood_bonus = config.WORK_MOOD_BONUS + (self.personality.discipline * 5) + random.gauss(0, 2)

        # Extra relief when working while in debt (doing something about it)
        if state.is_in_debt:
            mood_bonus += config.WORK_DEBT_MOOD_RELIEF

        state.apply_changes(mood_delta=mood_bonus)

        # Promotion chance - balanced for achievability
        special_event = None
        if state.skill > 50 and state.reputation > 40:
            promotion_chance = 0.02  # Base 2%
            promotion_chance += (state.skill - 50) / 400  # Up to +12.5%
            promotion_chance += (state.reputation - 40) / 400  # Up to +15%
            promotion_chance *= (1 + self.personality.ambition * 0.3)

            # Penalty for excessive resting
            if state.consecutive_rest_days > 0:
                promotion_chance *= max(0.4, 1.0 - state.consecutive_rest_days * config.REST_PROMOTION_CHANCE_PENALTY)

            if random.random() < promotion_chance:
                if state.promote():
                    special_event = f"Got promoted to {state.job.value}!"

        description = f"Worked as {state.job.value}, earned ${wage:.0f}"
        emotional_weight = 0.2 + (self.personality.discipline * 0.1)

        if special_event:
            emotional_weight = 0.85

        return ActionResult(
            action="work",
            success=True,
            description=description,
            state_changes=base_changes,
            emotional_weight=emotional_weight,
            special_event=special_event,
        )

    def _do_rest(self, state: State, day: int) -> ActionResult:
        """Rest and recover energy - necessary but shouldn't be overused."""
        changes = self._apply_base_effects("rest", state)

        # Extra recovery if very tired
        if state.energy < 25:
            bonus = state.apply_changes(energy_delta=10, mood_delta=2)
            changes.update(bonus)

        # Optimistic people enjoy rest slightly more
        mood_bonus = self.personality.optimism * 2
        state.apply_changes(mood_delta=mood_bonus)

        # Rest streak penalty (lazy reputation)
        special_event = None
        if state.consecutive_rest_days >= config.REST_STREAK_PENALTY_THRESHOLD:
            rep_penalty = config.REST_REPUTATION_PENALTY
            state.apply_changes(reputation_delta=-rep_penalty)

            if state.consecutive_rest_days == config.REST_STREAK_PENALTY_THRESHOLD:
                special_event = "Getting a reputation for laziness..."

        description = "Rested and recovered energy"
        emotional_weight = 0.1 if state.is_tired else 0.02

        if special_event:
            emotional_weight = -0.2

        return ActionResult(
            action="rest",
            success=True,
            description=description,
            state_changes=changes,
            emotional_weight=emotional_weight,
            special_event=special_event,
        )

    def _do_learn(self, state: State, day: int) -> ActionResult:
        """Learn new skills - investment in future."""
        if state.money < 6:
            return ActionResult(
                action="learn",
                success=False,
                description="Can't afford to learn",
                state_changes={},
                emotional_weight=-0.1,
            )

        changes = self._apply_base_effects("learn", state)

        # Curious people learn faster
        skill_bonus = config.LEARN_SKILL_GAIN_CURIOSITY_BONUS * self.personality.curiosity
        state.apply_changes(skill_delta=skill_bonus)

        # Productive action mood bonus
        mood_bonus = config.LEARN_MOOD_BONUS + (self.personality.curiosity * 3)
        state.apply_changes(mood_delta=mood_bonus)

        special_event = None
        total_skill_gain = config.LEARN_SKILL_GAIN_BASE + skill_bonus

        # Milestone events
        if state.skill >= 50 and state.skill - total_skill_gain < 50:
            special_event = "Became skilled! (skill 50+)"
        elif state.skill >= 75 and state.skill - total_skill_gain < 75:
            special_event = "Became highly skilled! (skill 75+)"

        description = f"Spent time learning (skill now {state.skill:.0f})"
        emotional_weight = 0.3 + self.personality.curiosity * 0.2

        if special_event:
            emotional_weight = 0.75

        return ActionResult(
            action="learn",
            success=True,
            description=description,
            state_changes=changes,
            emotional_weight=emotional_weight,
            special_event=special_event,
        )

    def _do_waste_time(self, state: State, day: int) -> ActionResult:
        """Waste time - short-term mood boost, long-term consequences."""
        if state.money < 15:
            return ActionResult(
                action="waste_time",
                success=False,
                description="Can't afford to waste time",
                state_changes={},
                emotional_weight=-0.1,
            )

        changes = self._apply_base_effects("waste_time", state)

        # Undisciplined people enjoy it more
        mood_bonus = (1 - self.personality.discipline) * 6
        state.apply_changes(mood_delta=mood_bonus)

        # Post-activity guilt for disciplined people
        if self.personality.discipline > 0.6:
            state.apply_changes(mood_delta=-4)

        description = "Wasted time on unproductive activities"
        emotional_weight = 0.05 - (self.personality.discipline * 0.2)

        return ActionResult(
            action="waste_time",
            success=True,
            description=description,
            state_changes=changes,
            emotional_weight=emotional_weight,
        )

    def _do_job_search(self, state: State, day: int) -> ActionResult:
        """Search for a job - BALANCED for realistic success rates."""
        if state.is_employed:
            return ActionResult(
                action="job_search",
                success=False,
                description="Already employed",
                state_changes={},
                emotional_weight=0,
            )

        changes = self._apply_base_effects("job_search", state)

        # ========== TUNED SUCCESS CALCULATION ==========
        # Target: 40-50% failure rate for average agents

        # Base chance (25%)
        success_chance = config.JOB_SEARCH_BASE_CHANCE

        # Skill helps directly: skill * 0.003 (skill 20 = +6%, skill 40 = +12%)
        skill_bonus = state.skill * config.JOB_SEARCH_SKILL_FACTOR
        success_chance += skill_bonus

        # Reputation is important (up to +25%)
        reputation_factor = (state.reputation / 100) * config.JOB_SEARCH_REPUTATION_FACTOR
        success_chance += reputation_factor

        # Ambition/effort bonus
        ambition_bonus = self.personality.ambition * config.JOB_SEARCH_AMBITION_FACTOR
        success_chance += ambition_bonus

        # Desperation bonus - trying harder when in debt
        if state.is_in_debt:
            success_chance += config.JOB_SEARCH_DESPERATION_BONUS

        # PITY BONUS: after 3+ consecutive job search failures
        if state.days_unemployed >= 3:
            pity_multiplier = min(1.0, (state.days_unemployed - 2) * 0.05)
            success_chance += config.JOB_SEARCH_PITY_BONUS * pity_multiplier

        # Penalties (reduced)
        if state.is_severely_in_debt:
            success_chance -= config.JOB_SEARCH_SEVERE_DEBT_PENALTY
        elif state.is_in_debt:
            success_chance -= config.JOB_SEARCH_DEBT_PENALTY

        # Quit history penalty
        if state.has_quit_recently:
            success_chance -= config.QUIT_JOB_FUTURE_SEARCH_PENALTY
        if state.times_quit > 0:
            success_chance -= min(0.08, state.times_quit * 0.02)

        # Bad reputation penalty
        if state.has_bad_reputation:
            success_chance *= 0.6  # Less harsh

        # Floor at small chance (everyone can try)
        success_chance = max(0.08, min(0.80, success_chance))

        special_event = None
        emotional_weight = -0.08  # TUNED: less stressful

        # Long unemployment compounds stress (less harsh)
        if state.days_unemployed > 15:
            emotional_weight -= 0.05

        if random.random() < success_chance:
            # Got a job! Level depends on skill and reputation
            if state.skill >= 65 and state.reputation >= 45:
                state.job = JobLevel.SKILLED_WORKER
            else:
                state.job = JobLevel.WORKER

            special_event = f"Found a job as {state.job.value}!"
            emotional_weight = 0.9

            # Big mood boost - relief scales with desperation
            mood_boost = config.JOB_FOUND_MOOD_BONUS + min(10, state.days_unemployed)
            state.apply_changes(mood_delta=mood_boost)

        description = "Searched for jobs" + (" - success!" if special_event else " - no luck")

        return ActionResult(
            action="job_search",
            success=special_event is not None,
            description=description,
            state_changes=changes,
            emotional_weight=emotional_weight,
            special_event=special_event,
        )

    def _do_quit_job(self, state: State, day: int) -> ActionResult:
        """Quit current job - VERY strict consequences."""
        if not state.is_employed:
            return ActionResult(
                action="quit_job",
                success=False,
                description="No job to quit",
                state_changes={},
                emotional_weight=0,
            )

        old_job = state.job.value

        # Apply harsh base effects
        changes = self._apply_base_effects("quit_job", state)

        # Additional penalties
        state.apply_changes(
            reputation_delta=-config.QUIT_JOB_REPUTATION_PENALTY,
            mood_delta=-config.QUIT_JOB_MOOD_PENALTY,
            energy_delta=-config.QUIT_JOB_ENERGY_PENALTY,
        )

        state.job = JobLevel.UNEMPLOYED
        state.days_since_quit = 0  # Reset cooldown
        state.times_quit += 1  # Track for future job search penalty

        # Mostly anxiety, small relief for optimists
        anxiety_factor = -15 + (self.personality.optimism * 8)
        state.apply_changes(mood_delta=anxiety_factor)

        description = f"Quit job as {old_job} - facing uncertainty"
        emotional_weight = -0.6 + (self.personality.optimism * 0.15)
        special_event = f"Quit job as {old_job}"

        return ActionResult(
            action="quit_job",
            success=True,
            description=description,
            state_changes=changes,
            emotional_weight=emotional_weight,
            special_event=special_event,
        )
