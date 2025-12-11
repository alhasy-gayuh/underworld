"""
UNDERWORLD v0.2 - Configuration
Central configuration for all simulation parameters.
Includes dynamic economy, drives, emotions, social, and events.
"""
from dataclasses import dataclass, field
from typing import Dict
import random


@dataclass
class Config:
    """All tweakable simulation parameters."""

    # Simulation settings
    NUM_AGENTS: int = 30
    SIMULATION_DAYS: int = 30
    RANDOM_SEED: int | None = None

    # Memory settings
    SHORT_TERM_MEMORY_SIZE: int = 30
    LONG_TERM_MEMORY_THRESHOLD: float = 0.7

    # ========== ECONOMY BALANCE ==========
    # Cost of living - reduced for break-even possibility
    COST_OF_LIVING_UNEMPLOYED: float = 10.0   # Lower for unemployed
    COST_OF_LIVING_WORKER: float = 12.0       # Slightly higher with job
    COST_OF_LIVING_SKILLED: float = 14.0      # Lifestyle creep
    COST_OF_LIVING_PROFESSIONAL: float = 16.0

    STARTING_MONEY: float = 100.0

    # ========== DEBT SYSTEM ==========
    DEBT_THRESHOLD_MILD: float = -80.0
    DEBT_THRESHOLD_MODERATE: float = -200.0
    DEBT_THRESHOLD_SEVERE: float = -400.0
    DEBT_THRESHOLD_CRITICAL: float = -600.0

    # Mood penalties for debt (reduced for balance)
    DEBT_MOOD_PENALTY_MILD: float = 1.5
    DEBT_MOOD_PENALTY_MODERATE: float = 3.0
    DEBT_MOOD_PENALTY_SEVERE: float = 6.0
    DEBT_MOOD_PENALTY_CRITICAL: float = 10.0

    DEBT_REPUTATION_PENALTY_SEVERE: float = 0.5
    DEBT_REPUTATION_PENALTY_CRITICAL: float = 1.0

    DEBT_ENERGY_RECOVERY_PENALTY: float = 0.8   # Less harsh
    DEBT_SKILL_GROWTH_PENALTY: float = 0.6

    # ========== MOOD SYSTEM (TUNED) ==========
    MOOD_RECOVERY_DIMINISHING_THRESHOLD: float = 70.0  # Higher threshold
    MOOD_RECOVERY_DIMINISHING_FACTOR: float = 0.6      # Less harsh diminishing

    UNEMPLOYMENT_MOOD_PENALTY: float = 1.5   # Reduced
    EXHAUSTION_MOOD_PENALTY: float = 2.0     # Reduced

    MOOD_EXTREME_HAPPY_THRESHOLD: float = 92.0

    # Productive action mood bonuses (NEW)
    WORK_MOOD_BONUS: float = 3.0       # Working feels purposeful
    LEARN_MOOD_BONUS: float = 4.0      # Learning feels rewarding
    JOB_FOUND_MOOD_BONUS: float = 20.0 # Big relief finding job

    # ========== REST (TUNED) ==========
    REST_STREAK_PENALTY_THRESHOLD: int = 5      # More lenient
    REST_REPUTATION_PENALTY: float = 0.5        # Reduced
    REST_PROMOTION_CHANCE_PENALTY: float = 0.05
    REST_BASE_MOOD_RECOVERY: float = 12.0       # TUNED: higher recovery
    REST_DYNAMIC_MOOD_FACTOR: float = 0.15      # Dynamic formula adjust

    # ========== QUIT JOB (Strict) ==========
    QUIT_JOB_REPUTATION_PENALTY: float = 18.0   # Harsh
    QUIT_JOB_MOOD_PENALTY: float = 12.0
    QUIT_JOB_ENERGY_PENALTY: float = 8.0
    QUIT_JOB_COOLDOWN_DAYS: int = 15            # Long cooldown
    QUIT_JOB_FUTURE_SEARCH_PENALTY: float = 0.15  # Makes next job harder

    # ========== JOB SEARCH (TUNED) ==========
    JOB_SEARCH_BASE_CHANCE: float = 0.25        # TUNED: 25% base for better mobility
    JOB_SEARCH_SKILL_FACTOR: float = 0.003      # TUNED: skill * 0.003 (direct bonus)
    JOB_SEARCH_REPUTATION_FACTOR: float = 0.25  # reputation/100 * this
    JOB_SEARCH_AMBITION_FACTOR: float = 0.06
    JOB_SEARCH_DESPERATION_BONUS: float = 0.08
    JOB_SEARCH_DEBT_PENALTY: float = 0.03
    JOB_SEARCH_SEVERE_DEBT_PENALTY: float = 0.05
    JOB_SEARCH_PITY_BONUS: float = 0.15         # NEW: bonus after 3+ failures
    JOB_SEARCH_MOOD_PENALTY: float = 3.0        # TUNED: from 8 to 3

    # ========== WAGES (Increased for mobility) ==========
    SKILL_WAGE_BONUS: float = 1.0  # wage * (1 + skill/100) - strong payoff

    LEARN_SKILL_GAIN_BASE: float = 6.0
    LEARN_SKILL_GAIN_CURIOSITY_BONUS: float = 4.0

    WORK_DEBT_MOOD_RELIEF: float = 4.0  # Working while in debt feels productive

    # State bounds
    MIN_ENERGY: float = 0.0
    MAX_ENERGY: float = 100.0
    MIN_MOOD: float = 0.0
    MAX_MOOD: float = 100.0
    MIN_SKILL: float = 0.0
    MAX_SKILL: float = 100.0
    MIN_REPUTATION: float = 0.0
    MAX_REPUTATION: float = 100.0

    # Trait distribution
    TRAIT_MEAN: float = 0.5
    TRAIT_STD: float = 0.18  # Slightly more variance for archetypes

    # Decision engine weights
    WEIGHT_PERSONALITY: float = 0.30
    WEIGHT_NEED: float = 0.45
    WEIGHT_MEMORY: float = 0.15
    WEIGHT_NOISE: float = 0.10

    # Job wages (SIGNIFICANTLY INCREASED)
    JOB_WAGES: Dict[str, float] = field(default_factory=lambda: {
        "unemployed": 0.0,
        "worker": 42.0,          # Up from 28 → break-even possible
        "skilled_worker": 68.0,  # Up from 48 → clear advantage
        "professional": 110.0,   # Up from 85 → aspirational
    })

    # Action effects (TUNED)
    ACTION_EFFECTS: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "work": {"energy": -20, "money": 0, "mood": 3, "skill": 2, "reputation": 1},
        "rest": {"energy": 30, "money": 0, "mood": 12, "skill": 0, "reputation": 0},  # TUNED mood +12
        "learn": {"energy": -10, "money": -5, "mood": 4, "skill": 6, "reputation": 2},
        "waste_time": {"energy": -5, "money": -12, "mood": 8, "skill": 0, "reputation": -2},
        "job_search": {"energy": -6, "money": -2, "mood": -3, "skill": 0, "reputation": 0},  # TUNED mood -3
        "quit_job": {"energy": -6, "money": 0, "mood": -10, "skill": 0, "reputation": -15},
    })

    # Natural daily changes (TUNED)
    DAILY_ENERGY_DECAY: float = 4.0   # Reduced
    DAILY_MOOD_DECAY: float = 2.0     # TUNED: less harsh
    UNEMPLOYED_COST_MULTIPLIER: float = 0.7  # NEW: unemployed pay 70% cost

    # Output settings
    OUTPUT_FORMAT: str = "console"
    OUTPUT_DIR: str = "output"

    # ========== V0.2: DYNAMIC ECONOMY ==========
    ECONOMY_VOLATILITY: float = 0.015          # Daily fluctuation rate
    ECONOMY_MEAN_REVERSION: float = 0.05       # Pull back to normal
    LUCK_FACTOR_MIN: float = 0.85              # Minimum luck on earnings
    LUCK_FACTOR_MAX: float = 1.20              # Maximum luck on earnings

    # ========== V0.2: DRIVES ==========
    DRIVE_UTILITY_MODIFIER: float = 0.20       # How much drives affect decisions
    DRIVE_SATISFACTION_DECAY: float = 0.02     # Daily decay toward neutral

    # ========== V0.2: EMOTIONS (TUNED) ==========
    CONFIDENCE_GAIN_SUCCESS: float = 4.0       # TUNED: Per success
    CONFIDENCE_LOSS_FAILURE: float = 1.5       # TUNED: Less loss per failure
    MOMENTUM_THRESHOLD: int = 3
    CONFIDENCE_DECISION_WEIGHT: float = 0.15
    PITY_CONFIDENCE_BOOST: float = 3.0         # NEW: boost after failures

    # ========== V0.2: SOCIAL (TUNED) ==========
    MAX_RELATIONSHIPS: int = 8                 # Per agent
    SOCIAL_INTERACTION_CHANCE: float = 0.20    # TUNED: 20% for more interactions
    SOCIAL_MOOD_INFLUENCE: float = 0.25        # TUNED: stronger friend buff
    LONELINESS_PENALTY: float = 0.02           # Reduced
    # Friendship thresholds (TUNED)
    FRIEND_AFFINITY_THRESHOLD: float = 0.08    # NEW: easier to become friends
    RIVAL_AFFINITY_THRESHOLD: float = -0.05    # NEW: easier rival too
    AFFINITY_GAIN_PER_INTERACTION: float = 0.04  # NEW: +0.02 to +0.06

    # ========== V0.2: EVENTS ==========
    EVENT_BASE_FREQUENCY: float = 0.06         # Daily event chance
    EVENT_MIN_COOLDOWN: int = 5                # Days between events
    MAX_ACTIVE_EVENTS: int = 2                 # Concurrent events

    # ========== V0.2: NARRATIVE ==========
    NARRATIVE_LOG_ENABLED: bool = True
    NARRATIVE_MAX_ENTRIES: int = 50


# Global config instance
config = Config()


def set_seed(seed: int | None = None) -> None:
    """Set random seed for reproducibility."""
    if seed is not None:
        random.seed(seed)
        config.RANDOM_SEED = seed
