"""
UNDERWORLD v0.1 - Memory System
Short-term and long-term memory with emotional weighting.
"""
from dataclasses import dataclass, field
from collections import deque
from enum import Enum
from typing import List, Optional
from .config import config


class EventType(Enum):
    """Types of events that can be remembered."""
    ACTION = "action"
    JOB_CHANGE = "job_change"
    MOOD_SWING = "mood_swing"
    MILESTONE = "milestone"
    FINANCIAL = "financial"
    LEARNING = "learning"


@dataclass
class Memory:
    """A single memory entry."""
    day: int
    event_type: EventType
    description: str
    emotional_weight: float  # -1 to 1, negative = bad, positive = good
    details: dict = field(default_factory=dict)

    def __post_init__(self):
        self.emotional_weight = max(-1.0, min(1.0, self.emotional_weight))

    def is_significant(self) -> bool:
        """Check if this memory is significant enough for long-term storage."""
        return abs(self.emotional_weight) >= config.LONG_TERM_MEMORY_THRESHOLD

    def to_dict(self) -> dict:
        return {
            "day": self.day,
            "event_type": self.event_type.value,
            "description": self.description,
            "emotional_weight": round(self.emotional_weight, 2),
            "details": self.details,
        }


class MemorySystem:
    """
    Dual memory system with short-term and long-term storage.
    Memories influence future decisions through mood and bias adjustments.
    """

    def __init__(self):
        self.short_term: deque[Memory] = deque(maxlen=config.SHORT_TERM_MEMORY_SIZE)
        self.long_term: List[Memory] = []
        self._recent_emotional_sum: float = 0.0

    def add_memory(self, memory: Memory) -> None:
        """
        Add a memory to the system.
        Automatically stores significant memories in long-term.
        """
        self.short_term.append(memory)
        self._update_emotional_sum()

        if memory.is_significant():
            self.long_term.append(memory)

    def create_and_add(
        self,
        day: int,
        event_type: EventType,
        description: str,
        emotional_weight: float,
        details: Optional[dict] = None,
    ) -> Memory:
        """Create a memory and add it to the system."""
        memory = Memory(
            day=day,
            event_type=event_type,
            description=description,
            emotional_weight=emotional_weight,
            details=details or {},
        )
        self.add_memory(memory)
        return memory

    def _update_emotional_sum(self) -> None:
        """Update the cached emotional sum from short-term memories."""
        self._recent_emotional_sum = sum(m.emotional_weight for m in self.short_term)

    def get_recent_mood_bias(self) -> float:
        """
        Get a mood bias based on recent memories.
        Returns -1 to 1, affects decision-making.
        """
        if not self.short_term:
            return 0.0

        # Average emotional weight, decayed by recency
        total = 0.0
        weight_sum = 0.0

        for i, memory in enumerate(reversed(list(self.short_term))):
            recency_weight = 1.0 / (1 + i * 0.1)  # More recent = more weight
            total += memory.emotional_weight * recency_weight
            weight_sum += recency_weight

        if weight_sum == 0:
            return 0.0

        return max(-1.0, min(1.0, total / weight_sum))

    def get_action_memory_bias(self, action: str) -> float:
        """
        Get a bias for an action based on past memories.
        Positive memories with similar actions increase likelihood.
        """
        relevant_memories = [
            m for m in self.short_term
            if m.details.get("action") == action
        ]

        if not relevant_memories:
            return 0.0

        # Average emotional weight of memories related to this action
        avg_weight = sum(m.emotional_weight for m in relevant_memories) / len(relevant_memories)

        return avg_weight * 0.5  # Scale down the effect

    def count_event_type(self, event_type: EventType, in_long_term: bool = False) -> int:
        """Count memories of a specific type."""
        source = self.long_term if in_long_term else list(self.short_term)
        return sum(1 for m in source if m.event_type == event_type)

    def get_recent_memories(self, count: int = 5) -> List[Memory]:
        """Get the most recent memories."""
        return list(self.short_term)[-count:]

    def get_significant_memories(self) -> List[Memory]:
        """Get all long-term memories."""
        return self.long_term.copy()

    def summarize_life(self) -> str:
        """Generate a summary of significant life events."""
        if not self.long_term:
            return "No significant events yet."

        highlights = []
        for memory in self.long_term[-5:]:  # Last 5 significant events
            highlights.append(f"Day {memory.day}: {memory.description}")

        return " | ".join(highlights)

    def to_dict(self) -> dict:
        """Convert memory system to dictionary for serialization."""
        return {
            "short_term": [m.to_dict() for m in self.short_term],
            "long_term": [m.to_dict() for m in self.long_term],
            "recent_mood_bias": round(self.get_recent_mood_bias(), 3),
        }
