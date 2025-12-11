# UNDERWORLD v0.1

**Mini Digital Life Simulation** — A modular Python simulation where agents live, make decisions, and evolve based on personality, internal state, goals, and memories.

## 🚀 Quick Start

```bash
cd c:\projects\underworld
python main.py
```

## 📋 Usage

```bash
# Default run (30 agents, 30 days)
python main.py

# Custom settings
python main.py --agents 50 --days 100

# Reproducible simulation
python main.py --seed 42

# Export results
python main.py --output json
python main.py --output csv
python main.py --output all     # Both JSON and CSV

# Quiet mode (less output)
python main.py --quiet

# Show all agents (not just top 5)
python main.py --all-agents
```

## ⚙️ Configuration

Edit `underworld/config.py` to tweak parameters:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `NUM_AGENTS` | 30 | Number of agents |
| `SIMULATION_DAYS` | 30 | Days to simulate |
| `SHORT_TERM_MEMORY_SIZE` | 30 | Memory buffer size |
| `COST_OF_LIVING` | 15 | Daily expense for all agents |
| `WEIGHT_PERSONALITY` | 0.35 | Decision weight |
| `WEIGHT_NEED` | 0.40 | Decision weight |
| `WEIGHT_MEMORY` | 0.15 | Decision weight |
| `WEIGHT_NOISE` | 0.10 | Randomness factor |

## 🧠 How It Works

### Agents
Each agent has:
- **Personality**: 5 traits (discipline, greed, curiosity, optimism, ambition)
- **State**: money, energy, mood, skill, reputation, job
- **Goals**: survival, security, growth — urgency calculated dynamically
- **Memory**: short-term (recent events) + long-term (significant events)

### Decision Engine
Uses **linear weighted utility**:
```
utility = w1×personality + w2×need + w3×memory + noise
```
Softmax selection ensures non-deterministic behavior.

### Daily Actions
| Action | Effects | Notes |
|--------|---------|-------|
| work | 💰+wage, ⚡-25, 🎯+skill | Wage scales with job & skill |
| rest | ⚡+30, 😊+10 | Energy recovery |
| learn | 🎯+7, ⭐+2, 💰-10 | Long-term skill growth |
| waste_time | 😊+15, 💰-20, ⭐-3 | Reputation penalty |
| job_search | ⚡-10, 😊-10 | Success ∝ skill × reputation |
| quit_job | ⭐-5 | Freedom! |

### World Economy
- **Cost of living**: -$15/day for all agents
- **Job wages**: Worker $30 → Skilled $50 → Professional $80
- **Skill bonus**: Up to +50% wage boost

## 📁 Project Structure

```
underworld/
├── main.py              # Entry point
├── README.md            # This file
└── underworld/
    ├── config.py        # All parameters
    ├── personality.py   # 5 traits
    ├── state.py         # Agent state
    ├── goals.py         # Need evaluation (0-1 scores)
    ├── memory.py        # Short/long-term memory
    ├── decisions.py     # Linear utility + softmax
    ├── actions.py       # Action effects
    ├── agent.py         # Agent class
    ├── world.py         # Simulation loop
    └── logger.py        # JSON/CSV export
```

## 🔮 Future Extensions (v0.2+)

- [ ] **Relationships**: trust, friendship, rivalry
- [ ] **Social actions**: talk, help, betray
- [ ] **Economy**: businesses, trade, institutions
- [ ] **Generations**: aging, reproduction, inheritance
- [ ] **Events**: random world events, disasters, opportunities
- [ ] **Visualization**: real-time dashboard

## 📜 License

MIT — Build your own worlds! 🌍
