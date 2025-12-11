"""
UNDERWORLD v0.1 - Configuration
Central configuration for all simulation parameters.
Economy Balance Update: Higher wages, lower cost of living, better job search.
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

    # ========== MOOD SYSTEM ==========
    MOOD_RECOVERY_DIMINISHING_THRESHOLD: float = 65.0
    MOOD_RECOVERY_DIMINISHING_FACTOR: float = 0.5

    UNEMPLOYMENT_MOOD_PENALTY: float = 2.0   # Reduced
    EXHAUSTION_MOOD_PENALTY: float = 3.0     # Reduced

    MOOD_EXTREME_HAPPY_THRESHOLD: float = 92.0

    # Productive action mood bonuses (NEW)
    WORK_MOOD_BONUS: float = 3.0       # Working feels purposeful
    LEARN_MOOD_BONUS: float = 4.0      # Learning feels rewarding
    JOB_FOUND_MOOD_BONUS: float = 20.0 # Big relief finding job

    # ========== REST PENALTIES ==========
    REST_STREAK_PENALTY_THRESHOLD: int = 4      # More lenient
    REST_REPUTATION_PENALTY: float = 1.0        # Reduced
    REST_PROMOTION_CHANCE_PENALTY: float = 0.08

    # ========== QUIT JOB (Strict) ==========
    QUIT_JOB_REPUTATION_PENALTY: float = 18.0   # Harsh
    QUIT_JOB_MOOD_PENALTY: float = 12.0
    QUIT_JOB_ENERGY_PENALTY: float = 8.0
    QUIT_JOB_COOLDOWN_DAYS: int = 15            # Long cooldown
    QUIT_JOB_FUTURE_SEARCH_PENALTY: float = 0.15  # Makes next job harder

    # ========== JOB SEARCH (Improved) ==========
    JOB_SEARCH_BASE_CHANCE: float = 0.22        # 22% base for better mobility
    JOB_SEARCH_SKILL_FACTOR: float = 0.25       # skill/100 * this
    JOB_SEARCH_REPUTATION_FACTOR: float = 0.30  # reputation/100 * this
    JOB_SEARCH_AMBITION_FACTOR: float = 0.08
    JOB_SEARCH_DESPERATION_BONUS: float = 0.10  # Bonus if in debt (trying harder)
    JOB_SEARCH_DEBT_PENALTY: float = 0.04       # Small penalty (looks desperate)
    JOB_SEARCH_SEVERE_DEBT_PENALTY: float = 0.06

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

    # Action effects (base values)
    ACTION_EFFECTS: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "work": {"energy": -22, "money": 0, "mood": 2, "skill": 2, "reputation": 1},
        "rest": {"energy": 28, "money": 0, "mood": 4, "skill": 0, "reputation": 0},
        "learn": {"energy": -12, "money": -6, "mood": 3, "skill": 6, "reputation": 2},
        "waste_time": {"energy": -4, "money": -15, "mood": 10, "skill": 0, "reputation": -3},
        "job_search": {"energy": -8, "money": -3, "mood": -8, "skill": 0, "reputation": 0},
        "quit_job": {"energy": -8, "money": 0, "mood": -12, "skill": 0, "reputation": -18},
    })

    # Natural daily changes
    DAILY_ENERGY_DECAY: float = 5.0   # Reduced
    DAILY_MOOD_DECAY: float = 3.0     # Reduced

    # Output settings
    OUTPUT_FORMAT: str = "console"
    OUTPUT_DIR: str = "output"


# Global config instance
config = Config()


def set_seed(seed: int | None = None) -> None:
    """Set random seed for reproducibility."""
    if seed is not None:
        random.seed(seed)
        config.RANDOM_SEED = seed
