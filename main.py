#!/usr/bin/env python3
"""
UNDERWORLD v0.1 - Mini Digital Life Simulation
Entry point with CLI interface.

Usage:
    python main.py                          # Default: 30 agents, 30 days
    python main.py --agents 50 --days 100   # Custom settings
    python main.py --seed 42                # Reproducible run
    python main.py --output json            # Export to JSON
    python main.py --output csv             # Export to CSV
"""
import argparse
import sys

# Add project root to path for imports
from underworld.config import config, set_seed
from underworld.world import World
from underworld.logger import export_to_json, export_to_csv, print_fancy_banner


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="UNDERWORLD v0.1 - Mini Digital Life Simulation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                        # Run with defaults (30 agents, 30 days)
  python main.py -a 50 -d 100           # 50 agents for 100 days
  python main.py --seed 42              # Reproducible simulation
  python main.py --output json          # Save results to JSON
  python main.py --quiet                # Less output during simulation
        """
    )

    parser.add_argument(
        "-a", "--agents",
        type=int,
        default=config.NUM_AGENTS,
        help=f"Number of agents (default: {config.NUM_AGENTS})"
    )

    parser.add_argument(
        "-d", "--days",
        type=int,
        default=config.SIMULATION_DAYS,
        help=f"Number of days to simulate (default: {config.SIMULATION_DAYS})"
    )

    parser.add_argument(
        "-s", "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility"
    )

    parser.add_argument(
        "-o", "--output",
        choices=["console", "json", "csv", "all"],
        default="console",
        help="Output format (default: console)"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="Output directory for JSON/CSV files (default: output)"
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Quiet mode - only show final summary"
    )

    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top agents to show in summary (default: 5)"
    )

    parser.add_argument(
        "--all-agents",
        action="store_true",
        help="Show summary for all agents (overrides --top)"
    )

    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()

    # Show banner
    print_fancy_banner()

    # Set seed if provided
    if args.seed is not None:
        set_seed(args.seed)
        print(f"🎲 Random seed: {args.seed}")

    # Create and run world
    world = World(num_agents=args.agents, seed=args.seed)
    world.run(days=args.days, verbose=not args.quiet)

    # Print summary
    world.print_summary()

    # Print agent summaries
    if args.all_agents:
        world.print_agent_summaries()
    elif args.top > 0:
        world.print_agent_summaries(top_n=args.top)

    # Export if requested
    if args.output in ["json", "all"]:
        export_to_json(world, args.output_dir)

    if args.output in ["csv", "all"]:
        export_to_csv(world, args.output_dir)

    print("\n🏁 Simulation complete!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
