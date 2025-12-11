# UNDERWORLD v0.2

A modular Python simulation where agents live, make probabilistic decisions, and evolve based on personality, drives, emotions, and social relationships.

## Quick Start

```bash
cd c:\projects\underworld
python main.py                          # Default simulation
python main.py --agents 30 --days 60    # Longer simulation
python main.py --seed 42 --output all   # Reproducible + export
```

## What's New in v0.2

| Feature | Description |
|---------|-------------|
| **Dynamic Economy** | Fluctuating inflation, job market, luck factors |
| **Life Drives** | 5 motivations: Security, Status, Wealth, Social, Growth |
| **Emotions** | Confidence system with success/failure momentum |
| **Social Network** | Friend/rival relationships with mood influence |
| **World Events** | Boom, recession, festival, opportunities |
| **Narrative** | Auto-generated story snippets for agents |

## Project Structure

```
underworld/
├── personality.py  # 5 personality traits
├── state.py        # Agent internal state
├── goals.py        # Need evaluation
├── memory.py       # Short/long-term memory
├── decisions.py    # Probabilistic decision engine
├── actions.py      # Action effects
├── economy.py      # ⭐ Dynamic economy (v0.2)
├── drives.py       # ⭐ Life motivations (v0.2)
├── emotions.py     # ⭐ Confidence system (v0.2)
├── social.py       # ⭐ Relationships (v0.2)
├── events.py       # ⭐ World events (v0.2)
├── narrative.py    # ⭐ Story generation (v0.2)
├── agent.py        # Agent class
├── world.py        # Simulation orchestrator
└── config.py       # Configurable parameters
```

## Key Parameters (config.py)

### Economy
- `ECONOMY_VOLATILITY`: 0.015 (daily fluctuation)
- `JOB_SEARCH_BASE_CHANCE`: 0.22 (22% base success)
- `SKILL_WAGE_BONUS`: 1.0 (wage = base × (1 + skill/100))

### Wages & Costs
| Job | Daily Wage | Daily Cost |
|-----|------------|------------|
| Unemployed | $0 | $10 |
| Worker | $42 | $12 |
| Skilled Worker | $68 | $14 |
| Professional | $110 | $16 |

### Social
- `SOCIAL_INTERACTION_CHANCE`: 0.12 per agent per day
- `SOCIAL_MOOD_INFLUENCE`: 0.15 (friend/rival mood effect)

### Events
- `EVENT_BASE_FREQUENCY`: 0.06 (~1 event per 16 days)
- `EVENT_MIN_COOLDOWN`: 5 days between events

## Output Formats

```bash
python main.py --output console  # Print to terminal
python main.py --output json     # Export to JSON
python main.py --output all      # Both + CSV
```

## Extending for v0.3+

The modular architecture supports:
- **Complex relationships**: Build on `social.py` affinity/influence
- **Institutions**: Extend `economy.py` with businesses
- **Communication**: Use `narrative.py` for agent dialogue
- **Generations**: Drives can be inherited via `drives.py`

## License

MIT
