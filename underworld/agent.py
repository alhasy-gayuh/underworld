"""
UNDERWORLD v0.1 - Agent
Main Agent class composing all systems.
"""
from dataclasses import dataclass, field
from typing import List, Optional
import random

from .personality import Personality
from .state import State
from .goals import Goals
from .memory import MemorySystem, EventType
from .decisions import DecisionEngine, DecisionResult
from .actions import ActionSystem, ActionResult
from .config import config


# Name generator
FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Quinn", "Avery",
    "Sage", "River", "Phoenix", "Rowan", "Blake", "Cameron", "Dakota", "Emery",
    "Finley", "Gray", "Harper", "Indigo", "Jules", "Kai", "Logan", "Max",
    "Nico", "Ocean", "Parker", "Ray", "Sam", "Tatum", "Val", "Winter",
    "Marcus", "Elena", "David", "Sophie", "James", "Olivia", "Lucas", "Emma",
    "William", "Ava", "Henry", "Mia", "Benjamin", "Charlotte", "Leo", "Amelia",
]


@dataclass
class Agent:
    """
    A living agent in the UNDERWORLD simulation.
    Composes personality, state, goals, memory, and decision systems.
    """
    id: int
    name: str
    personality: Personality
    state: State
    goals: Goals
    memory: MemorySystem
    decision_engine: DecisionEngine
    action_system: ActionSystem

    # Tracking
    days_lived: int = 0
    total_earnings: float = 0.0
    actions_taken: List[str] = field(default_factory=list)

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

        agent = cls(
            id=agent_id,
            name=name,
            personality=personality,
            state=state,
            goals=goals,
            memory=memory,
            decision_engine=decision_engine,
            action_system=action_system,
        )

        # Initial memory
        memory.create_and_add(
            day=0,
            event_type=EventType.MILESTONE,
            description=f"Started life as a {personality.describe()} individual",
            emotional_weight=0.5,
            details={"event": "birth"},
        )

        return agent

    def live_day(self, day: int) -> ActionResult:
        """
        Live one day: decide, act, and update state.
        Returns the action result.
        """
        self.days_lived = day

        # Natural daily decay
        self.state.daily_decay()

        # Cost of living (varies by job level)
        cost_of_living = self.state.get_cost_of_living()
        self.state.apply_changes(money_delta=-cost_of_living)

        # Make a decision
        decision = self.decision_engine.decide(self.state)

        # Perform the action
        result = self.action_system.execute(
            action=decision.chosen_action,
            state=self.state,
            memory=self.memory,
            day=day,
        )

        # Track
        self.actions_taken.append(decision.chosen_action)
        if result.state_changes.get("money"):
            old_money, new_money = result.state_changes["money"]
            if new_money > old_money:
                self.total_earnings += (new_money - old_money)

        # Check for mood swings
        self._check_mood_events(day)

        return result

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
            # Don't spam happy events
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
            f"Current state: {self.state.describe()}",
            f"Days lived: {self.days_lived}",
            f"Total earnings: ${self.total_earnings:.2f}",
            "",
            f"Goal priorities: {self.goals.describe_priorities(self.state)}",
            "",
            f"Life highlights: {self.memory.summarize_life()}",
            "",
            f"Action history: {self._summarize_actions()}",
        ]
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
        return {
            "id": self.id,
            "name": self.name,
            "days_lived": self.days_lived,
            "total_earnings": round(self.total_earnings, 2),
            "personality": self.personality.to_dict(),
            "state": self.state.to_dict(),
            "memory": self.memory.to_dict(),
            "action_history": self.actions_taken,
        }
