"""
UNDERWORLD v0.1 - World Simulation
World orchestrator that manages agents and simulation loop.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import random

from .agent import Agent
from .config import config, set_seed


@dataclass
class DayReport:
    """Summary of what happened on a single day."""
    day: int
    agent_actions: Dict[int, str]
    special_events: List[str]

    def to_dict(self) -> dict:
        return {
            "day": self.day,
            "agent_actions": self.agent_actions,
            "special_events": self.special_events,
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
    action_distribution: Dict[str, int]

    def to_dict(self) -> dict:
        return {
            "total_agents": self.total_agents,
            "employed_count": self.employed_count,
            "employment_rate": self.employed_count / self.total_agents if self.total_agents > 0 else 0,
            "average_money": round(self.average_money, 2),
            "average_mood": round(self.average_mood, 1),
            "average_skill": round(self.average_skill, 1),
            "average_reputation": round(self.average_reputation, 1),
            "action_distribution": self.action_distribution,
        }


class World:
    """
    The UNDERWORLD simulation container.
    Manages agents and runs the simulation loop.
    """

    def __init__(self, num_agents: int = None, seed: int = None):
        """Initialize the world with agents."""
        num_agents = num_agents or config.NUM_AGENTS

        # Set random seed for reproducibility
        if seed is not None:
            set_seed(seed)
        elif config.RANDOM_SEED is not None:
            set_seed(config.RANDOM_SEED)

        self.agents: List[Agent] = []
        self.current_day: int = 0
        self.day_reports: List[DayReport] = []

        # Create agents
        for i in range(num_agents):
            agent = Agent.create(agent_id=i)
            self.agents.append(agent)

        print(f"🌍 UNDERWORLD initialized with {len(self.agents)} agents")

    def tick(self) -> DayReport:
        """Advance the simulation by one day."""
        self.current_day += 1

        agent_actions: Dict[int, str] = {}
        special_events: List[str] = []

        # Each agent lives their day
        for agent in self.agents:
            result = agent.live_day(self.current_day)
            agent_actions[agent.id] = result.action

            if result.special_event:
                special_events.append(f"{agent.name}: {result.special_event}")

        report = DayReport(
            day=self.current_day,
            agent_actions=agent_actions,
            special_events=special_events,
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

            if verbose and report.special_events:
                print(f"\n📅 Day {day}:")
                for event in report.special_events:
                    print(f"  ⭐ {event}")
            elif verbose and day % 10 == 0:
                print(f"📅 Day {day} completed...")

        print("\n" + "=" * 50)
        print(f"✅ Simulation completed: {days} days")

        return self.day_reports

    def get_stats(self) -> WorldStats:
        """Get aggregate statistics about the world."""
        if not self.agents:
            return WorldStats(0, 0, 0, 0, 0, 0, {})

        employed = sum(1 for a in self.agents if a.state.is_employed)
        avg_money = sum(a.state.money for a in self.agents) / len(self.agents)
        avg_mood = sum(a.state.mood for a in self.agents) / len(self.agents)
        avg_skill = sum(a.state.skill for a in self.agents) / len(self.agents)
        avg_rep = sum(a.state.reputation for a in self.agents) / len(self.agents)

        # Action distribution across all agents
        action_counts: Dict[str, int] = {}
        for agent in self.agents:
            for action in agent.actions_taken:
                action_counts[action] = action_counts.get(action, 0) + 1

        return WorldStats(
            total_agents=len(self.agents),
            employed_count=employed,
            average_money=avg_money,
            average_mood=avg_mood,
            average_skill=avg_skill,
            average_reputation=avg_rep,
            action_distribution=action_counts,
        )

    def print_summary(self) -> None:
        """Print a summary of the world state."""
        stats = self.get_stats()

        print("\n" + "=" * 60)
        print("🌍 WORLD SUMMARY")
        print("=" * 60)
        print(f"Days simulated: {self.current_day}")
        print(f"Total agents: {stats.total_agents}")
        print(f"Employment rate: {stats.employed_count}/{stats.total_agents} ({stats.employed_count/stats.total_agents*100:.1f}%)")
        print(f"Average money: ${stats.average_money:.2f}")
        print(f"Average mood: {stats.average_mood:.1f}%")
        print(f"Average skill: {stats.average_skill:.1f}")
        print(f"Average reputation: {stats.average_reputation:.1f}")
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
            # Sort by total earnings for "top" agents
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
            "current_day": self.current_day,
            "stats": self.get_stats().to_dict(),
            "agents": [a.to_dict() for a in self.agents],
            "day_reports": [r.to_dict() for r in self.day_reports],
        }
