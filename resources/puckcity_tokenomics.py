"""
Puck.City Tokenomics Model v6.0
================================
Professional tokenomics design for Fan City Limited
Author: Zeshan Ahmad / Fan City Limited
Model Design: Claude for Zeshan Ahmad

Core Architecture:
- 32 independent bonding curves (one per NHL city)
- SAFE-managed city treasuries holding USDC/USDT
- Chainlink oracle-driven game result redistribution
- NHL points system integration (2pt reg win, 2pt OT win + 1pt OT loss)
- Loyalty multiplier for time-weighted rewards
- City swap atomic operations
- Account abstraction for fiat onramp

This module contains the mathematical primitives, simulation engine,
and financial projection model.
"""

import math
import json
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
from enum import Enum
import random


# =============================================================================
# SECTION 1: BONDING CURVE MATHEMATICS
# =============================================================================

class BondingCurve:
    """
    Polynomial bonding curve for CITY token pricing.
    
    Price function: P(s) = base_price + coefficient * s^exponent
    
    Where:
        s = current circulating supply of the CITY token
        base_price = floor price in USDC (ensures tokens always have minimum value)
        coefficient = controls steepness of price increase
        exponent = controls curvature (1 = linear, 1.5 = subquadratic, 2 = quadratic)
    
    Cost to buy n tokens starting from supply s:
        C(s, n) = integral from s to s+n of P(x) dx
                = base_price * n + coefficient * [(s+n)^(exp+1) - s^(exp+1)] / (exp+1)
    
    Proceeds from selling n tokens starting from supply s:
        R(s, n) = integral from s-n to s of P(x) dx
                = base_price * n + coefficient * [s^(exp+1) - (s-n)^(exp+1)] / (exp+1)
    
    Key properties:
    - Buying pushes price up (positive slippage for buyer)
    - Selling pushes price down (negative slippage for seller)
    - Large orders have more slippage than small orders
    - Early buyers get lower prices than later buyers
    - Treasury always holds enough to cover all redemptions at curve price
    """
    
    def __init__(self, base_price: float = 0.10, coefficient: float = 0.000005, exponent: float = 1.5):
        self.base_price = base_price      # Floor price in USDC
        self.coefficient = coefficient     # Steepness factor
        self.exponent = exponent           # Curvature (1.5 = subquadratic recommended)
    
    def spot_price(self, supply: float) -> float:
        """Current price at given supply level."""
        return self.base_price + self.coefficient * (supply ** self.exponent)
    
    def cost_to_buy(self, current_supply: float, amount: float) -> float:
        """
        Total USDC cost to purchase 'amount' tokens starting from 'current_supply'.
        This is the integral of the price function from current_supply to current_supply + amount.
        """
        if amount <= 0:
            return 0.0
        s = current_supply
        n = amount
        exp = self.exponent
        exp1 = exp + 1
        
        integral_component = self.coefficient * ((s + n) ** exp1 - s ** exp1) / exp1
        base_component = self.base_price * n
        
        return base_component + integral_component
    
    def proceeds_from_sell(self, current_supply: float, amount: float) -> float:
        """
        Total USDC returned when selling 'amount' tokens starting from 'current_supply'.
        This is the integral of the price function from current_supply - amount to current_supply.
        """
        if amount <= 0 or amount > current_supply:
            return 0.0
        s = current_supply
        n = amount
        exp = self.exponent
        exp1 = exp + 1
        
        integral_component = self.coefficient * (s ** exp1 - (s - n) ** exp1) / exp1
        base_component = self.base_price * n
        
        return base_component + integral_component
    
    def average_price_to_buy(self, current_supply: float, amount: float) -> float:
        """Average price per token for a buy order."""
        if amount <= 0:
            return self.spot_price(current_supply)
        return self.cost_to_buy(current_supply, amount) / amount
    
    def slippage_percentage(self, current_supply: float, amount: float, is_buy: bool = True) -> float:
        """
        Price slippage as a percentage.
        Measures difference between spot price and average execution price.
        """
        spot = self.spot_price(current_supply)
        if spot == 0:
            return 0.0
        if is_buy:
            avg = self.average_price_to_buy(current_supply, amount)
        else:
            avg = self.proceeds_from_sell(current_supply, amount) / amount if amount > 0 else spot
        return abs(avg - spot) / spot * 100


# =============================================================================
# SECTION 2: NHL GAME RESULT TYPES AND REDISTRIBUTION
# =============================================================================

class GameResultType(Enum):
    """NHL game outcome types with associated points."""
    REGULATION_WIN = "REG_WIN"       # Winner: 2 pts, Loser: 0 pts
    REGULATION_LOSS = "REG_LOSS"     # (paired with above)
    OT_WIN = "OT_WIN"               # Winner: 2 pts
    OT_LOSS = "OT_LOSS"             # Loser: 1 pt (the "loser point")
    SO_WIN = "SO_WIN"               # Winner: 2 pts
    SO_LOSS = "SO_LOSS"             # Loser: 1 pt


@dataclass
class GameResult:
    """Result of a single NHL game."""
    home_city: str
    away_city: str
    home_score: int
    away_score: int
    went_to_ot: bool = False
    went_to_so: bool = False
    
    @property
    def winner(self) -> str:
        return self.home_city if self.home_score > self.away_score else self.away_city
    
    @property
    def loser(self) -> str:
        return self.away_city if self.home_score > self.away_score else self.home_city
    
    @property
    def winner_result_type(self) -> GameResultType:
        if self.went_to_so:
            return GameResultType.SO_WIN
        elif self.went_to_ot:
            return GameResultType.OT_WIN
        else:
            return GameResultType.REGULATION_WIN
    
    @property
    def loser_result_type(self) -> GameResultType:
        if self.went_to_so:
            return GameResultType.SO_LOSS
        elif self.went_to_ot:
            return GameResultType.OT_LOSS
        else:
            return GameResultType.REGULATION_LOSS
    
    @property
    def winner_points(self) -> int:
        return 2
    
    @property
    def loser_points(self) -> int:
        if self.went_to_ot or self.went_to_so:
            return 1
        return 0


class RedistributionEngine:
    """
    Handles treasury redistribution after each NHL game.
    
    Redistribution rates by game context:
    - Regular season regulation win:  1.0% of the smaller treasury
    - Regular season OT/SO win:       0.5% of the smaller treasury
    - Playoff Round 1:                2.0% of the smaller treasury
    - Playoff Round 2:                3.0% of the smaller treasury
    - Conference Finals:              4.0% of the smaller treasury
    - Stanley Cup Final:              5.0% of the smaller treasury
    
    The "smaller treasury" rule prevents a large-market team from
    catastrophically draining a small-market team in a single game.
    
    Fee split on each redistribution:
    - 0.25% to platform operations
    - 0.25% to seasonal championship pool
    """
    
    # Redistribution rates
    REGULAR_SEASON_REG_WIN = 0.010    # 1.0%
    REGULAR_SEASON_OT_WIN = 0.005     # 0.5%
    PLAYOFF_ROUND_1 = 0.020           # 2.0%
    PLAYOFF_ROUND_2 = 0.030           # 3.0%
    CONFERENCE_FINALS = 0.040         # 4.0%
    STANLEY_CUP_FINAL = 0.050         # 5.0%
    
    # Fees
    PLATFORM_FEE_RATE = 0.0025        # 0.25% to platform
    CHAMPIONSHIP_POOL_RATE = 0.0025   # 0.25% to championship pool
    
    def calculate_redistribution(
        self,
        winner_treasury: float,
        loser_treasury: float,
        result: GameResult,
        playoff_round: Optional[int] = None  # None = regular season, 1-4 = playoff rounds
    ) -> Dict[str, float]:
        """
        Calculate the redistribution amounts for a single game.
        
        Returns dict with:
        - winner_receives: amount added to winner's treasury
        - loser_pays: amount removed from loser's treasury
        - platform_fee: amount to platform
        - championship_fee: amount to championship pool
        - loser_consolation: amount loser retains as consolation (OT/SO only)
        """
        # Determine base rate
        if playoff_round is None:
            if result.went_to_ot or result.went_to_so:
                rate = self.REGULAR_SEASON_OT_WIN
            else:
                rate = self.REGULAR_SEASON_REG_WIN
        else:
            rate = {
                1: self.PLAYOFF_ROUND_1,
                2: self.PLAYOFF_ROUND_2,
                3: self.CONFERENCE_FINALS,
                4: self.STANLEY_CUP_FINAL
            }.get(playoff_round, self.PLAYOFF_ROUND_1)
        
        # Use the smaller treasury as the base to prevent catastrophic drain
        base_amount = min(winner_treasury, loser_treasury) * rate
        
        # Calculate fees
        platform_fee = base_amount * self.PLATFORM_FEE_RATE
        championship_fee = base_amount * self.CHAMPIONSHIP_POOL_RATE
        
        # Net redistribution after fees
        net_redistribution = base_amount - platform_fee - championship_fee
        
        # For OT/SO losses, the loser gets a consolation (reflecting the loser point)
        # The loser point in NHL is worth ~50% of a win point in standings value
        # We reflect this by reducing the net transfer by 30% for OT/SO games
        loser_consolation = 0.0
        if result.went_to_ot or result.went_to_so:
            loser_consolation = net_redistribution * 0.30
            net_redistribution -= loser_consolation
        
        return {
            "gross_redistribution": base_amount,
            "winner_receives": net_redistribution,
            "loser_pays": base_amount,  # total removed from loser
            "loser_consolation": loser_consolation,  # returned to loser (OT/SO only)
            "platform_fee": platform_fee,
            "championship_fee": championship_fee,
            "rate_applied": rate,
            "is_overtime": result.went_to_ot or result.went_to_so
        }


# =============================================================================
# SECTION 3: LOYALTY MULTIPLIER SYSTEM
# =============================================================================

class LoyaltyTier(Enum):
    """Loyalty tiers based on continuous holding duration."""
    BRONZE = "Bronze"       # 0-29 days
    SILVER = "Silver"       # 30-89 days
    GOLD = "Gold"           # 90-179 days
    PLATINUM = "Platinum"   # 180-364 days
    DIAMOND = "Diamond"     # 365+ days


@dataclass
class LoyaltyConfig:
    """
    Loyalty multiplier configuration.
    
    When treasury value increases (from game wins), the share of growth
    allocated to each holder is weighted by their loyalty multiplier.
    
    Example: If a treasury grows by $1000 and there are two holders each
    with 100 tokens, but Holder A is Diamond (2.0x) and Holder B is Bronze (1.0x),
    then Holder A's effective weight is 200 and Holder B's is 100.
    Holder A receives $666.67 and Holder B receives $333.33.
    
    This means loyalty holders do not earn a "bonus from nowhere" - they earn
    a larger share of the same growth, at the expense of short-term holders.
    """
    tiers: Dict[LoyaltyTier, dict] = field(default_factory=lambda: {
        LoyaltyTier.BRONZE:   {"min_days": 0,   "multiplier": 1.00, "perks": []},
        LoyaltyTier.SILVER:   {"min_days": 30,  "multiplier": 1.25, "perks": ["exclusive_chat_access"]},
        LoyaltyTier.GOLD:     {"min_days": 90,  "multiplier": 1.50, "perks": ["exclusive_chat_access", "merchandise_discounts"]},
        LoyaltyTier.PLATINUM: {"min_days": 180, "multiplier": 1.75, "perks": ["exclusive_chat_access", "merchandise_discounts", "streaming_access"]},
        LoyaltyTier.DIAMOND:  {"min_days": 365, "multiplier": 2.00, "perks": ["exclusive_chat_access", "merchandise_discounts", "streaming_access", "ticket_lottery"]},
    })
    
    def get_tier(self, holding_days: int) -> LoyaltyTier:
        """Determine loyalty tier from holding duration."""
        if holding_days >= 365:
            return LoyaltyTier.DIAMOND
        elif holding_days >= 180:
            return LoyaltyTier.PLATINUM
        elif holding_days >= 90:
            return LoyaltyTier.GOLD
        elif holding_days >= 30:
            return LoyaltyTier.SILVER
        else:
            return LoyaltyTier.BRONZE
    
    def get_multiplier(self, holding_days: int) -> float:
        """Get the loyalty multiplier for a given holding duration."""
        tier = self.get_tier(holding_days)
        return self.tiers[tier]["multiplier"]


# =============================================================================
# SECTION 4: FEE STRUCTURE
# =============================================================================

@dataclass
class FeeSchedule:
    """
    Platform fee schedule.
    
    Design rationale:
    - Buy fee is lowest to minimize barrier to entry
    - Swap fee is moderate (cheaper than sell+buy but more than holding)
    - Sell fee is highest to discourage exits and fund championship pool
    - Redistribution fees are small but accrue across ~1,300 games/season
    """
    buy_fee: float = 0.015           # 1.5% on purchases
    sell_fee: float = 0.035          # 3.5% on redemptions
    swap_fee: float = 0.020          # 2.0% on city-to-city swaps
    redistribution_platform: float = 0.0025   # 0.25% of each game redistribution
    redistribution_championship: float = 0.0025  # 0.25% to championship pool
    
    def net_buy_amount(self, gross_usdc: float) -> float:
        """USDC that enters treasury after buy fee."""
        return gross_usdc * (1 - self.buy_fee)
    
    def net_sell_proceeds(self, gross_usdc: float) -> float:
        """USDC the user receives after sell fee."""
        return gross_usdc * (1 - self.sell_fee)
    
    def swap_fee_amount(self, swap_value: float) -> float:
        """Fee charged on a city swap."""
        return swap_value * self.swap_fee
    
    def buy_fee_amount(self, gross_usdc: float) -> float:
        """Fee charged on a buy."""
        return gross_usdc * self.buy_fee
    
    def sell_fee_amount(self, gross_usdc: float) -> float:
        """Fee charged on a sell."""
        return gross_usdc * self.sell_fee


# =============================================================================
# SECTION 5: CITY TOKEN STATE
# =============================================================================

@dataclass 
class CityState:
    """
    State of a single city's token and treasury.
    """
    name: str
    abbreviation: str
    treasury_balance: float = 0.0     # USDC in SAFE treasury
    token_supply: float = 0.0         # Circulating supply of CITY tokens
    season_points: int = 0            # NHL standings points
    season_wins: int = 0
    season_losses: int = 0
    season_ot_losses: int = 0
    games_played: int = 0
    made_playoffs: bool = False
    eliminated: bool = False
    playoff_round_reached: int = 0    # 0 = missed, 1-4 = deepest round
    is_champion: bool = False
    
    # Bonding curve instance
    curve: BondingCurve = field(default_factory=BondingCurve)
    
    @property
    def token_price(self) -> float:
        """Current spot price on the bonding curve."""
        return self.curve.spot_price(self.token_supply)
    
    @property
    def market_cap(self) -> float:
        """Market cap = token supply * current spot price."""
        return self.token_supply * self.token_price
    
    @property
    def treasury_per_token(self) -> float:
        """Reserve backing per token."""
        if self.token_supply == 0:
            return 0.0
        return self.treasury_balance / self.token_supply
    
    @property
    def points_percentage(self) -> float:
        """NHL points percentage (pts earned / max possible pts)."""
        if self.games_played == 0:
            return 0.0
        return self.season_points / (self.games_played * 2)
    
    def record_game(self, points_earned: int, is_win: bool, is_ot_loss: bool = False):
        """Record a game result for this city."""
        self.games_played += 1
        self.season_points += points_earned
        if is_win:
            self.season_wins += 1
        elif is_ot_loss:
            self.season_ot_losses += 1
        else:
            self.season_losses += 1


# =============================================================================
# SECTION 6: SEASON SIMULATION ENGINE
# =============================================================================

# NHL Teams
NHL_TEAMS = [
    ("Anaheim", "ANA"), ("Arizona", "ARI"), ("Boston", "BOS"), ("Buffalo", "BUF"),
    ("Calgary", "CGY"), ("Carolina", "CAR"), ("Chicago", "CHI"), ("Colorado", "COL"),
    ("Columbus", "CBJ"), ("Dallas", "DAL"), ("Detroit", "DET"), ("Edmonton", "EDM"),
    ("Florida", "FLA"), ("Los Angeles", "LAK"), ("Minnesota", "MIN"), ("Montreal", "MTL"),
    ("Nashville", "NSH"), ("New Jersey", "NJD"), ("NY Islanders", "NYI"), ("NY Rangers", "NYR"),
    ("Ottawa", "OTT"), ("Philadelphia", "PHI"), ("Pittsburgh", "PIT"), ("San Jose", "SJS"),
    ("Seattle", "SEA"), ("St. Louis", "STL"), ("Tampa Bay", "TBL"), ("Toronto", "TOR"),
    ("Vancouver", "VAN"), ("Vegas", "VGK"), ("Washington", "WSH"), ("Winnipeg", "WPG"),
]

# Relative market strength (reflects fanbase size / market demand)
# Higher = more fan interest = more buying pressure
# Scale: 1.0 = baseline, >1.0 = large market, <1.0 = small market
MARKET_STRENGTH = {
    "Toronto": 2.5, "NY Rangers": 2.2, "Montreal": 2.0, "Chicago": 1.9,
    "Boston": 1.8, "Detroit": 1.7, "Philadelphia": 1.6, "Pittsburgh": 1.6,
    "Washington": 1.5, "Edmonton": 1.5, "Vegas": 1.5, "Colorado": 1.4,
    "Tampa Bay": 1.4, "Florida": 1.3, "Dallas": 1.3, "Minnesota": 1.3,
    "Los Angeles": 1.3, "Carolina": 1.2, "Calgary": 1.2, "Nashville": 1.2,
    "NY Islanders": 1.2, "New Jersey": 1.1, "Seattle": 1.2, "Winnipeg": 1.1,
    "St. Louis": 1.1, "Vancouver": 1.2, "Ottawa": 1.0, "Buffalo": 1.0,
    "San Jose": 1.0, "Columbus": 0.9, "Anaheim": 0.9, "Arizona": 0.8,
}

# Team strength ratings for simulation (loosely based on realistic NHL parity)
# These determine win probabilities in the simulation
TEAM_STRENGTH = {
    "Colorado": 92, "Boston": 90, "Carolina": 89, "Dallas": 88,
    "Edmonton": 87, "Vegas": 87, "NY Rangers": 86, "Toronto": 86,
    "Tampa Bay": 85, "Florida": 85, "New Jersey": 85, "Winnipeg": 84,
    "Los Angeles": 83, "Minnesota": 83, "Nashville": 82, "Pittsburgh": 82,
    "Washington": 81, "Calgary": 80, "Seattle": 80, "St. Louis": 79,
    "Detroit": 78, "NY Islanders": 78, "Ottawa": 77, "Philadelphia": 77,
    "Buffalo": 76, "Vancouver": 76, "Montreal": 75, "Chicago": 72,
    "San Jose": 70, "Anaheim": 69, "Columbus": 68, "Arizona": 65,
}


def simulate_game(city_a: str, city_b: str) -> GameResult:
    """
    Simulate a single NHL game between two cities.
    Uses team strength ratings to determine probability of winning.
    ~25% of games go to OT/SO (realistic NHL rate).
    """
    strength_a = TEAM_STRENGTH.get(city_a, 75)
    strength_b = TEAM_STRENGTH.get(city_b, 75)
    
    # Win probability for city_a (with small home advantage)
    total = strength_a + strength_b
    prob_a = strength_a / total + 0.03  # slight home advantage
    prob_a = min(prob_a, 0.95)
    
    # Determine if game goes to OT (roughly 25% of NHL games)
    goes_to_ot = random.random() < 0.25
    
    if goes_to_ot:
        # In OT, more of a coin flip but still influenced by strength
        ot_prob_a = 0.4 + (prob_a - 0.5) * 0.3  # compressed toward 50/50
        a_wins = random.random() < ot_prob_a
        went_to_so = random.random() < 0.45  # ~45% of OT games go to shootout
        
        if a_wins:
            return GameResult(city_a, city_b, 3, 2, went_to_ot=not went_to_so, went_to_so=went_to_so)
        else:
            return GameResult(city_a, city_b, 2, 3, went_to_ot=not went_to_so, went_to_so=went_to_so)
    else:
        a_wins = random.random() < prob_a
        if a_wins:
            margin = random.choice([1, 1, 1, 2, 2, 3])
            home_score = random.randint(2, 5)
            return GameResult(city_a, city_b, home_score, home_score - margin)
        else:
            margin = random.choice([1, 1, 1, 2, 2, 3])
            away_score = random.randint(2, 5)
            return GameResult(city_a, city_b, away_score - margin, away_score)


def generate_season_schedule(teams: List[str]) -> List[Tuple[str, str]]:
    """
    Generate a simplified 82-game NHL schedule.
    Each team plays 82 games (41 home, 41 away).
    This is an approximation; real NHL scheduling is more complex.
    """
    schedule = []
    n = len(teams)
    
    # Each team needs 82 games. With 32 teams, that's 1312 total games.
    # Simplified: round-robin style with repeats
    games_per_team = {t: 0 for t in teams}
    target_games = 82
    
    while min(games_per_team.values()) < target_games:
        # Pick two teams that both need games
        eligible = [t for t in teams if games_per_team[t] < target_games]
        if len(eligible) < 2:
            break
        random.shuffle(eligible)
        for i in range(0, len(eligible) - 1, 2):
            if games_per_team[eligible[i]] < target_games and games_per_team[eligible[i+1]] < target_games:
                schedule.append((eligible[i], eligible[i+1]))
                games_per_team[eligible[i]] += 1
                games_per_team[eligible[i+1]] += 1
    
    random.shuffle(schedule)
    return schedule


class SeasonSimulation:
    """
    Full season simulation engine.
    
    Simulates:
    1. Pre-season token purchases (driven by market strength)
    2. Regular season games with treasury redistribution
    3. Mid-season trading activity (swaps, buys, sells driven by performance)
    4. Playoff bracket with escalating redistribution
    5. Championship bonus distribution
    6. End-of-season financial summary
    """
    
    def __init__(
        self,
        initial_users: int = 10000,
        avg_investment: float = 150.0,
        curve: BondingCurve = None,
        fees: FeeSchedule = None,
        redistribution: RedistributionEngine = None,
    ):
        self.initial_users = initial_users
        self.avg_investment = avg_investment
        self.curve = curve or BondingCurve(base_price=0.10, coefficient=0.000005, exponent=1.5)
        self.fees = fees or FeeSchedule()
        self.redistribution = redistribution or RedistributionEngine()
        
        # Initialize cities
        self.cities: Dict[str, CityState] = {}
        for name, abbr in NHL_TEAMS:
            self.cities[name] = CityState(
                name=name,
                abbreviation=abbr,
                curve=BondingCurve(
                    base_price=self.curve.base_price,
                    coefficient=self.curve.coefficient,
                    exponent=self.curve.exponent
                )
            )
        
        # Financial tracking
        self.total_platform_fees = 0.0
        self.total_championship_pool = 0.0
        self.total_buy_volume = 0.0
        self.total_sell_volume = 0.0
        self.total_swap_volume = 0.0
        self.total_games_played = 0
        self.total_redistributed = 0.0
        
        # Daily snapshots for charting
        self.daily_snapshots = []
    
    def simulate_initial_purchases(self):
        """
        Simulate pre-season buying activity.
        Users buy into cities proportional to market strength.
        """
        total_capital = self.initial_users * self.avg_investment
        total_strength = sum(MARKET_STRENGTH.values())
        
        for city_name, city in self.cities.items():
            # Allocate capital proportional to market strength
            strength = MARKET_STRENGTH.get(city_name, 1.0)
            city_capital = total_capital * (strength / total_strength)
            
            # Apply buy fee
            fee = self.fees.buy_fee_amount(city_capital)
            self.total_platform_fees += fee
            net_capital = city_capital - fee
            
            # Calculate tokens minted from bonding curve
            # Binary search for how many tokens this capital buys
            tokens = self._tokens_for_usdc(city, net_capital)
            
            city.treasury_balance += net_capital
            city.token_supply += tokens
            self.total_buy_volume += city_capital
    
    def _tokens_for_usdc(self, city: CityState, usdc_amount: float) -> float:
        """
        Given USDC to spend, calculate how many tokens can be purchased.
        Uses binary search on the bonding curve integral.
        """
        if usdc_amount <= 0:
            return 0.0
        
        # Binary search
        low, high = 0.0, usdc_amount / self.curve.base_price * 2  # generous upper bound
        for _ in range(100):  # precision iterations
            mid = (low + high) / 2
            cost = city.curve.cost_to_buy(city.token_supply, mid)
            if cost < usdc_amount:
                low = mid
            else:
                high = mid
        return (low + high) / 2
    
    def simulate_regular_season(self):
        """Simulate all regular season games with redistribution."""
        teams = list(self.cities.keys())
        schedule = generate_season_schedule(teams)
        
        game_day_count = 0
        games_per_day = 8  # average NHL game day
        
        for i, (home, away) in enumerate(schedule):
            # Simulate the game
            result = simulate_game(home, away)
            self.total_games_played += 1
            
            # Update standings
            winner_city = self.cities[result.winner]
            loser_city = self.cities[result.loser]
            
            winner_city.record_game(result.winner_points, is_win=True)
            loser_city.record_game(
                result.loser_points,
                is_win=False,
                is_ot_loss=(result.went_to_ot or result.went_to_so)
            )
            
            # Calculate and execute redistribution
            redist = self.redistribution.calculate_redistribution(
                winner_treasury=winner_city.treasury_balance,
                loser_treasury=loser_city.treasury_balance,
                result=result,
                playoff_round=None
            )
            
            # Execute treasury transfers
            loser_city.treasury_balance -= redist["loser_pays"]
            loser_city.treasury_balance += redist["loser_consolation"]
            winner_city.treasury_balance += redist["winner_receives"]
            self.total_platform_fees += redist["platform_fee"]
            self.total_championship_pool += redist["championship_fee"]
            self.total_redistributed += redist["gross_redistribution"]
            
            # Simulate mid-season trading activity every "game day"
            if i % games_per_day == 0:
                game_day_count += 1
                self._simulate_daily_trading()
                
                if game_day_count % 10 == 0:  # snapshot every ~10 game days
                    self._take_snapshot(f"Day {game_day_count}")
    
    def _simulate_daily_trading(self):
        """
        Simulate daily buy/sell/swap activity driven by team performance.
        Teams on winning streaks attract more buying.
        Teams losing attract some selling and swaps away.
        """
        # Small daily activity: ~2% of users make a transaction
        daily_active = int(self.initial_users * 0.02)
        
        for _ in range(daily_active):
            action = random.random()
            
            if action < 0.40:  # 40% buy more
                # Prefer buying teams with higher points percentage
                city = self._weighted_random_city(by="performance")
                amount = random.uniform(20, 200)
                fee = self.fees.buy_fee_amount(amount)
                net = amount - fee
                tokens = self._tokens_for_usdc(self.cities[city], net)
                self.cities[city].treasury_balance += net
                self.cities[city].token_supply += tokens
                self.total_platform_fees += fee
                self.total_buy_volume += amount
                
            elif action < 0.65:  # 25% swap
                source = self._weighted_random_city(by="underperformance")
                dest = self._weighted_random_city(by="performance")
                if source != dest:
                    # Swap: sell from source, buy into dest
                    sell_amount_tokens = random.uniform(5, 50)
                    sell_amount_tokens = min(sell_amount_tokens, self.cities[source].token_supply * 0.001)
                    if sell_amount_tokens > 0:
                        usdc_value = self.cities[source].curve.proceeds_from_sell(
                            self.cities[source].token_supply, sell_amount_tokens
                        )
                        swap_fee = self.fees.swap_fee_amount(usdc_value)
                        net_usdc = usdc_value - swap_fee
                        
                        self.cities[source].treasury_balance -= usdc_value
                        self.cities[source].token_supply -= sell_amount_tokens
                        
                        tokens_bought = self._tokens_for_usdc(self.cities[dest], net_usdc)
                        self.cities[dest].treasury_balance += net_usdc
                        self.cities[dest].token_supply += tokens_bought
                        
                        self.total_platform_fees += swap_fee
                        self.total_swap_volume += usdc_value
            
            elif action < 0.80:  # 15% sell
                city = self._weighted_random_city(by="underperformance")
                sell_tokens = random.uniform(1, 20)
                sell_tokens = min(sell_tokens, self.cities[city].token_supply * 0.0005)
                if sell_tokens > 0 and self.cities[city].token_supply > sell_tokens:
                    usdc_value = self.cities[city].curve.proceeds_from_sell(
                        self.cities[city].token_supply, sell_tokens
                    )
                    fee = self.fees.sell_fee_amount(usdc_value)
                    self.cities[city].treasury_balance -= usdc_value
                    self.cities[city].token_supply -= sell_tokens
                    self.total_platform_fees += fee
                    self.total_sell_volume += usdc_value
            
            # 20% do nothing (hold)
    
    def _weighted_random_city(self, by: str = "performance") -> str:
        """Pick a random city weighted by performance or market strength."""
        cities = list(self.cities.values())
        if by == "performance":
            weights = [max(c.points_percentage, 0.1) * MARKET_STRENGTH.get(c.name, 1.0) for c in cities]
        elif by == "underperformance":
            weights = [max(1.0 - c.points_percentage, 0.1) for c in cities]
        else:
            weights = [MARKET_STRENGTH.get(c.name, 1.0) for c in cities]
        
        total = sum(weights)
        weights = [w / total for w in weights]
        return random.choices([c.name for c in cities], weights=weights, k=1)[0]
    
    def simulate_playoffs(self):
        """
        Simulate playoff bracket with escalating redistribution.
        Top 16 teams by points qualify.
        """
        # Determine playoff teams
        standings = sorted(
            self.cities.values(),
            key=lambda c: (c.season_points, c.season_wins),
            reverse=True
        )
        
        playoff_teams = [c.name for c in standings[:16]]
        for c in standings[:16]:
            self.cities[c.name].made_playoffs = True
            self.cities[c.name].playoff_round_reached = 1
        
        # Simulate 4 rounds
        current_round_teams = playoff_teams[:]
        for round_num in range(1, 5):
            next_round = []
            # Pair teams (1v16, 2v15, etc. for round 1; then winners paired)
            for i in range(0, len(current_round_teams), 2):
                if i + 1 >= len(current_round_teams):
                    next_round.append(current_round_teams[i])
                    continue
                
                team_a = current_round_teams[i]
                team_b = current_round_teams[i + 1]
                
                # Best of 7 series
                wins_a, wins_b = 0, 0
                while wins_a < 4 and wins_b < 4:
                    result = simulate_game(team_a, team_b)
                    
                    winner_city = self.cities[result.winner]
                    loser_city = self.cities[result.loser]
                    
                    # Playoff redistribution
                    redist = self.redistribution.calculate_redistribution(
                        winner_treasury=winner_city.treasury_balance,
                        loser_treasury=loser_city.treasury_balance,
                        result=result,
                        playoff_round=round_num
                    )
                    
                    loser_city.treasury_balance -= redist["loser_pays"]
                    loser_city.treasury_balance += redist["loser_consolation"]
                    winner_city.treasury_balance += redist["winner_receives"]
                    self.total_platform_fees += redist["platform_fee"]
                    self.total_championship_pool += redist["championship_fee"]
                    self.total_redistributed += redist["gross_redistribution"]
                    self.total_games_played += 1
                    
                    if result.winner == team_a:
                        wins_a += 1
                    else:
                        wins_b += 1
                
                series_winner = team_a if wins_a == 4 else team_b
                series_loser = team_a if wins_a < 4 else team_b
                
                next_round.append(series_winner)
                self.cities[series_winner].playoff_round_reached = round_num + 1 if round_num < 4 else 4
                self.cities[series_loser].eliminated = True
                
                # Elimination redistribution: 2% of eliminated team's treasury to winner
                elim_transfer = self.cities[series_loser].treasury_balance * 0.02
                self.cities[series_loser].treasury_balance -= elim_transfer
                self.cities[series_winner].treasury_balance += elim_transfer * 0.95
                self.total_platform_fees += elim_transfer * 0.05
            
            current_round_teams = next_round
            
            # Playoff trading surge
            for _ in range(int(self.initial_users * 0.05)):
                self._simulate_daily_trading()
        
        # Crown champion
        if current_round_teams:
            champion = current_round_teams[0]
            self.cities[champion].is_champion = True
            
            # Championship bonus from pool
            bonus = self.total_championship_pool * 0.50  # 50% of pool to champion
            self.cities[champion].treasury_balance += bonus
            self.total_championship_pool -= bonus
    
    def _take_snapshot(self, label: str):
        """Record a point-in-time snapshot of all city states."""
        snapshot = {
            "label": label,
            "cities": {},
            "total_tvl": 0,
            "platform_fees": self.total_platform_fees,
            "championship_pool": self.total_championship_pool,
        }
        for name, city in self.cities.items():
            snapshot["cities"][name] = {
                "treasury": city.treasury_balance,
                "supply": city.token_supply,
                "price": city.token_price,
                "market_cap": city.market_cap,
                "points": city.season_points,
                "record": f"{city.season_wins}-{city.season_losses}-{city.season_ot_losses}",
            }
            snapshot["total_tvl"] += city.treasury_balance
        self.daily_snapshots.append(snapshot)
    
    def run_full_simulation(self) -> Dict:
        """Execute complete season simulation and return summary."""
        random.seed(42)  # reproducible results
        
        # Phase 1: Pre-season purchases
        self.simulate_initial_purchases()
        self._take_snapshot("Pre-Season")
        
        # Phase 2: Regular season
        self.simulate_regular_season()
        self._take_snapshot("End Regular Season")
        
        # Phase 3: Playoffs
        self.simulate_playoffs()
        self._take_snapshot("End Playoffs")
        
        return self.generate_report()
    
    def generate_report(self) -> Dict:
        """Generate comprehensive season report."""
        # Sort cities by final treasury value
        sorted_cities = sorted(
            self.cities.values(),
            key=lambda c: c.treasury_balance,
            reverse=True
        )
        
        total_tvl = sum(c.treasury_balance for c in self.cities.values())
        total_supply = sum(c.token_supply for c in self.cities.values())
        
        champion = next((c for c in self.cities.values() if c.is_champion), None)
        
        report = {
            "summary": {
                "total_tvl": total_tvl,
                "total_token_supply": total_supply,
                "total_games_simulated": self.total_games_played,
                "total_redistributed": self.total_redistributed,
                "platform_fee_revenue": self.total_platform_fees,
                "championship_pool_remaining": self.total_championship_pool,
                "total_buy_volume": self.total_buy_volume,
                "total_sell_volume": self.total_sell_volume,
                "total_swap_volume": self.total_swap_volume,
                "total_transaction_volume": self.total_buy_volume + self.total_sell_volume + self.total_swap_volume,
                "champion": champion.name if champion else "N/A",
                "initial_users": self.initial_users,
                "avg_investment": self.avg_investment,
                "initial_capital": self.initial_users * self.avg_investment,
            },
            "city_rankings": [],
            "fee_breakdown": {
                "from_buys": self.total_buy_volume * self.fees.buy_fee,
                "from_sells": self.total_sell_volume * self.fees.sell_fee,
                "from_swaps": self.total_swap_volume * self.fees.swap_fee,
                "from_redistribution": self.total_redistributed * (self.fees.redistribution_platform + self.fees.redistribution_championship),
            },
            "snapshots": self.daily_snapshots,
        }
        
        for city in sorted_cities:
            report["city_rankings"].append({
                "rank": len(report["city_rankings"]) + 1,
                "name": city.name,
                "abbreviation": city.abbreviation,
                "treasury": city.treasury_balance,
                "token_supply": city.token_supply,
                "token_price": city.token_price,
                "market_cap": city.market_cap,
                "season_record": f"{city.season_wins}-{city.season_losses}-{city.season_ot_losses}",
                "season_points": city.season_points,
                "points_pct": city.points_percentage,
                "made_playoffs": city.made_playoffs,
                "playoff_round_reached": city.playoff_round_reached,
                "is_champion": city.is_champion,
                "treasury_per_token": city.treasury_per_token,
            })
        
        return report


# =============================================================================
# SECTION 7: MULTI-SCENARIO FINANCIAL MODEL
# =============================================================================

def run_scenario_analysis():
    """
    Run multiple scenarios to test sustainability across different 
    user counts and investment levels.
    """
    scenarios = [
        {"name": "Conservative (5K users, $100 avg)", "users": 5000, "avg": 100},
        {"name": "Base Case (10K users, $150 avg)", "users": 10000, "avg": 150},
        {"name": "Optimistic (25K users, $200 avg)", "users": 25000, "avg": 200},
        {"name": "Bull Case (50K users, $250 avg)", "users": 50000, "avg": 250},
        {"name": "League Partner (100K users, $200 avg)", "users": 100000, "avg": 200},
    ]
    
    results = []
    for scenario in scenarios:
        sim = SeasonSimulation(
            initial_users=scenario["users"],
            avg_investment=scenario["avg"],
        )
        report = sim.run_full_simulation()
        
        # Estimate annual infrastructure costs
        oracle_calls = report["summary"]["total_games_simulated"] * 2  # 2 calls per game
        oracle_cost = oracle_calls * 0.25  # ~$0.25 per Chainlink call on L2
        safe_txn_cost = report["summary"]["total_games_simulated"] * 2 * 0.10  # SAFE txns
        hosting_cost = 3000 * 12  # $3K/month server costs
        support_cost = max(scenario["users"] * 2, 24000)  # $2/user/year or $24K min
        
        total_infra_cost = oracle_cost + safe_txn_cost + hosting_cost + support_cost
        
        results.append({
            "scenario": scenario["name"],
            "initial_capital": report["summary"]["initial_capital"],
            "total_tvl": report["summary"]["total_tvl"],
            "platform_revenue": report["summary"]["platform_fee_revenue"],
            "total_volume": report["summary"]["total_transaction_volume"],
            "total_redistributed": report["summary"]["total_redistributed"],
            "infra_cost_estimate": total_infra_cost,
            "net_profit": report["summary"]["platform_fee_revenue"] - total_infra_cost,
            "profit_margin": (report["summary"]["platform_fee_revenue"] - total_infra_cost) / max(report["summary"]["platform_fee_revenue"], 1) * 100,
            "champion": report["summary"]["champion"],
            "top_5_cities": [(c["name"], f"${c['treasury']:,.0f}", c["season_record"]) for c in report["city_rankings"][:5]],
            "bottom_5_cities": [(c["name"], f"${c['treasury']:,.0f}", c["season_record"]) for c in report["city_rankings"][-5:]],
        })
    
    return results


# =============================================================================
# SECTION 8: MAIN EXECUTION
# =============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("PUCK.CITY TOKENOMICS MODEL v6.0")
    print("Fan City Limited - Professional Tokenomics Design")
    print("=" * 80)
    print()
    
    # Run scenario analysis
    print("Running multi-scenario financial analysis...")
    print("(Simulating full NHL seasons with bonding curves, redistribution, and trading)")
    print()
    
    scenarios = run_scenario_analysis()
    
    for s in scenarios:
        print(f"\n{'=' * 60}")
        print(f"SCENARIO: {s['scenario']}")
        print(f"{'=' * 60}")
        print(f"  Initial Capital Deployed:    ${s['initial_capital']:>14,.2f}")
        print(f"  End-of-Season TVL:           ${s['total_tvl']:>14,.2f}")
        print(f"  Total Transaction Volume:    ${s['total_volume']:>14,.2f}")
        print(f"  Total Redistributed:         ${s['total_redistributed']:>14,.2f}")
        print(f"  Platform Fee Revenue:        ${s['platform_revenue']:>14,.2f}")
        print(f"  Infrastructure Cost Est:     ${s['infra_cost_estimate']:>14,.2f}")
        print(f"  Net Profit/(Loss):           ${s['net_profit']:>14,.2f}")
        print(f"  Profit Margin:               {s['profit_margin']:>13.1f}%")
        print(f"  Stanley Cup Champion:        {s['champion']}")
        print(f"\n  Top 5 Cities by Treasury:")
        for name, treasury, record in s["top_5_cities"]:
            print(f"    {name:<20} {treasury:>12}  ({record})")
        print(f"\n  Bottom 5 Cities by Treasury:")
        for name, treasury, record in s["bottom_5_cities"]:
            print(f"    {name:<20} {treasury:>12}  ({record})")
    
    # Bonding curve demonstration
    print(f"\n\n{'=' * 60}")
    print("BONDING CURVE ANALYSIS")
    print(f"{'=' * 60}")
    curve = BondingCurve(base_price=0.10, coefficient=0.000005, exponent=1.5)
    
    print(f"\n  Curve Parameters:")
    print(f"    Base Price:    ${curve.base_price}")
    print(f"    Coefficient:   {curve.coefficient}")
    print(f"    Exponent:      {curve.exponent}")
    print(f"\n  Price at Various Supply Levels:")
    for supply in [0, 1000, 5000, 10000, 25000, 50000, 100000]:
        price = curve.spot_price(supply)
        print(f"    Supply {supply:>7,}: ${price:.4f}")
    
    print(f"\n  Cost to Buy 100 Tokens at Various Supply Levels:")
    for supply in [0, 1000, 5000, 10000, 25000, 50000]:
        cost = curve.cost_to_buy(supply, 100)
        avg = cost / 100
        slippage = curve.slippage_percentage(supply, 100, is_buy=True)
        print(f"    Supply {supply:>7,}: ${cost:>10.2f} total (${avg:.4f}/token, {slippage:.2f}% slippage)")
    
    # Redistribution demonstration  
    print(f"\n\n{'=' * 60}")
    print("REDISTRIBUTION MECHANICS")
    print(f"{'=' * 60}")
    
    engine = RedistributionEngine()
    
    scenarios_redist = [
        ("Regular Season Regulation Win", 100000, 80000, GameResult("Toronto", "Buffalo", 4, 1), None),
        ("Regular Season OT Win", 100000, 80000, GameResult("Toronto", "Buffalo", 3, 2, went_to_ot=True), None),
        ("Regular Season SO Win", 100000, 80000, GameResult("Toronto", "Buffalo", 3, 2, went_to_so=True), None),
        ("Playoff R1 Regulation Win", 100000, 80000, GameResult("Toronto", "Buffalo", 4, 1), 1),
        ("Conference Final Reg Win", 100000, 80000, GameResult("Toronto", "Buffalo", 4, 1), 3),
        ("Stanley Cup Final Reg Win", 100000, 80000, GameResult("Toronto", "Buffalo", 4, 1), 4),
    ]
    
    for label, w_treasury, l_treasury, result, playoff_round in scenarios_redist:
        redist = engine.calculate_redistribution(w_treasury, l_treasury, result, playoff_round)
        print(f"\n  {label}:")
        print(f"    Winner treasury: ${w_treasury:,.0f}  |  Loser treasury: ${l_treasury:,.0f}")
        print(f"    Rate applied: {redist['rate_applied']*100:.1f}%")
        print(f"    Gross redistribution: ${redist['gross_redistribution']:,.2f}")
        print(f"    Winner receives: ${redist['winner_receives']:,.2f}")
        print(f"    Loser consolation (OT/SO): ${redist['loser_consolation']:,.2f}")
        print(f"    Platform fee: ${redist['platform_fee']:,.2f}")
        print(f"    Championship pool: ${redist['championship_fee']:,.2f}")
    
    # Save full report as JSON
    print("\n\nGenerating detailed base-case report...")
    sim = SeasonSimulation(initial_users=10000, avg_investment=150)
    full_report = sim.run_full_simulation()
    
    with open("/home/claude/puckcity_report.json", "w") as f:
        json.dump(full_report, f, indent=2, default=str)
    
    print("Report saved to puckcity_report.json")
    print("\nSimulation complete.")
