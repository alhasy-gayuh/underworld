"""
UNDERWORLD v0.2 - Agent
Main Agent class composing all systems including v0.2 features.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict
import random

from .personality import Personality
from .state import State
from .goals import Goals
from .memory import MemorySystem, EventType
from .decisions import DecisionEngine, DecisionResult
from .actions import ActionSystem, ActionResult
from .config import config

# v0.2 imports
from .drives import AgentDrives
from .emotions import EmotionalState
from .economy import SpendingBehavior
from .narrative import NarrativeGenerator, NarrativeTrigger, detect_narrative_triggers


# Name generator
FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Quinn", "Avery",
    "Sage", "River", "Phoenix", "Rowan", "Blake", "Cameron", "Dakota", "Emery",
    "Finley", "Gray", "Harper", "Indigo", "Jules", "Kai", "Logan", "Max",
    "Nico", "Ocean", "Parker", "Ray", "Sam", "Tatum", "Val", "Winter",
    "Marcus", "Elena", "David", "Sophie", "James", "Olivia", "Lucas", "Emma",
    "William", "Ava", "Henry", "Mia", "Benjamin", "Charlotte", "Leo", "Amelia",
    "Andi", "Rina", "Budi", "Siti", "Dimas", "Putri", "Arief", "Maya",
]


@dataclass
class Agent:
    """
    A living agent in the UNDERWORLD simulation.
    v0.2: Includes drives, emotions, spending behavior, and narrative.
    """
    id: int
    name: str
    personality: Personality
    state: State
    goals: Goals
    memory: MemorySystem
    decision_engine: DecisionEngine
    action_system: ActionSystem

    # v0.2 systems
    drives: AgentDrives = field(default_factory=lambda: AgentDrives.from_personality(Personality.generate_random()))
    emotions: EmotionalState = field(default_factory=EmotionalState)
    spending: SpendingBehavior = field(default_factory=SpendingBehavior)
    narrative: Optional[NarrativeGenerator] = None

    # Tracking
    days_lived: int = 0
    total_earnings: float = 0.0
    actions_taken: List[str] = field(default_factory=list)
    was_in_debt: bool = False
    was_wealthy: bool = False

    @classmethod
    def create(cls, agent_id: int, name: Optional[str] = None) -> "Agent":
        """Factory method to create a new agent with random personality."""
        if name is None:
            name = random.choice(FIRST_NAMES)

        personality = Personality.generate_random()
        state = State()
        memory = MemorySystem()
        goals = Goals(personality)
        decision_engine = DecisionEngine(personality, goals, memory)
        action_system = ActionSystem(personality)

        # v0.2 systems
        drives = AgentDrives.from_personality(personality)
        emotions = EmotionalState()
        spending = SpendingBehavior.from_personality(
            personality.discipline,
            personality.greed,
            personality.optimism,
        )
        narrative = NarrativeGenerator(name)

        agent = cls(
            id=agent_id,
            name=name,
            personality=personality,
            state=state,
            goals=goals,
            memory=memory,
            decision_engine=decision_engine,
            action_system=action_system,
            drives=drives,
            emotions=emotions,
            spending=spending,
            narrative=narrative,
        )

        # Initial memory
        memory.create_and_add(
            day=0,
            event_type=EventType.MILESTONE,
            description=f"Started life as a {personality.describe()} individual",
            emotional_weight=0.5,
            details={"event": "birth", "drive": drives.primary.value},
        )

        return agent

    def live_day(self, day: int, economy_modifier: float = 1.0, luck_factor: float = 1.0) -> ActionResult:
        """
        Live one day: decide, act, update state.
        v0.2: Applies economy modifiers and updates emotions.
        """
        self.days_lived = day

        # Save old state for narrative detection
        old_state_dict = self.state.to_dict()

        # Natural daily decay
        self.state.daily_decay()
        self.emotions.daily_decay()

        # Cost of living with economy and spending modifiers
        base_cost = self.state.get_cost_of_living()
        adjusted_cost = base_cost * economy_modifier * self.spending.get_cost_modifier()

        # TUNED: Unemployed pay less (70% of normal)
        if not self.state.is_employed:
            adjusted_cost *= config.UNEMPLOYED_COST_MULTIPLIER

        self.state.apply_changes(money_delta=-adjusted_cost)

        # Update spending behavior based on experience
        if not self.was_in_debt and self.state.is_in_debt:
            self.spending.learn_from_experience(went_into_debt=True, became_wealthy=False)
            self.was_in_debt = True
        if not self.was_wealthy and self.state.money > 300:
            self.spending.learn_from_experience(went_into_debt=False, became_wealthy=True)
            self.was_wealthy = True

        # Make decision with v0.2 modifiers
        decision = self._make_decision()

        # Perform the action
        result = self.action_system.execute(
            action=decision.chosen_action,
            state=self.state,
            memory=self.memory,
            day=day,
        )

        # Apply luck factor to earnings
        if result.state_changes.get("money"):
            old_money, new_money = result.state_changes["money"]
            if new_money > old_money:
                earnings = new_money - old_money
                luck_adjusted = earnings * luck_factor
                self.state.money += (luck_adjusted - earnings)  # Apply luck difference
                self.total_earnings += luck_adjusted

        # Update emotions based on outcome
        narrative_trigger = self.emotions.record_outcome(
            action=decision.chosen_action,
            success=result.success,
            impact=abs(result.emotional_weight),
        )

        # Update drives satisfaction
        money_change = self.state.money - old_state_dict.get("money", 0)
        skill_change = self.state.skill - old_state_dict.get("skill", 0)
        rep_change = self.state.reputation - old_state_dict.get("reputation", 0)
        self.drives.update_satisfaction(
            action=decision.chosen_action,
            success=result.success,
            money_change=money_change,
            skill_change=skill_change,
            reputation_change=rep_change,
        )

        # Track actions
        self.actions_taken.append(decision.chosen_action)

        # Generate narratives
        self._generate_narratives(day, old_state_dict, result)

        # Check for mood events
        self._check_mood_events(day)

        return result

    def _make_decision(self) -> DecisionResult:
        """Make a decision using v0.2 modifiers."""
        decision = self.decision_engine.decide(self.state)

        # v0.2: Apply drive and emotion modifiers to utility
        # (These are now applied in the updated decision engine)

        return decision

    def get_decision_modifiers(self) -> Dict[str, float]:
        """Get v0.2 decision modifiers for the decision engine."""
        return {
            "confidence": self.emotions.get_confidence_modifier(),
            "drive": 0,  # Calculated per-action in decision engine
            "social": 0,  # Updated by social network
        }

    def _generate_narratives(
        self,
        day: int,
        old_state: Dict,
        result: ActionResult,
    ) -> None:
        """Generate narrative entries based on events."""
        if not self.narrative or not config.NARRATIVE_LOG_ENABLED:
            return

        new_state = self.state.to_dict()

        # Detect triggers
        triggers = detect_narrative_triggers(
            agent_name=self.name,
            day=day,
            old_state=old_state,
            new_state=new_state,
            action=result.action,
            success=result.success,
            emotions=self.emotions,
        )

        for trigger, importance, kwargs in triggers:
            self.narrative.generate(day, trigger, importance, **kwargs)

    def _check_mood_events(self, day: int) -> None:
        """Check and record significant mood changes."""
        if self.state.mood < 20:
            significant = self.memory.get_significant_memories()
            should_log = (
                self.memory.count_event_type(EventType.MOOD_SWING) == 0 or
                (significant and day - significant[-1].day > 5)
            )
            if should_log:
                self.memory.create_and_add(
                    day=day,
                    event_type=EventType.MOOD_SWING,
                    description="Feeling very low",
                    emotional_weight=-0.6,
                )
        elif self.state.mood > config.MOOD_EXTREME_HAPPY_THRESHOLD:
            recent_happy = [m for m in self.memory.get_recent_memories(10)
                           if "happy" in m.description.lower()]
            if not recent_happy:
                self.memory.create_and_add(
                    day=day,
                    event_type=EventType.MOOD_SWING,
                    description="Feeling extremely happy!",
                    emotional_weight=0.7,
                )

    def get_summary(self) -> str:
        """Get a comprehensive summary of the agent's life."""
        lines = [
            f"=== {self.name} (Agent #{self.id}) ===",
            f"Personality: {self.personality.describe()}",
            f"Drive: {self.drives.describe()}",
            f"Emotional state: {self.emotions.describe()}",
            f"Spending style: {self.spending.describe()}",
            f"Current state: {self.state.describe()}",
            f"Days lived: {self.days_lived}",
            f"Total earnings: ${self.total_earnings:.2f}",
            "",
            f"Goal priorities: {self.goals.describe_priorities(self.state)}",
        ]

        if self.narrative:
            lines.append("")
            lines.append(f"Life story: {self.narrative.get_life_story()}")

        return "\n".join(lines)

    def _summarize_actions(self) -> str:
        """Summarize action distribution."""
        if not self.actions_taken:
            return "No actions taken yet"

        from collections import Counter
        counts = Counter(self.actions_taken)
        total = len(self.actions_taken)

        parts = []
        for action, count in counts.most_common():
            pct = count / total * 100
            parts.append(f"{action}: {count} ({pct:.0f}%)")

        return ", ".join(parts)

    def to_dict(self) -> dict:
        """Convert agent to dictionary for serialization."""
        data = {
            "id": self.id,
            "name": self.name,
            "days_lived": self.days_lived,
            "total_earnings": round(self.total_earnings, 2),
            "personality": self.personality.to_dict(),
            "state": self.state.to_dict(),
            "memory": self.memory.to_dict(),
            "action_history": self.actions_taken[-30:],
            # v0.2
            "drives": self.drives.to_dict(),
            "emotions": self.emotions.to_dict(),
            "spending": self.spending.to_dict(),
        }

        if self.narrative:
            data["narrative"] = self.narrative.to_dict()

        return data
