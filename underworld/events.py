"""
UNDERWORLD v0.2 - Events Module
World-level events that affect all agents.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable, TYPE_CHECKING
from enum import Enum
import random

if TYPE_CHECKING:
    from .economy import EconomyState


class EventType(Enum):
    """Types of world events."""
    # Economic events
    ECONOMIC_BOOM = "economic_boom"
    RECESSION = "recession"
    INFLATION_SPIKE = "inflation_spike"

    # Social events
    FESTIVAL = "festival"
    COMMUNITY_CRISIS = "community_crisis"
    SOCIAL_MOVEMENT = "social_movement"

    # Opportunity events
    RARE_OPPORTUNITY = "rare_opportunity"
    SKILL_WORKSHOP = "skill_workshop"
    JOB_FAIR = "job_fair"

    # Challenge events
    MARKET_CRASH = "market_crash"
    LAYOFFS = "layoffs"

    # Neutral/flavor
    SEASONAL = "seasonal"


@dataclass
class WorldEvent:
    """A world event that affects the simulation."""
    event_type: EventType
    name: str
    description: str
    duration: int                   # Days the event lasts
    magnitude: float = 1.0          # Event intensity

    # Effects
    economy_effects: Dict[str, float] = field(default_factory=dict)
    agent_effects: Dict[str, float] = field(default_factory=dict)

    # State
    days_active: int = 0
    is_active: bool = True
    affected_agents: List[int] = field(default_factory=list)

    def tick(self) -> bool:
        """Advance event by one day. Returns True if event ended."""
        self.days_active += 1
        if self.days_active >= self.duration:
            self.is_active = False
            return True
        return False

    def to_dict(self) -> dict:
        return {
            "type": self.event_type.value,
            "name": self.name,
            "description": self.description,
            "duration": self.duration,
            "days_active": self.days_active,
            "is_active": self.is_active,
            "magnitude": self.magnitude,
        }


# Event templates
EVENT_TEMPLATES: Dict[EventType, Dict] = {
    EventType.ECONOMIC_BOOM: {
        "name": "Booming Ekonomi",
        "description": "Ekonomi sedang naik! Peluang kerja meningkat.",
        "duration": (5, 10),
        "economy_effects": {"job_market": 0.2, "opportunity": 0.15},
        "agent_effects": {"mood": 5},
        "rarity": 0.03,
    },
    EventType.RECESSION: {
        "name": "Resesi Ringan",
        "description": "Ekonomi melambat. Pekerjaan sulit didapat.",
        "duration": (5, 12),
        "economy_effects": {"job_market": -0.15, "inflation": 0.05},
        "agent_effects": {"mood": -3},
        "rarity": 0.025,
    },
    EventType.FESTIVAL: {
        "name": "Festival Kota",
        "description": "Suasana meriah! Semua orang lebih bahagia.",
        "duration": (2, 4),
        "economy_effects": {"opportunity": 0.1},
        "agent_effects": {"mood": 8, "social_energy": 15},
        "rarity": 0.04,
    },
    EventType.RARE_OPPORTUNITY: {
        "name": "Kesempatan Langka",
        "description": "Peluang bisnis besar muncul!",
        "duration": (1, 3),
        "economy_effects": {"opportunity": 0.3},
        "agent_effects": {"confidence": 5},
        "rarity": 0.02,
    },
    EventType.SKILL_WORKSHOP: {
        "name": "Workshop Gratis",
        "description": "Workshop skill gratis tersedia.",
        "duration": (2, 5),
        "economy_effects": {},
        "agent_effects": {"skill_bonus": 3},
        "rarity": 0.035,
    },
    EventType.JOB_FAIR: {
        "name": "Job Fair",
        "description": "Banyak perusahaan membuka lowongan.",
        "duration": (2, 4),
        "economy_effects": {"job_market": 0.25},
        "agent_effects": {"confidence": 3},
        "rarity": 0.03,
    },
    EventType.LAYOFFS: {
        "name": "Gelombang PHK",
        "description": "Beberapa perusahaan melakukan PHK.",
        "duration": (3, 7),
        "economy_effects": {"job_market": -0.2},
        "agent_effects": {"mood": -5, "confidence": -5},
        "rarity": 0.02,
    },
    EventType.INFLATION_SPIKE: {
        "name": "Kenaikan Harga",
        "description": "Harga kebutuhan pokok naik.",
        "duration": (4, 8),
        "economy_effects": {"inflation": 0.12},
        "agent_effects": {"mood": -2},
        "rarity": 0.025,
    },
    EventType.SEASONAL: {
        "name": "Pergantian Musim",
        "description": "Cuaca berubah, rutinitas sedikit terganggu.",
        "duration": (3, 5),
        "economy_effects": {},
        "agent_effects": {"energy": -5},
        "rarity": 0.05,
    },
}


class EventManager:
    """Manages world events throughout the simulation."""

    def __init__(self, event_frequency: float = 0.08):
        self.event_frequency = event_frequency  # Chance per day for new event
        self.active_events: List[WorldEvent] = []
        self.event_history: List[WorldEvent] = []
        self.days_since_last_event: int = 0
        self.min_days_between_events: int = 5

    def check_for_new_event(self, day: int, economy: Optional["EconomyState"] = None) -> Optional[WorldEvent]:
        """
        Check if a new event should occur.
        Returns new event if one triggers.
        """
        self.days_since_last_event += 1

        # Minimum cooldown between events
        if self.days_since_last_event < self.min_days_between_events:
            return None

        # Don't stack too many events
        if len(self.active_events) >= 2:
            return None

        # Check if any event triggers
        for event_type, template in EVENT_TEMPLATES.items():
            # Skip if same type already active
            if any(e.event_type == event_type for e in self.active_events):
                continue

            # Check rarity
            rarity = template.get("rarity", 0.02)
            if random.random() > rarity:
                continue

            # Event triggers!
            duration_range = template.get("duration", (3, 7))
            duration = random.randint(duration_range[0], duration_range[1])

            event = WorldEvent(
                event_type=event_type,
                name=template["name"],
                description=template["description"],
                duration=duration,
                magnitude=random.uniform(0.8, 1.2),
                economy_effects=dict(template.get("economy_effects", {})),
                agent_effects=dict(template.get("agent_effects", {})),
            )

            self.active_events.append(event)
            self.days_since_last_event = 0

            return event

        return None

    def tick_events(self) -> List[WorldEvent]:
        """
        Advance all active events by one day.
        Returns list of events that ended.
        """
        ended_events = []

        for event in self.active_events[:]:
            if event.tick():
                ended_events.append(event)
                self.active_events.remove(event)
                self.event_history.append(event)

        return ended_events

    def get_combined_economy_effects(self) -> Dict[str, float]:
        """Get combined economy effects from all active events."""
        combined = {"job_market": 0, "inflation": 0, "opportunity": 0}

        for event in self.active_events:
            for key, value in event.economy_effects.items():
                if key in combined:
                    combined[key] += value * event.magnitude

        return combined

    def get_combined_agent_effects(self) -> Dict[str, float]:
        """Get combined agent effects from all active events."""
        combined = {}

        for event in self.active_events:
            for key, value in event.agent_effects.items():
                if key in combined:
                    combined[key] += value * event.magnitude
                else:
                    combined[key] = value * event.magnitude

        return combined

    def get_active_event_names(self) -> List[str]:
        """Get names of all active events."""
        return [e.name for e in self.active_events]

    def describe_current_state(self) -> str:
        """Human-readable current event state."""
        if not self.active_events:
            return "Tidak ada event khusus."

        names = [e.name for e in self.active_events]
        return f"Event aktif: {', '.join(names)}"

    def to_dict(self) -> dict:
        return {
            "active_events": [e.to_dict() for e in self.active_events],
            "total_events": len(self.event_history),
            "days_since_last": self.days_since_last_event,
        }
