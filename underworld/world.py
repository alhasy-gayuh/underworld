"""
UNDERWORLD v0.2 - World Simulation
World orchestrator with dynamic economy, social network, and events.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import random

from .agent import Agent
from .config import config, set_seed

# v0.2 imports
from .economy import EconomyState
from .social import SocialNetwork
from .events import EventManager, WorldEvent


@dataclass
class DayReport:
    """Summary of what happened on a single day."""
    day: int
    agent_actions: Dict[int, str]
    special_events: List[str]
    world_events: List[str] = field(default_factory=list)
    economy_changes: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "day": self.day,
            "agent_actions": self.agent_actions,
            "special_events": self.special_events,
            "world_events": self.world_events,
            "economy_changes": self.economy_changes,
        }


@dataclass
class WorldStats:
    """Aggregate statistics about the world."""
    total_agents: int
    employed_count: int
    average_money: float
    average_mood: float
    average_skill: float
    average_reputation: float
    average_confidence: float
    action_distribution: Dict[str, int]
    # v0.2
    economy_state: Optional[Dict] = None
    active_events: List[str] = field(default_factory=list)
    total_friendships: int = 0

    def to_dict(self) -> dict:
        return {
            "total_agents": self.total_agents,
            "employed_count": self.employed_count,
            "employment_rate": self.employed_count / self.total_agents if self.total_agents > 0 else 0,
            "average_money": round(self.average_money, 2),
            "average_mood": round(self.average_mood, 1),
            "average_skill": round(self.average_skill, 1),
            "average_reputation": round(self.average_reputation, 1),
            "average_confidence": round(self.average_confidence, 1),
            "action_distribution": self.action_distribution,
            "economy": self.economy_state,
            "active_events": self.active_events,
            "total_friendships": self.total_friendships,
        }


class World:
    """
    The UNDERWORLD v0.2 simulation container.
    Manages agents, economy, social network, and events.
    """

    def __init__(self, num_agents: int = None, seed: int = None):
        """Initialize the world with agents and v0.2 systems."""
        num_agents = num_agents or config.NUM_AGENTS

        # Set random seed for reproducibility
        if seed is not None:
            set_seed(seed)
        elif config.RANDOM_SEED is not None:
            set_seed(config.RANDOM_SEED)

        self.agents: List[Agent] = []
        self.current_day: int = 0
        self.day_reports: List[DayReport] = []

        # v0.2 systems
        self.economy = EconomyState()
        self.social_network = SocialNetwork()
        self.event_manager = EventManager(event_frequency=config.EVENT_BASE_FREQUENCY)

        # Create agents
        for i in range(num_agents):
            agent = Agent.create(agent_id=i)
            self.agents.append(agent)
            self.social_network.register_agent(i)

        print(f"🌍 UNDERWORLD v0.2 initialized with {len(self.agents)} agents")

    def tick(self) -> DayReport:
        """Advance the simulation by one day."""
        self.current_day += 1

        # ========== Economy fluctuation ==========
        economy_changes = self.economy.fluctuate(config.ECONOMY_VOLATILITY)

        # ========== Check for world events ==========
        new_event = self.event_manager.check_for_new_event(self.current_day, self.economy)
        world_events = []

        if new_event:
            world_events.append(f"🎭 {new_event.name}: {new_event.description}")
            # Apply event effects to economy
            self.economy.apply_event(new_event.event_type.value.split('_')[0], new_event.magnitude)

        # Tick existing events
        ended_events = self.event_manager.tick_events()
        for event in ended_events:
            world_events.append(f"📣 Event ended: {event.name}")
            self.economy.clear_event()

        # Get combined event effects
        event_agent_effects = self.event_manager.get_combined_agent_effects()

        # ========== Social interactions ==========
        agent_list = [(a.id, a.name) for a in self.agents]
        interactions = self.social_network.random_daily_interactions(
            day=self.current_day,
            agents=agent_list,
            interaction_chance=config.SOCIAL_INTERACTION_CHANCE,
        )

        # ========== Each agent lives their day ==========
        agent_actions: Dict[int, str] = {}
        special_events: List[str] = []

        # Get economy modifiers
        economy_modifier = self.economy.get_cost_modifier()

        for agent in self.agents:
            # Get luck factor for this agent
            luck_factor = self.economy.get_luck_factor()

            # Apply event effects to agent
            if event_agent_effects:
                if "mood" in event_agent_effects:
                    agent.state.apply_changes(mood_delta=event_agent_effects["mood"])
                if "confidence" in event_agent_effects:
                    agent.emotions.confidence += event_agent_effects.get("confidence", 0)
                if "skill_bonus" in event_agent_effects:
                    agent.state.apply_changes(skill_delta=event_agent_effects["skill_bonus"])

            # Apply social influence
            social_state = self.social_network.get_social_state(agent.id)
            if social_state:
                social_mood = social_state.get_mood_modifier() * config.SOCIAL_MOOD_INFLUENCE
                agent.state.apply_changes(mood_delta=social_mood)

            # Agent lives their day
            result = agent.live_day(
                day=self.current_day,
                economy_modifier=economy_modifier,
                luck_factor=luck_factor,
            )

            agent_actions[agent.id] = result.action

            if result.special_event:
                special_events.append(f"{agent.name}: {result.special_event}")

        # ========== Update social network ==========
        self.social_network.daily_update(self.current_day)

        report = DayReport(
            day=self.current_day,
            agent_actions=agent_actions,
            special_events=special_events,
            world_events=world_events,
            economy_changes=economy_changes,
        )
        self.day_reports.append(report)

        return report

    def run(self, days: int = None, verbose: bool = True) -> List[DayReport]:
        """Run the simulation for a number of days."""
        days = days or config.SIMULATION_DAYS

        print(f"\n🚀 Running simulation for {days} days...")
        print("=" * 50)

        for day in range(1, days + 1):
            report = self.tick()

            if verbose:
                # Show world events
                for event_msg in report.world_events:
                    print(f"\n📅 Day {day}: {event_msg}")

                # Show special agent events
                if report.special_events:
                    if not report.world_events:
                        print(f"\n📅 Day {day}:")
                    for event in report.special_events[:5]:  # Limit to 5
                        print(f"  ⭐ {event}")
                elif day % 10 == 0:
                    stats = self.get_stats()
                    print(f"📅 Day {day}: {stats.employed_count}/{stats.total_agents} employed, ${stats.average_money:.0f} avg")

        print("\n" + "=" * 50)
        print(f"✅ Simulation completed: {days} days")
        print(self.economy.describe())

        return self.day_reports

    def get_stats(self) -> WorldStats:
        """Get aggregate statistics about the world."""
        if not self.agents:
            return WorldStats(0, 0, 0, 0, 0, 0, 0, {})

        employed = sum(1 for a in self.agents if a.state.is_employed)
        avg_money = sum(a.state.money for a in self.agents) / len(self.agents)
        avg_mood = sum(a.state.mood for a in self.agents) / len(self.agents)
        avg_skill = sum(a.state.skill for a in self.agents) / len(self.agents)
        avg_rep = sum(a.state.reputation for a in self.agents) / len(self.agents)
        avg_conf = sum(a.emotions.confidence for a in self.agents) / len(self.agents)

        # Action distribution across all agents
        action_counts: Dict[str, int] = {}
        for agent in self.agents:
            for action in agent.actions_taken:
                action_counts[action] = action_counts.get(action, 0) + 1

        # Social stats
        total_friends = sum(
            len(self.social_network.get_social_state(a.id).get_friends())
            for a in self.agents
            if self.social_network.get_social_state(a.id)
        ) // 2  # Divide by 2 since friendships are mutual

        return WorldStats(
            total_agents=len(self.agents),
            employed_count=employed,
            average_money=avg_money,
            average_mood=avg_mood,
            average_skill=avg_skill,
            average_reputation=avg_rep,
            average_confidence=avg_conf,
            action_distribution=action_counts,
            economy_state=self.economy.to_dict(),
            active_events=self.event_manager.get_active_event_names(),
            total_friendships=total_friends,
        )

    def print_summary(self) -> None:
        """Print a summary of the world state."""
        stats = self.get_stats()

        print("\n" + "=" * 60)
        print("🌍 UNDERWORLD v0.2 SUMMARY")
        print("=" * 60)
        print(f"Days simulated: {self.current_day}")
        print(f"Total agents: {stats.total_agents}")
        print(f"Employment rate: {stats.employed_count}/{stats.total_agents} ({stats.employed_count/stats.total_agents*100:.1f}%)")
        print(f"Average money: ${stats.average_money:.2f}")
        print(f"Average mood: {stats.average_mood:.1f}%")
        print(f"Average skill: {stats.average_skill:.1f}")
        print(f"Average confidence: {stats.average_confidence:.1f}%")
        print(f"Total friendships: {stats.total_friendships}")
        print()
        print(self.economy.describe())
        if stats.active_events:
            print(f"Active events: {', '.join(stats.active_events)}")
        print()
        print("Action distribution:")
        total_actions = sum(stats.action_distribution.values())
        for action, count in sorted(stats.action_distribution.items(), key=lambda x: -x[1]):
            pct = count / total_actions * 100 if total_actions > 0 else 0
            print(f"  {action}: {count} ({pct:.1f}%)")
        print("=" * 60)

    def print_agent_summaries(self, top_n: int = None) -> None:
        """Print summaries for agents."""
        agents = self.agents
        if top_n:
            agents = sorted(agents, key=lambda a: a.total_earnings, reverse=True)[:top_n]

        print("\n" + "=" * 60)
        print("👥 AGENT SUMMARIES")
        print("=" * 60)

        for agent in agents:
            print()
            print(agent.get_summary())
            print("-" * 40)

    def get_agent(self, agent_id: int) -> Optional[Agent]:
        """Get an agent by ID."""
        for agent in self.agents:
            if agent.id == agent_id:
                return agent
        return None

    def to_dict(self) -> dict:
        """Convert world to dictionary for serialization."""
        return {
            "version": "0.2",
            "current_day": self.current_day,
            "stats": self.get_stats().to_dict(),
            "economy": self.economy.to_dict(),
            "events": self.event_manager.to_dict(),
            "social_network": self.social_network.to_dict(),
            "agents": [a.to_dict() for a in self.agents],
            "day_reports": [r.to_dict() for r in self.day_reports[-30:]],  # Last 30 days
        }
