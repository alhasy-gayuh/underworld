"""
UNDERWORLD v0.1 - Logger and Output Utilities
Handles event logging and export to JSON/CSV.
"""
import json
import csv
import os
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .world import World


def ensure_output_dir(output_dir: str) -> str:
    """Ensure output directory exists."""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    return output_dir


def export_to_json(world: "World", output_dir: str = "output") -> str:
    """
    Export world data to JSON file.
    Returns the path to the created file.
    """
    ensure_output_dir(output_dir)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"underworld_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    data = world.to_dict()
    data["export_timestamp"] = timestamp
    data["config"] = {
        "num_agents": len(world.agents),
        "days_simulated": world.current_day,
        "random_seed": world.agents[0].personality.discipline if world.agents else None,  # Placeholder
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"📄 Exported to JSON: {filepath}")
    return filepath


def export_to_csv(world: "World", output_dir: str = "output") -> dict:
    """
    Export world data to CSV files.
    Creates separate files for agents, actions, and events.
    Returns dict of created file paths.
    """
    ensure_output_dir(output_dir)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    files = {}

    # Agents summary
    agents_file = os.path.join(output_dir, f"agents_{timestamp}.csv")
    with open(agents_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "id", "name", "days_lived", "total_earnings",
            "money", "energy", "mood", "skill", "reputation", "job",
            "discipline", "greed", "curiosity", "optimism", "ambition"
        ])

        for agent in world.agents:
            writer.writerow([
                agent.id,
                agent.name,
                agent.days_lived,
                round(agent.total_earnings, 2),
                round(agent.state.money, 2),
                round(agent.state.energy, 1),
                round(agent.state.mood, 1),
                round(agent.state.skill, 1),
                round(agent.state.reputation, 1),
                agent.state.job.value,
                round(agent.personality.discipline, 3),
                round(agent.personality.greed, 3),
                round(agent.personality.curiosity, 3),
                round(agent.personality.optimism, 3),
                round(agent.personality.ambition, 3),
            ])
    files["agents"] = agents_file

    # Daily actions
    actions_file = os.path.join(output_dir, f"actions_{timestamp}.csv")
    with open(actions_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["day", "agent_id", "agent_name", "action"])

        for report in world.day_reports:
            for agent_id, action in report.agent_actions.items():
                agent = world.get_agent(agent_id)
                agent_name = agent.name if agent else f"Agent {agent_id}"
                writer.writerow([report.day, agent_id, agent_name, action])
    files["actions"] = actions_file

    # Significant events
    events_file = os.path.join(output_dir, f"events_{timestamp}.csv")
    with open(events_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["agent_id", "agent_name", "day", "event_type", "description", "emotional_weight"])

        for agent in world.agents:
            for memory in agent.memory.get_significant_memories():
                writer.writerow([
                    agent.id,
                    agent.name,
                    memory.day,
                    memory.event_type.value,
                    memory.description,
                    round(memory.emotional_weight, 2),
                ])
    files["events"] = events_file

    print(f"📄 Exported to CSV:")
    for name, path in files.items():
        print(f"  - {name}: {path}")

    return files


def print_fancy_banner() -> None:
    """Print a fancy ASCII banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ██╗   ██╗███╗   ██╗██████╗ ███████╗██████╗                  ║
║   ██║   ██║████╗  ██║██╔══██╗██╔════╝██╔══██╗                 ║
║   ██║   ██║██╔██╗ ██║██║  ██║█████╗  ██████╔╝                 ║
║   ██║   ██║██║╚██╗██║██║  ██║██╔══╝  ██╔══██╗                 ║
║   ╚██████╔╝██║ ╚████║██████╔╝███████╗██║  ██║                 ║
║    ╚═════╝ ╚═╝  ╚═══╝╚═════╝ ╚══════╝╚═╝  ╚═╝                 ║
║                     W O R L D                                 ║
║                                                               ║
║                 🌍 Mini Digital Life Simulation v0.1          ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """
    print(banner)
