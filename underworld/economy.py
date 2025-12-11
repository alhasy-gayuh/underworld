"""
UNDERWORLD v0.2 - Economy Module
Dynamic economic system with fluctuating conditions.
"""
from dataclasses import dataclass, field
from typing import Optional, Tuple
import random
import math


@dataclass
class EconomyState:
    """
    Global economic conditions affecting all agents.
    Values fluctuate daily with momentum and mean reversion.
    """
    # Core indicators (1.0 = normal)
    inflation: float = 1.0           # 0.8-1.2, affects cost of living
    job_market: float = 1.0          # 0.7-1.3, affects job search success
    opportunity_level: float = 1.0   # 0.5-1.5, luck factor on earnings

    # Momentum for smooth transitions
    inflation_momentum: float = 0.0
    job_market_momentum: float = 0.0

    # Tracking
    days_in_boom: int = 0
    days_in_recession: int = 0
    current_event: Optional[str] = None

    def fluctuate(self, volatility: float = 0.015) -> dict:
        """
        Daily economic fluctuation with random walk and mean reversion.
        Returns dict of changes for logging.
        """
        changes = {}

        # Mean reversion strength (pull back to 1.0)
        reversion_strength = 0.05

        # Inflation fluctuation
        old_inflation = self.inflation
        noise = random.gauss(0, volatility)
        self.inflation_momentum = (
            self.inflation_momentum * 0.7 +
            noise +
            (1.0 - self.inflation) * reversion_strength
        )
        self.inflation += self.inflation_momentum
        self.inflation = max(0.75, min(1.25, self.inflation))
        if abs(self.inflation - old_inflation) > 0.01:
            changes["inflation"] = (old_inflation, self.inflation)

        # Job market fluctuation
        old_job_market = self.job_market
        noise = random.gauss(0, volatility * 1.2)
        self.job_market_momentum = (
            self.job_market_momentum * 0.7 +
            noise +
            (1.0 - self.job_market) * reversion_strength
        )
        self.job_market += self.job_market_momentum
        self.job_market = max(0.65, min(1.35, self.job_market))
        if abs(self.job_market - old_job_market) > 0.01:
            changes["job_market"] = (old_job_market, self.job_market)

        # Opportunity level (more volatile, less momentum)
        old_opportunity = self.opportunity_level
        noise = random.gauss(0, volatility * 2)
        self.opportunity_level += noise + (1.0 - self.opportunity_level) * 0.1
        self.opportunity_level = max(0.5, min(1.5, self.opportunity_level))
        if abs(self.opportunity_level - old_opportunity) > 0.02:
            changes["opportunity"] = (old_opportunity, self.opportunity_level)

        # Track boom/recession
        if self.job_market > 1.15 and self.inflation < 1.1:
            self.days_in_boom += 1
            self.days_in_recession = 0
        elif self.job_market < 0.85 or self.inflation > 1.15:
            self.days_in_recession += 1
            self.days_in_boom = 0
        else:
            self.days_in_boom = 0
            self.days_in_recession = 0

        return changes

    def apply_event(self, event_type: str, magnitude: float = 1.0) -> None:
        """Apply a world event's effect on economy."""
        self.current_event = event_type

        if event_type == "boom":
            self.job_market = min(1.35, self.job_market + 0.15 * magnitude)
            self.opportunity_level = min(1.5, self.opportunity_level + 0.2 * magnitude)
            self.inflation += 0.05 * magnitude
        elif event_type == "recession":
            self.job_market = max(0.65, self.job_market - 0.15 * magnitude)
            self.opportunity_level = max(0.5, self.opportunity_level - 0.15 * magnitude)
            self.inflation += 0.08 * magnitude
        elif event_type == "festival":
            self.opportunity_level = min(1.5, self.opportunity_level + 0.1 * magnitude)
        elif event_type == "crisis":
            self.job_market = max(0.65, self.job_market - 0.1 * magnitude)

    def clear_event(self) -> None:
        """Clear current event."""
        self.current_event = None

    def get_cost_modifier(self) -> float:
        """Get cost of living modifier based on inflation."""
        return self.inflation

    def get_job_search_modifier(self) -> float:
        """Get job search success modifier."""
        return self.job_market

    def get_luck_factor(self) -> float:
        """Get random luck factor for earnings."""
        # Base on opportunity level with some randomness
        base = self.opportunity_level
        luck = random.gauss(base, 0.1)
        return max(0.8, min(1.3, luck))

    def describe(self) -> str:
        """Human-readable economy description."""
        if self.days_in_boom >= 3:
            status = "BOOM 📈"
        elif self.days_in_recession >= 3:
            status = "RECESSION 📉"
        else:
            status = "Normal"

        return (
            f"Economy: {status} | "
            f"Inflation: {self.inflation:.2f} | "
            f"Job Market: {self.job_market:.2f} | "
            f"Opportunity: {self.opportunity_level:.2f}"
        )

    def to_dict(self) -> dict:
        """Serialize for logging."""
        return {
            "inflation": round(self.inflation, 3),
            "job_market": round(self.job_market, 3),
            "opportunity_level": round(self.opportunity_level, 3),
            "days_in_boom": self.days_in_boom,
            "days_in_recession": self.days_in_recession,
            "current_event": self.current_event,
        }


@dataclass
class SpendingBehavior:
    """
    Individual spending habits based on personality and experience.
    Affects how much of cost_of_living an agent actually pays.
    """
    frugality: float = 0.5  # 0 = spender, 1 = very frugal

    # Learning from experience
    times_in_debt: int = 0
    times_wealthy: int = 0

    def __post_init__(self):
        self.frugality = max(0.0, min(1.0, self.frugality))

    @classmethod
    def from_personality(cls, discipline: float, greed: float, optimism: float) -> "SpendingBehavior":
        """Generate spending behavior from personality."""
        # Disciplined = frugal, Greedy = frugal (save money), Optimistic = spender
        base = 0.3 + discipline * 0.4 + greed * 0.2 - optimism * 0.2
        base += random.gauss(0, 0.1)
        return cls(frugality=max(0.1, min(0.9, base)))

    def get_cost_modifier(self) -> float:
        """Get personal cost modifier (frugal people spend less)."""
        # Range: 0.85 (very frugal) to 1.15 (spender)
        return 1.15 - (self.frugality * 0.3)

    def learn_from_experience(self, went_into_debt: bool, became_wealthy: bool) -> None:
        """Adjust spending based on life experience."""
        if went_into_debt:
            self.times_in_debt += 1
            # Debt makes people more frugal
            self.frugality = min(0.9, self.frugality + 0.03)

        if became_wealthy:
            self.times_wealthy += 1
            # Wealth can make people slightly less frugal
            self.frugality = max(0.2, self.frugality - 0.01)

    def describe(self) -> str:
        if self.frugality > 0.7:
            return "sangat hemat"
        elif self.frugality > 0.5:
            return "cukup hemat"
        elif self.frugality > 0.3:
            return "standar"
        else:
            return "boros"

    def to_dict(self) -> dict:
        return {
            "frugality": round(self.frugality, 3),
            "times_in_debt": self.times_in_debt,
            "description": self.describe(),
        }
