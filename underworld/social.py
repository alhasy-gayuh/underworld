"""
UNDERWORLD v0.2 - Social Module
Relationships between agents with influence effects.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
import random


class RelationshipType(Enum):
    """Types of relationships."""
    STRANGER = "stranger"
    ACQUAINTANCE = "acquaintance"
    FRIEND = "friend"
    CLOSE_FRIEND = "close_friend"
    RIVAL = "rival"


@dataclass
class Relationship:
    """A relationship between two agents."""
    other_id: int
    other_name: str
    affinity: float = 0.0           # -1.0 (rival) to 1.0 (close friend)
    influence: float = 0.1          # How much they affect decisions
    interactions: int = 0           # Total interaction count
    last_interaction_day: int = 0

    def get_type(self) -> RelationshipType:
        """Get relationship type based on affinity (TUNED thresholds)."""
        if self.affinity > 0.5:
            return RelationshipType.CLOSE_FRIEND
        elif self.affinity > 0.08:  # TUNED: from 0.3 to 0.08
            return RelationshipType.FRIEND
        elif self.affinity > 0.02:
            return RelationshipType.ACQUAINTANCE
        elif self.affinity < -0.05:  # TUNED: from -0.3 to -0.05
            return RelationshipType.RIVAL
        else:
            return RelationshipType.STRANGER

    def interact(self, day: int, positive: bool = True) -> float:
        """
        Record an interaction and adjust relationship.
        Returns affinity change. (TUNED: faster affinity gain)
        """
        self.interactions += 1
        self.last_interaction_day = day

        # Affinity change (TUNED: +0.03 to +0.07 positive)
        if positive:
            change = random.uniform(0.03, 0.07)  # TUNED from 0.02-0.08
        else:
            change = random.uniform(-0.06, -0.02)  # Less harsh negative

        old_affinity = self.affinity
        self.affinity = max(-1.0, min(1.0, self.affinity + change))

        # Influence grows with positive interactions
        if positive and self.affinity > 0:
            self.influence = min(0.5, self.influence + 0.015)  # TUNED faster

        return self.affinity - old_affinity

    def decay(self, current_day: int) -> None:
        """Relationship decay over time without interaction."""
        days_since = current_day - self.last_interaction_day
        if days_since > 10:
            decay_rate = 0.002 * (days_since - 10)
            # Affinity decays toward 0
            if self.affinity > 0:
                self.affinity = max(0, self.affinity - decay_rate)
            elif self.affinity < 0:
                self.affinity = min(0, self.affinity + decay_rate * 0.5)

    def to_dict(self) -> dict:
        return {
            "other_id": self.other_id,
            "other_name": self.other_name,
            "affinity": round(self.affinity, 3),
            "influence": round(self.influence, 3),
            "type": self.get_type().value,
            "interactions": self.interactions,
        }


@dataclass
class SocialState:
    """Individual agent's social state."""
    agent_id: int
    relationships: Dict[int, Relationship] = field(default_factory=dict)
    social_energy: float = 50.0     # 0-100, affects social interactions
    loneliness: float = 0.0         # 0-100, increases without social contact

    MAX_RELATIONSHIPS: int = 8

    def add_relationship(self, other_id: int, other_name: str, initial_affinity: float = 0.0) -> bool:
        """Add a new relationship if capacity allows."""
        if other_id in self.relationships:
            return True

        if len(self.relationships) >= self.MAX_RELATIONSHIPS:
            # Remove weakest relationship to make room
            weakest = min(self.relationships.values(),
                         key=lambda r: abs(r.affinity) + r.influence)
            if abs(weakest.affinity) < 0.2:
                del self.relationships[weakest.other_id]
            else:
                return False

        self.relationships[other_id] = Relationship(
            other_id=other_id,
            other_name=other_name,
            affinity=initial_affinity,
        )
        return True

    def get_friends(self) -> List[Relationship]:
        """Get all friends (affinity > 0.08, TUNED)."""
        return [r for r in self.relationships.values() if r.affinity > 0.08]

    def get_rivals(self) -> List[Relationship]:
        """Get all rivals (affinity < -0.05, TUNED)."""
        return [r for r in self.relationships.values() if r.affinity < -0.05]

    def get_mood_modifier(self) -> float:
        """
        Get mood modifier from social relationships.
        Friends boost mood, rivals reduce it, loneliness hurts.
        """
        friends = self.get_friends()
        rivals = self.get_rivals()

        friend_boost = sum(r.affinity * r.influence for r in friends)
        rival_penalty = sum(abs(r.affinity) * r.influence * 0.5 for r in rivals)
        loneliness_penalty = self.loneliness / 50  # 0-2 penalty

        return friend_boost - rival_penalty - loneliness_penalty

    def get_motivation_modifier(self) -> float:
        """Get motivation modifier from social influence."""
        friends = self.get_friends()
        rivals = self.get_rivals()

        # Friends motivate
        friend_motivation = len(friends) * 0.03
        # Rivals also motivate (competition)
        rival_motivation = len(rivals) * 0.02

        return friend_motivation + rival_motivation

    def daily_update(self, current_day: int, had_social_interaction: bool) -> None:
        """Daily social state update."""
        # Decay all relationships
        for rel in self.relationships.values():
            rel.decay(current_day)

        # Update loneliness
        if had_social_interaction:
            self.loneliness = max(0, self.loneliness - 15)
            self.social_energy = max(0, self.social_energy - 10)  # Interactions cost energy
        else:
            self.loneliness = min(100, self.loneliness + 3)
            self.social_energy = min(100, self.social_energy + 5)  # Recover alone

    def describe(self) -> str:
        friends = len(self.get_friends())
        rivals = len(self.get_rivals())

        desc = f"{friends} teman"
        if rivals > 0:
            desc += f", {rivals} rival"

        if self.loneliness > 50:
            desc += " (kesepian)"

        return desc

    def to_dict(self) -> dict:
        return {
            "relationships": [r.to_dict() for r in self.relationships.values()],
            "social_energy": round(self.social_energy, 1),
            "loneliness": round(self.loneliness, 1),
            "num_friends": len(self.get_friends()),
            "num_rivals": len(self.get_rivals()),
        }


class SocialNetwork:
    """
    Global social network managing all agent relationships.
    """
    def __init__(self):
        self.agent_socials: Dict[int, SocialState] = {}
        self.interaction_log: List[Tuple[int, int, int, bool]] = []  # (day, a1, a2, positive)

    def register_agent(self, agent_id: int) -> SocialState:
        """Register a new agent in the network."""
        if agent_id not in self.agent_socials:
            self.agent_socials[agent_id] = SocialState(agent_id=agent_id)
        return self.agent_socials[agent_id]

    def get_social_state(self, agent_id: int) -> Optional[SocialState]:
        """Get agent's social state."""
        return self.agent_socials.get(agent_id)

    def create_interaction(
        self,
        day: int,
        agent1_id: int,
        agent1_name: str,
        agent2_id: int,
        agent2_name: str,
        positive: bool = True,
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Create an interaction between two agents.
        Returns affinity changes for both.
        """
        social1 = self.agent_socials.get(agent1_id)
        social2 = self.agent_socials.get(agent2_id)

        if not social1 or not social2:
            return None, None

        # Ensure relationship exists
        social1.add_relationship(agent2_id, agent2_name)
        social2.add_relationship(agent1_id, agent1_name)

        # Record interaction
        change1 = social1.relationships[agent2_id].interact(day, positive)
        change2 = social2.relationships[agent1_id].interact(day, positive)

        self.interaction_log.append((day, agent1_id, agent2_id, positive))

        return change1, change2

    def random_daily_interactions(
        self,
        day: int,
        agents: List[Tuple[int, str]],
        interaction_chance: float = 0.15,
    ) -> List[Tuple[int, int, bool]]:
        """
        Generate random social interactions for the day.
        Returns list of (agent1_id, agent2_id, positive).
        """
        interactions = []

        if len(agents) < 2:
            return interactions

        for i, (id1, name1) in enumerate(agents):
            if random.random() > interaction_chance:
                continue

            # Pick random other agent
            others = [a for a in agents if a[0] != id1]
            id2, name2 = random.choice(others)

            # Interaction is usually positive
            positive = random.random() > 0.2

            self.create_interaction(day, id1, name1, id2, name2, positive)
            interactions.append((id1, id2, positive))

        return interactions

    def daily_update(self, day: int) -> None:
        """Update all social states."""
        # Check who had interactions today
        todays_interactors = set()
        for log_day, a1, a2, _ in self.interaction_log:
            if log_day == day:
                todays_interactors.add(a1)
                todays_interactors.add(a2)

        for agent_id, social in self.agent_socials.items():
            had_interaction = agent_id in todays_interactors
            social.daily_update(day, had_interaction)

    def to_dict(self) -> dict:
        return {
            "agents": {str(k): v.to_dict() for k, v in self.agent_socials.items()},
            "total_relationships": sum(
                len(s.relationships) for s in self.agent_socials.values()
            ) // 2,
        }
