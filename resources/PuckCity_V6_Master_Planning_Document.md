# Puck.City V6.0 -- Master Planning Document

**Fan City Limited | Confidential**
**Author:** Zeshan Ahmad, Founder
**Date:** April 2026
**Status:** Pre-Development Planning

---

## Table of Contents

1. Executive Summary
2. What Puck.City Is
3. What Changed from V5 to V6
4. Core Concepts
5. NHL Rules Integration
6. Bonding Curve Design
7. Treasury Architecture
8. Game-Day Redistribution Mechanics
9. Fee Structure and Incentive Design
10. Loyalty Multiplier System
11. City Swap Mechanics
12. Season Lifecycle
13. Market Size Weighting and Natural Price Discovery
14. User Personas and Engagement Loops
15. Product Architecture
16. Screen-by-Screen Product Specification
17. Smart Contract Architecture
18. Oracle and Data Infrastructure
19. Account Abstraction and Fiat Onramp
20. Subgraph and Data Indexing
21. Financial Projections
22. Sustainability Analysis
23. Risk Matrix
24. League Partnership Strategy
25. Deployment Roadmap
26. Open Questions and Next Steps

---

## 1. Executive Summary

Puck.City is a city-based NHL fan engagement platform where users purchase tokens representing the fanbases of all 32 NHL cities. Each city has its own independent bonding curve and SAFE-managed USDC treasury. When real NHL games are played, Chainlink oracles deliver results on-chain, triggering treasury-to-treasury redistribution that rewards winning teams' holders and creates real financial stakes in on-ice performance. The platform supports year-round continuous engagement, city-to-city swaps for portfolio management, and a loyalty multiplier that rewards long-term committed fans with a larger share of treasury growth and real-world perks including game tickets, streaming subscriptions, and team memorabilia.

The system is designed from day one to be clean enough, transparent enough, and mainstream-friendly enough for the NHL itself to eventually adopt or partner with. Every dollar flows through auditable SAFE wallets on Base L2. Every redistribution is deterministic and verifiable. The platform generates revenue through asymmetric transaction fees (1.5% buy, 2.0% swap, 3.5% sell) and becomes self-sustaining at approximately 8,000 to 10,000 active users.

---

## 2. What Puck.City Is

Puck.City is a fan engagement platform, not a betting platform. The distinction is critical for regulatory positioning, league partnership viability, and user trust.

A fan stakes real money (USDC, USDT, or fiat via credit card) into a city's treasury by purchasing that city's token. There are 32 city tokens, one per NHL team. The value of holding a city token is driven by two forces: the on-ice performance of that city's team (which grows or shrinks the city's treasury through redistribution after each game) and the demand from other fans entering or exiting that city's token pool over time.

The platform is not gambling because there is no wagering on specific game outcomes, no odds, no spreads, and no house taking the other side of a bet. It is closer to a decentralized, performance-linked fan community investment, where the "investment" is in the strength and engagement of a city's fanbase.

The platform positions "city staking" as a middle ground between passive fandom (watching games, buying merchandise) and active sports betting (placing wagers on specific outcomes). City staking is long-term, community-oriented, and tied to seasonal performance rather than individual game results.

---

## 3. What Changed from V5 to V6

The V5 whitepaper had several structural problems that V6 addresses:

**PUCK token eliminated.** V5 required users to first buy PUCK tokens, then convert them to CITY tokens. This added friction, created a "is PUCK a security" regulatory question, and confused the value proposition. V6 lets users buy CITY tokens directly with USDC, USDT, or credit card. No intermediary token exists.

**Pricing formula fundamentally reworked.** V5's pricing formula operated at the aggregate level (total wins across all cities, total trading volume across all cities), which meant critical terms cancelled themselves out. The playoff demand factor always equaled 1 because S (playoff teams) always equaled E (eliminated teams) at 16 each. The win ratio was always 0.5 because total wins always equal total losses across the league. V6 uses independent bonding curves per city, where each city's price is driven by its own supply and demand. No artificial formulas are needed because the bonding curve itself is the price discovery mechanism.

**NHL points system properly integrated.** V5 did not differentiate between regulation wins and overtime/shootout wins. V6 implements the full NHL points system: 2 points for any win, 1 loser point for OT/SO losses in the regular season, and zero loser points in the playoffs (where there are no shootouts and overtime is continuous 20-minute periods until someone scores).

**Monolithic smart contract replaced with modular architecture.** V5's PuckCity.sol tried to inherit from ERC20 and ERC1155 simultaneously, causing function signature collisions and compilation errors. V6 uses six single-responsibility contracts (BondingCurveFactory, RedistributionEngine, LoyaltyTracker, OracleConsumer, TreasuryManager, EntryPoint) that communicate through well-defined interfaces.

**Chain migrated from Ethereum + Polygon to Base L2.** Base offers sub-cent gas costs, native USDC support, and alignment with the Coinbase ecosystem for fiat onramp. An entire season of on-chain operations costs approximately $350 to $500 in gas on Base, compared to thousands of dollars on Ethereum mainnet.

**Supply number contradictions resolved.** V5 stated total PUCK supply as 32,000,000 in one place, 3,200,000 in another, and 32,000 in a third. V6 has no fixed supply. Each city's token supply is dynamic, determined by the bonding curve. More buyers means more tokens minted. Sellers burn tokens and reduce supply.

**Continuous model adopted.** V5 was ambiguous about whether the platform reset each season. V6 explicitly uses a continuous model where treasuries persist across seasons, enabling year-round engagement through the draft lottery, free agency, trade deadlines, and preseason.

---

## 4. Core Concepts

### Concept 1: City Token as a Share of a City Treasury

Each CITY token represents a proportional claim on that city's treasury. The treasury holds real USDC in a SAFE (formerly Gnosis Safe) multisig wallet. When a user buys tokens, their payment (minus the platform fee) goes into the city's SAFE treasury, increasing the reserve backing. When a user sells or redeems tokens, they withdraw proportionally from the treasury, decreasing it.

The price is not arbitrary or formula-driven in the way V5 attempted. It is determined by the bonding curve: a mathematical function where each successive token costs slightly more than the last, creating automatic price discovery based on supply and demand.

### Concept 2: Game-Day Treasury Redistribution

After each NHL game, a Chainlink oracle delivers the result on-chain. The smart contract then executes a treasury-to-treasury transfer based on the outcome. The redistribution rate varies by game context (regular season vs. playoffs) and by how the game was decided (regulation vs. overtime/shootout in the regular season). The "smaller treasury" rule ensures redistribution is always calculated as a percentage of the smaller of the two treasuries involved, preventing large-market teams from catastrophically draining small-market teams.

### Concept 3: Continuous Engagement Model

Treasuries persist across seasons. Off-season trading continues. The draft lottery creates natural demand spikes for the winning team's token. Free agency moves drive swap activity as fans reassess team compositions. Trade deadline activity triggers portfolio rebalancing. The platform is a perpetual market with seasonal intensity cycles.

At season end, a championship bonus is distributed from a pool that accumulates throughout the season (funded by 0.25% of each redistribution). The champion city's treasury receives 50% of this pool. Smaller allocations go to the runner-up, conference finalists, and platform operations.

### Concept 4: Polynomial Bonding Curve Pricing

Each city token is priced according to a polynomial bonding curve: P(s) = $0.10 + 0.000005 * s^1.5, where s is the current circulating supply. Buying pushes price up (positive slippage for the buyer). Selling pushes price down. Large orders have more slippage than small orders. Early buyers get lower prices than later buyers. The treasury always holds enough USDC to cover all outstanding redemptions at the curve price, making the system solvent by construction.

### Concept 5: Asymmetric Fee Structure

The fee structure is deliberately asymmetric to create a behavioral hierarchy: holding is cheapest (free), swapping is moderate (2.0%), buying is low-friction (1.5%), and exiting is most expensive (3.5%). This rewards committed fans, enables portfolio management for traders, and funds platform operations plus the championship pool.

### Concept 6: Account Abstraction for Mainstream Access

Credit card users do not need a crypto wallet. The platform creates a smart contract wallet (ERC-4337 compliant) on their behalf. They authenticate with email or social login, pay with a credit card, and see city names and dollar amounts. They never interact with gas fees, transaction hashes, or wallet addresses. The blockchain is completely abstracted away. But every transaction still executes on-chain through auditable smart contracts, maintaining full transparency.

---

## 5. NHL Rules Integration

Getting the NHL rules right is non-negotiable for the product. Fans will immediately notice if the tokenomics do not match how the sport actually works.

### Regular Season Overtime and Shootout Rules

If a regular season game is tied after three 20-minute regulation periods (60 minutes total), the teams play a 5-minute, 3-on-3 overtime period. If still tied after the overtime period, the game goes to a shootout (alternating penalty shots until one team has an unbeatable lead).

The winner of a regular season game always receives 2 standings points, regardless of how the game was decided (regulation, overtime, or shootout). The loser receives 1 standings point if the game went to overtime or a shootout (the "loser point"), and 0 points if the game was decided in regulation.

This means regular season games distribute either 2 total points (regulation win: winner 2, loser 0) or 3 total points (OT/SO: winner 2, loser 1). This asymmetry is critical for the redistribution engine.

### Playoff Overtime Rules

Playoff games operate under completely different overtime rules. There are no shootouts in the NHL playoffs, period. If a playoff game is tied after regulation, teams play full 20-minute, 5-on-5 overtime periods. The first team to score wins the game. There is no time limit on overtime. Games can go to double overtime, triple overtime, or beyond. The longest playoff game in NHL history went to six overtime periods.

There are no loser points in the playoffs. The winner takes the game. The loser gets nothing. Whether the game ended in regulation or in quadruple overtime does not affect the standings or, in our system, the redistribution amount. A playoff win is a playoff win.

### Playoff Series Structure

Each playoff round is a best-of-7 series. The team that wins 4 games advances to the next round. The team that loses 4 games is eliminated from the playoffs. There are four rounds: Round 1 (8 series), Round 2 (4 series), Conference Finals (2 series), and the Stanley Cup Final (1 series).

16 teams qualify for the playoffs based on regular season performance. The top 3 teams in each division qualify automatically, plus 2 wild card spots per conference.

### Draft Lottery

After the regular season, the 16 teams that did not make the playoffs participate in the draft lottery. The lottery determines the order for selecting new players in the NHL Entry Draft, with the worst teams having the highest probability of winning the first overall pick. The draft lottery results are typically announced in mid-May and create significant news cycles. A team winning the first overall pick should see a natural demand spike for their token on the platform.

### Trade Deadline

The NHL trade deadline (typically in early March) is the last day teams can trade players for the current season. Teams that are contending for the playoffs often acquire new players, while teams out of contention trade away valuable players for draft picks and prospects. This creates significant narrative shifts that drive swap activity on the platform.

---

## 6. Bonding Curve Design

### Price Function

P(s) = BASE_PRICE + COEFFICIENT * s^EXPONENT

Where:
- s = current circulating supply of the CITY token
- BASE_PRICE = $0.10 USDC (floor price ensuring tokens always have minimum value)
- COEFFICIENT = 0.000005 (controls steepness of price increase)
- EXPONENT = 1.5 (subquadratic, balancing early-buyer reward with late-entrant accessibility)

### Why Exponent 1.5

A linear curve (exponent 1.0) means each token costs a fixed increment more than the last. This is too gentle; it does not sufficiently reward early buyers. A quadratic curve (exponent 2.0) means price accelerates sharply, making tokens prohibitively expensive at moderate supply levels and concentrating too much value in the hands of the earliest participants. The subquadratic exponent of 1.5 strikes a balance: early buyers are meaningfully rewarded, but the curve remains accessible for fans who join mid-season or in subsequent seasons.

### Implementation Detail

s^1.5 = s * sqrt(s). This avoids the need for a general power function on-chain, making the math exact and gas-efficient. The integral of s^1.5 is (2/5) * s^2.5 = (2/5) * s^2 * sqrt(s), which is used for cost-to-buy and proceeds-from-sell calculations.

### Cost to Buy (Integral)

The total cost to purchase n tokens starting from supply s is the definite integral of the price function:

C(s, n) = BASE_PRICE * n + COEFFICIENT * [(s+n)^2.5 - s^2.5] / 2.5

This means buying 100 tokens does not cost 100 times the spot price. It costs the area under the curve from s to s+100, which is slightly more due to positive slippage.

### Proceeds from Sell (Integral)

The total USDC returned when selling n tokens starting from supply s:

R(s, n) = BASE_PRICE * n + COEFFICIENT * [s^2.5 - (s-n)^2.5] / 2.5

### Tokens for Exact USDC (Binary Search)

Given a USDC amount, the contract calculates how many tokens can be purchased using binary search over the cost integral with 64 iterations, providing precision to approximately 1e-18.

### Price at Various Supply Levels

| Supply | Spot Price | Cost for 100 Tokens | Avg Price/Token | Buy Slippage |
|--------|-----------|---------------------|-----------------|--------------|
| 0 | $0.10 | $10.20 | $0.10 | 2.00% |
| 1,000 | $0.26 | $27.02 | $0.27 | 4.67% |
| 5,000 | $1.87 | $189.44 | $1.89 | 1.42% |
| 10,000 | $5.10 | $513.76 | $5.14 | 0.74% |
| 25,000 | $19.86 | $1,992.36 | $19.92 | 0.30% |
| 50,000 | $56.00 | $5,608.56 | $56.09 | 0.15% |
| 100,000 | $158.21 | -- | -- | -- |

### Curve Properties

- Slippage is highest at low supply (protecting against manipulation of new/small-market tokens) and decreases as supply grows (ensuring large-market tokens are liquid).
- The bonding curve ensures the treasury always holds enough USDC to cover all outstanding token redemptions at the curve price, making the system solvent by construction.
- All 32 cities start on the same curve. Market demand naturally produces different prices for different cities. No artificial market-size weighting is needed.

---

## 7. Treasury Architecture

### SAFE Wallet Structure

33 SAFE wallets total: one per NHL city (32) plus one platform treasury.

Each SAFE is configured with:
- 2 signers: the TreasuryManager smart contract (primary) and a platform admin key (emergency recovery)
- 1-of-2 threshold: either signer can execute; the contract signs automatically for normal operations
- AllowlistGuard: restricts transfers exclusively to other Puck.City SAFEs and whitelisted addresses
- All wallets deployed on Base L2 with native USDC

### Why SAFE

SAFE (formerly Gnosis Safe) is the most battle-tested multisig wallet infrastructure in the EVM ecosystem, securing over $100B in assets. Using SAFE for treasury management provides: on-chain auditability (every transaction is visible to anyone), programmable execution (the TreasuryManager contract can propose and execute transactions without human intervention), emergency recovery (the admin key can intervene if the contract is compromised), and credibility for league partnerships (the NHL can independently verify every dollar in every treasury at any time).

### Treasury Flows

- **Buy:** User's USDC flows through BondingCurveFactory to TreasuryManager, which deposits into the appropriate city SAFE. The buy fee is routed to the platform SAFE.
- **Sell:** TreasuryManager withdraws USDC from the city SAFE and sends it to the user. The sell fee is routed to the platform SAFE.
- **Swap:** TreasuryManager executes a SAFE-to-SAFE transfer between two city treasuries. The swap fee goes to the platform SAFE.
- **Redistribution:** After each game, TreasuryManager executes a SAFE-to-SAFE transfer from the losing city's treasury to the winning city's treasury, minus fees routed to the platform SAFE and championship pool.

---

## 8. Game-Day Redistribution Mechanics

### Regular Season Redistribution

After each regular season game, a percentage of the smaller treasury is transferred from the losing city to the winning city. The rate depends on how the game was decided:

**Regulation win (winner 2 pts, loser 0 pts):** 1.0% of the smaller treasury is the gross redistribution amount. The loser receives no consolation. This is the most punitive outcome for the losing team's holders.

**Overtime or shootout win (winner 2 pts, loser 1 pt):** 0.5% of the smaller treasury is the gross redistribution amount. 30% of the net redistribution (after fees) is returned to the loser's treasury as consolation, reflecting the value of the loser point. The loser point is worth real standings value in the NHL (it can be the difference between making the playoffs or missing them), and the consolation mechanism reflects this.

### Playoff Redistribution

Playoff games use escalating redistribution rates that increase with each round:

| Round | Rate | Rationale |
|-------|------|-----------|
| Round 1 | 2.0% of smaller treasury | Stakes increase with elimination risk |
| Round 2 | 3.0% | Deeper run, larger financial swings |
| Conference Finals | 4.0% | High drama, significant treasury impact |
| Stanley Cup Final | 5.0% | Peak stakes, maximum engagement |

There is no OT/SO consolation in the playoffs because there are no loser points. A playoff loss is a playoff loss whether the game ended in regulation or in quadruple overtime. The redistribution rate depends only on which round the series is in, not on how the individual game was decided.

### Smaller Treasury Rule

The redistribution base is always the minimum of the two treasuries involved. If Toronto ($1M treasury) plays Arizona ($50K treasury), the redistribution is calculated from Arizona's $50K, not Toronto's $1M. This prevents large-market teams from catastrophically draining small-market teams and keeps small markets viable as long-term investment targets.

### Series Elimination Bonus

When a team is eliminated from the playoffs (loses 4 games in a best-of-7 series), a one-time 2.0% transfer moves from the eliminated team's treasury to the team that knocked them out. 95% goes to the advancing team, 5% goes to the platform as a fee. This creates a culminating moment for each playoff series.

### Championship Pool

Throughout the season, 0.25% of each redistribution is allocated to a championship pool. At season end, the pool is distributed:

- 50% to the Stanley Cup champion's treasury
- 20% to the Stanley Cup runner-up's treasury
- 15% split between the two conference finals losers
- 15% retained by the platform

### Fee Split on Each Redistribution

Every redistribution deducts two fees before the net transfer:
- 0.25% to platform operations
- 0.25% to the seasonal championship pool

### Trading Lockout During Live Games

When a game begins (puck drop), the two cities involved are locked from any buy, sell, or swap activity. The lock is released when the game result is confirmed on-chain via the Chainlink oracle. This prevents front-running of obvious late-game outcomes (e.g., swapping into a team that is winning 5-0 in the third period to capture the redistribution). All other cities remain tradeable during the lockout.

### Redistribution Example (Regular Season)

Toronto ($100,000 treasury) beats Buffalo ($80,000 treasury) in regulation:

1. Smaller treasury: $80,000 (Buffalo)
2. Rate: 1.0% (regulation win)
3. Gross redistribution: $80,000 * 1.0% = $800
4. Platform fee: $800 * 0.25% = $2.00
5. Championship pool: $800 * 0.25% = $2.00
6. Net to Toronto: $800 - $2.00 - $2.00 = $796
7. Buffalo pays: $800
8. Buffalo consolation: $0 (regulation loss)
9. Toronto treasury after: $100,796
10. Buffalo treasury after: $79,200

### Redistribution Example (Regular Season OT Win)

Toronto ($100,000 treasury) beats Buffalo ($80,000 treasury) in overtime:

1. Smaller treasury: $80,000
2. Rate: 0.5% (OT win)
3. Gross redistribution: $400
4. Platform fee: $1.00
5. Championship pool: $1.00
6. Net after fees: $398
7. Loser consolation (30% of net): $119.40 returned to Buffalo
8. Net to Toronto: $398 - $119.40 = $278.60
9. Buffalo pays: $400 gross, gets back $119.40 consolation, net cost $280.60
10. Toronto treasury after: $100,278.60
11. Buffalo treasury after: $79,719.40

### Redistribution Example (Stanley Cup Final)

Toronto ($500,000 treasury) beats Edmonton ($450,000 treasury) in regulation in a Cup Final game:

1. Smaller treasury: $450,000 (Edmonton)
2. Rate: 5.0% (Cup Final)
3. Gross redistribution: $22,500
4. Platform fee: $56.25
5. Championship pool: $56.25
6. Net to Toronto: $22,387.50
7. Edmonton pays: $22,500
8. No consolation (playoff game)
9. Toronto treasury after: $522,387.50
10. Edmonton treasury after: $427,500

---

## 9. Fee Structure and Incentive Design

### Fee Schedule

| Action | Fee Rate | On $500 | Behavioral Intent |
|--------|---------|---------|-------------------|
| Buy (USDC/USDT/fiat to CITY token) | 1.5% | $7.50 | Low barrier to entry |
| Swap (CITY A to CITY B) | 2.0% | $10.00 | Enable portfolio management, cheaper than sell+rebuy |
| Sell (CITY token to USDC/USDT/fiat) | 3.5% | $17.50 | Discourage exits, fund platform and championship pool |
| Redistribution to platform | 0.25% | Varies | Sustainable operations |
| Redistribution to championship pool | 0.25% | Varies | Season-end rewards for top teams' holders |

### Cost Comparison for $500 Position Change

| Action | Total Cost | Rating |
|--------|-----------|--------|
| Hold (do nothing) | $0.00 | Best |
| Swap to another city | $10.00 | Moderate |
| Full exit to USDC/fiat | $17.50 | Expensive |
| Sell + rebuy another city | $25.00 | Most expensive |

### Design Rationale

The asymmetry between buy and sell fees is deliberate. It costs less to enter than to exit, which creates a behavioral gradient favoring engagement and retention over speculation and churn. The swap fee at 2.0% is positioned between buy and sell as a portfolio management tool. It is cheaper than the alternative (selling at 3.5% then rebuying at 1.5% = 5.0% combined), which means active traders are incentivized to use swaps rather than round-tripping through USDC.

---

## 10. Loyalty Multiplier System

### How It Works

When a city's treasury grows (from winning a game), the growth is distributed to all holders of that city's token, weighted by their loyalty multiplier. A Diamond holder (365+ days continuous holding, 2.0x multiplier) receives twice the share of growth compared to a Bronze holder (under 30 days, 1.0x multiplier).

This is not a bonus from nowhere. It is a reallocation of the same growth pool toward committed fans, at the expense of short-term traders. The total growth distributed remains the same; only the per-holder share changes based on loyalty weighting.

### Tier Structure

| Tier | Minimum Holding Duration | Multiplier | Perks Unlocked |
|------|-------------------------|------------|----------------|
| Bronze | 0 to 29 days | 1.00x | Base platform access |
| Silver | 30 to 89 days | 1.25x | Exclusive city chat rooms |
| Gold | 90 to 179 days | 1.50x | + Team merchandise discounts |
| Platinum | 180 to 364 days | 1.75x | + Streaming subscription access |
| Diamond | 365+ days | 2.00x | + Game ticket lottery eligibility |

### Partial Sell Behavior

Partial sells do not reset the loyalty multiplier on retained tokens. If a user holds 1,000 $TORONTO tokens and sells 200, the remaining 800 tokens retain their loyalty tier and holding duration. Only the 200 tokens that were sold reset when repurchased.

The smart contract tracks holding duration per token batch using FIFO (first-in, first-out) ordering. The oldest batches are sold first, meaning short-term traders who buy and quickly sell lose their newest tokens while their older batches (with higher multipliers) are preserved.

### Perks Partnership Model

The perks layer (game tickets, streaming subscriptions, team memorabilia) is a separate partnership module built on top of the loyalty data. The platform tracks holding duration and token quantity per user. At certain thresholds, users unlock perks tiers.

The league or individual teams can provide perks inventory (unsold tickets, merchandise, streaming codes) and the platform distributes them to qualifying holders. The league gets a new fan engagement channel with measurable ROI. The platform gets real-world utility that drives token demand beyond pure financial returns. The fan gets tangible value for their loyalty.

### Growth Distribution Mechanics

The loyalty-weighted growth distribution is calculated off-chain (via a Chainlink Functions computation or a backend service) and submitted on-chain as a Merkle root. Users claim their share by providing a Merkle proof. This avoids O(n) on-chain loops over all holders and keeps gas costs bounded regardless of holder count.

Effective weight formula per user:

effectiveWeight = sum(batchAmount * tierMultiplier) for all active token batches

User share of treasury growth:

userShare = treasuryGrowth * effectiveWeight / totalEffectiveWeight

---

## 11. City Swap Mechanics

### What a Swap Is

A city swap allows a user to move their position from one city to another in a single atomic transaction. Instead of selling City A tokens for USDC and then buying City B tokens with USDC (which would incur a 3.5% sell fee plus a 1.5% buy fee = 5.0% total), a swap executes both operations atomically at a 2.0% fee.

### How It Works Under the Hood

1. Burn the source city tokens (reducing that city's token supply on its bonding curve)
2. Calculate the USDC value of the burned tokens (via the bonding curve integral)
3. Deduct the 2.0% swap fee
4. Move the net USDC from Source City SAFE to Destination City SAFE via TreasuryManager
5. Calculate how many destination city tokens the net USDC buys (via the destination bonding curve)
6. Mint destination city tokens to the user
7. Update LoyaltyTracker: reset holding duration for the new city, preserve duration on any retained source city tokens

### Slippage

Each side of the swap has independent slippage determined by the bonding curve shape and the size of the order relative to the city's total supply. For large swaps on small-market cities with thin supply, slippage could be meaningful. This is desirable because it naturally prevents large capital from easily manipulating small-market treasuries.

The swap interface should show estimated slippage before confirmation, similar to Uniswap's price impact indicator.

### Lockout Rules

Swaps involving a city that is currently in a live game are blocked. Both the source and destination cities must be unlocked for a swap to execute.

### Portfolio Trader Use Case

A user holding 10 cities can use swaps to rebalance their portfolio based on the NHL schedule, injury reports, hot streaks, cold streaks, trade deadline activity, and playoff positioning. This creates a "Daily Danny" user persona who treats the 32 city tokens as a portfolio and generates significant daily trading volume, which produces swap fee revenue for the platform and liquidity for other users.

---

## 12. Season Lifecycle

### Pre-Season (July through September)

Token sales are open for all 32 cities. The market establishes an initial price hierarchy based on fan demand. Draft lottery results (announced in May) and free agency moves drive early trading and price discovery. Teams that made blockbuster offseason acquisitions see demand spikes. Teams entering a rebuild period may see their token prices dip, creating long-term buying opportunities.

### Regular Season (October through April)

Approximately 1,312 games drive daily redistribution events. Winning teams' treasuries grow. Losing teams' treasuries shrink. City swaps allow portfolio rebalancing based on team performance, injuries, and schedule analysis. Loyalty multipliers begin accruing from the moment of purchase.

Key mid-season events that affect the platform:
- All-Star break: brief trading lull
- Trade deadline (March): significant swap activity as fans reassess team compositions following player trades
- Playoff race intensification (March-April): teams fighting for wild card spots generate heightened trading interest

### Playoffs (April through June)

16 qualifying teams enter escalating redistribution. Non-playoff teams continue trading at reduced activity but remain fully functional. Each playoff round increases the redistribution rate (2% through 5%). Series elimination events trigger one-time treasury bonuses to the advancing team. Trading volume typically peaks during the playoffs as fans buy into contending teams.

### Championship (June)

The Stanley Cup champion's treasury receives 50% of the championship pool. Smaller allocations go to the runner-up and conference finalists. Season awards and final rankings are published. The platform celebrates the champion with featured placement and special commemorative features for Diamond-tier holders.

### Off-Season (June through September)

Trading continues. Draft lottery results create demand spikes. Free agency signing period (July 1 onwards) drives swap activity as star players change teams. Treasuries persist. Loyalty multipliers continue accruing. The cycle is continuous, not seasonal. A fan who held $TORONTO through the entire off-season enters the next regular season with a higher loyalty tier and a compounding multiplier advantage.

---

## 13. Market Size Weighting and Natural Price Discovery

A critical question was whether larger-market cities should start with higher token prices or different curve parameters. The answer is no. All 32 cities start on the same bonding curve. The market handles differentiation naturally.

Toronto has roughly 2.5x the fan interest of Arizona. More people will buy $TORONTO tokens, pushing its price further along the bonding curve. At 10,000 users with $150 average investment, the simulation shows Toronto's pre-season treasury at approximately $84,000 while Arizona's sits at approximately $27,000. This 3:1 ratio emerged purely from market demand with no artificial intervention.

A small-market team with surprising on-ice success (like Winnipeg on a hot streak) will see its treasury grow through redistribution wins, making the token more attractive, drawing new buyers, and pushing the curve up. The system is self-correcting: good performance attracts capital, and capital follows performance.

The bonding curve also naturally handles the "rebuild" investment thesis. A team that misses the playoffs has a smaller treasury (from redistribution losses over the season). That means their token price is lower on the bonding curve. A fan who believes in the team's rebuild can buy in at a discount, hold through the off-season and into next season, and benefit if the team improves. This is the long-term investment opportunity that makes the continuous model compelling.

---

## 14. User Personas and Engagement Loops

### Fanatic Fiona (Primary persona)

Late 20s, sports enthusiast and blogger. She picks her city (probably the team she already supports) and holds through thick and thin. She opens the app on game nights to watch the redistribution in real time. She is motivated by city pride, community belonging, and the thrill of seeing her treasury grow when her team wins. She targets Diamond loyalty tier for the game ticket lottery. She rarely swaps and almost never sells. She is the TVL backbone of the platform.

Daily engagement loop: Check portfolio value, see tonight's game matchup, watch the game, check post-game redistribution, share results with friends in the city chat.

### Portfolio Pete (Secondary persona)

Mid-30s, financially literate, possibly crypto-native. He holds 8 to 12 cities and actively rebalances based on the schedule. He checks line combinations, injury reports, and goaltender matchups to predict which cities will win on a given night. He uses city swaps 4 to 8 times per month. He is motivated by financial returns and the intellectual challenge of predicting team performance. He generates the swap volume that produces fee revenue.

Daily engagement loop: Review tonight's schedule across all 32 cities, identify favorable matchups, execute pre-game swaps, track results, rebalance the next morning.

### Investor Ian (Tertiary persona)

Early 40s, financial analyst. He treats Puck.City as a novel alternative asset class. He looks at macro-level metrics: total TVL growth, platform revenue trajectory, and which cities are undervalued relative to their playoff odds. He buys in bulk during the off-season when prices are lowest and holds through the regular season, harvesting redistribution gains. He is motivated by ROI and portfolio diversification.

Engagement loop: Quarterly portfolio review, off-season accumulation, mid-season assessment, playoff positioning.

### Casual Chris (Growth target)

Early 20s, casual hockey fan, not crypto-native. He downloaded the app because a friend shared a link during the playoffs. He bought $50 of his home city's token with a credit card. He does not know what a bonding curve is and does not care. He checks the app when his team plays and feels a small thrill when his balance goes up after a win. He is the mainstream adoption target and the reason account abstraction and fiat onramp are critical features.

Engagement loop: Notifications on game nights for cities he holds, post-game summary showing treasury change, occasional social sharing.

---

## 15. Product Architecture

### Two-Track Structure

The platform consists of two distinct interfaces:

**Marketing site (puck.city):** A single landing page whose sole job is to convert visitors into users. It contains a hero section with the value proposition, a live 32-city price ticker, a 3-step "how it works" section, social proof (user count, TVL, live treasury movement), and a single call-to-action button. No blog, no FAQ pages, no team bios. Those belong either in the product (post-signup) or in a help center.

**Product dApp (app.puck.city):** The main product with 5 primary screens accessed via a bottom tab bar on mobile and a side nav on desktop.

### Navigation Pattern

Bottom tab bar on mobile: 5 icons (Dashboard, Explore, Profile, Swap, Feed). Side navigation on desktop. No hamburger menus, no nested dropdowns, no "How It Works" page inside the product. Contextual help is available via a help icon that opens a support panel, not a separate page.

---

## 16. Screen-by-Screen Product Specification

### Screen 1: Dashboard (Daily Home Screen)

This is the screen a fan sees when they open the app. It answers "how am I doing" in under 3 seconds.

**Top row (3 metric cards):**
- Portfolio value: total value of all held city tokens in USDC, with 24-hour absolute and percentage change
- Loyalty status: current tier name, multiplier value, progress bar to next tier, days remaining
- Tonight's games: list of cities the user holds that have a game tonight, with opponent and game time

**Middle section:**
- Holdings breakdown: sortable list of each city position showing city name, token quantity, current value, cost basis, unrealized P&L (absolute and percentage), and loyalty tier per city
- Each row is tappable and leads to the city profile (Screen 3)

**Bottom section:**
- Recent activity feed: chronological list of the most recent events affecting the user's portfolio, including redistribution events ("Toronto +$342 from OT win vs. Montreal"), price changes, loyalty tier upgrades, and the user's own transactions

### Screen 2: City Explorer (Discovery and Browse)

The 32 cities displayed as a sortable, filterable grid. Each city card shows: city name, team abbreviation, token price (with 24h change arrow), treasury balance, win-loss-OTL record, and a sparkline chart of the last 7 days of price movement.

**Sort options:** Price (high to low), 24h change (biggest movers), treasury size, win percentage, alphabetical

**Smart filters:**
- Hot streaks: teams winning 5+ of their last 7 games
- Playoff contenders: teams currently in a playoff position or within 5 points of a wild card spot
- Rebuild bargains: teams in the bottom 10 of the standings with the lowest token prices (buy-low opportunities)
- Division view: filter by Atlantic, Metropolitan, Central, Pacific

Each city card is tappable and leads to the city profile (Screen 3).

### Screen 3: City Profile (Deep Dive and Trade)

The primary screen for viewing a single city's details and executing buy/sell transactions.

**Top section:**
- City header: team name, abbreviation, logo placeholder, current record, standings position
- Price chart: interactive chart showing token price history with timeframe selector (24h, 7d, 30d, Season, All-time). The chart also shows a bonding curve visualization indicating the current position on the curve.
- Key metrics row: treasury balance, circulating supply, number of holders, 24h volume

**Trade panel (right side on desktop, bottom sheet on mobile):**
- Toggle: Buy / Sell
- Amount input: USDC amount (for buy) or token amount (for sell)
- Calculated output: token quantity (for buy) or USDC received (for sell)
- Fee display: explicit fee amount and percentage
- Slippage estimate: percentage slippage for this order size
- Confirm button

**Below the fold:**
- Upcoming schedule: next 5 games with opponent, date, and time
- Redistribution history: chronological log of all redistribution events for this city, showing date, opponent, result type, amount won or lost
- Holder community: lightweight chat or social feed for holders of this city. Only users holding this city's token can post. This creates exclusive, self-selecting communities.

### Screen 4: Swap Terminal

Designed for the portfolio trader who wants to move positions between cities quickly.

**Layout (single row on desktop, stacked on mobile):**
- From selector: dropdown to choose source city, showing current balance
- Amount input: number of source tokens to swap
- Arrow indicator: directional arrow between source and destination
- To selector: dropdown to choose destination city
- Output display: estimated destination tokens to receive
- Slippage display: estimated slippage on both sides
- Fee display: 2.0% swap fee amount
- Confirm swap button

**Below the swap panel:**
- Suggested swaps: algorithm-generated suggestions based on tonight's schedule ("Edmonton plays Columbus tonight. Your $CBJ position could be swapped to $EDM before puck drop.")
- Recent swaps: the user's last 10 swap transactions

### Screen 5: League Feed

The social and spectating layer that keeps users in the app during games.

**Live scores ticker (top):**
- Horizontal scrolling bar showing all games in progress with live scores, period indicator, and time remaining. Games involving cities the user holds are highlighted.

**Redistribution feed (main content area):**
- Real-time feed of treasury movements as games end. Each entry shows: city names, result ("Edmonton 4, Columbus 2 (REG)"), redistribution amount ("$EDM +$1,204 | $CBJ -$1,200"), and the rate applied.
- Filterable to show only the user's held cities or all 32 cities.

**City chat rooms (tab or panel):**
- Tabs for each city the user holds. Each tab opens a live chat room for holders of that city. Only holders can post. Messages during live games create a "second screen" experience similar to watching the game with friends.

---

## 17. Smart Contract Architecture

### System Overview

Six modular contracts deployed on Base L2, chosen for low gas costs, native USDC integration, and Coinbase ecosystem alignment. Each contract has a single responsibility and communicates with others through well-defined interfaces.

| Contract | Responsibility | Upgradeable | External Dependencies |
|----------|---------------|-------------|----------------------|
| BondingCurveFactory.sol | Token minting, burning, pricing, swaps | Yes (UUPS) | USDC (ERC-20) |
| RedistributionEngine.sol | Post-game treasury transfers | Yes (UUPS) | Chainlink, SAFE SDK |
| LoyaltyTracker.sol | Holding duration, multiplier calculation | Yes (UUPS) | None |
| OracleConsumer.sol | NHL data ingestion and publication | Yes (UUPS) | Chainlink Functions |
| TreasuryManager.sol | SAFE wallet interface layer | Yes (UUPS) | SAFE Transaction Service |
| EntryPoint (ERC-4337) | Gasless transactions for fiat users | No (canonical) | ERC-4337 Bundler |

### Contract Interaction Flow

User actions (buy, sell, swap) enter through BondingCurveFactory, which mints or burns CITY tokens and routes USDC to/from TreasuryManager. Game results flow from OracleConsumer to RedistributionEngine, which instructs TreasuryManager to execute SAFE-to-SAFE transfers. LoyaltyTracker is consulted during treasury growth distribution to weight allocations by holding duration.

### Access Control

| Role | Holders | Permissions |
|------|---------|-------------|
| DEFAULT_ADMIN_ROLE | 3-of-5 multisig | Grant/revoke roles, upgrade contracts, emergency pause |
| ORACLE_ROLE | OracleConsumer contract | Submit game results, lock/unlock trading |
| REDISTRIBUTION_ROLE | RedistributionEngine contract | Execute treasury-to-treasury transfers |
| BONDING_CURVE_ROLE | BondingCurveFactory contract | Deposit to/withdraw from city treasuries |
| PAUSER_ROLE | 3-of-5 multisig + automated monitor | Pause all trading in emergency |
| FEE_MANAGER_ROLE | 3-of-5 multisig | Adjust fee rates (with 48-hour timelock) |

### Timelock on Parameter Changes

All fee rate changes and curve parameter adjustments are subject to a 48-hour timelock. When a parameter change is proposed, it enters a pending state visible to all users. After 48 hours, any admin can execute it. This gives the community time to react and, if necessary, exit positions before the change takes effect.

### CITY Token Contracts

Each of the 32 CITY tokens is a minimal ERC-20 contract deployed as a clone (minimal proxy). The factory is the only address that can mint or burn tokens. The tokens are transferable between wallets, enabling secondary market activity if desired, but the primary trading mechanism is through the bonding curve (buy from curve, sell to curve).

### Gas Estimates on Base L2

| Operation | Estimated Gas | Estimated Cost | Frequency |
|-----------|-------------|----------------|-----------|
| Token purchase (buyToken) | ~150,000 | ~$0.003 | Per user transaction |
| Token sale (sellToken) | ~180,000 | ~$0.004 | Per user transaction |
| City swap (swapCity) | ~250,000 | ~$0.005 | Per user transaction |
| Game result processing | ~300,000 | ~$0.006 | ~1,312/season |
| Treasury redistribution | ~200,000 | ~$0.004 | ~1,312/season |
| Loyalty Merkle root update | ~100,000 | ~$0.002 | Daily |
| Trading lock/unlock | ~50,000 | ~$0.001 | ~2,624/season |

Total estimated on-chain cost for one full season of operations (10,000 users, 50,000 user transactions, 1,312 games): approximately $350 to $500.

---

## 18. Oracle and Data Infrastructure

### Chainlink Functions Integration

The platform uses Chainlink Functions to fetch NHL game data and publish it on-chain. Two primary jobs run:

**Game Result Fetcher:** Triggered after each game ends. Queries the NHL API (api-web.nhle.com) for the final score, determines how the game was decided (regulation, OT, or SO for regular season; regulation or OT for playoffs), maps NHL team triCodes to Puck.City city indices (0-31), and returns a packed uint256 containing all result data. The OracleConsumer contract decodes this data and dispatches it to the RedistributionEngine.

**Puck Drop Detector:** Triggered at the start of each game window via Chainlink Automation (time-based upkeep). Queries the NHL score API for the given date, identifies games in LIVE or PRE state, and returns city pairs for the contract to lock.

### NHL API Endpoints Used

- Game scores: `https://api-web.nhle.com/v1/score/{YYYY-MM-DD}`
- Game boxscore: `https://api-web.nhle.com/v1/gamecenter/{gameId}/boxscore`
- Standings: `https://api-web.nhle.com/v1/standings/{date}`
- Playoff bracket: `https://api-web.nhle.com/v1/playoff-bracket/{season}`

The NHL API is public and does not require authentication for basic score data.

### Fallback and Dispute Resolution

If the Chainlink Functions request fails or returns unexpected data, the contract enters a 24-hour dispute window. During this window, a multisig admin (3-of-5) can manually submit the game result with supporting evidence. If no result is submitted within 24 hours, the game is marked as void and no redistribution occurs.

---

## 19. Account Abstraction and Fiat Onramp

### User Flow for Credit Card Users

1. User signs up with email. A smart contract wallet (ERC-4337) is created and associated with their account.
2. User enters credit card details. Payment processor (Stripe or MoonPay) charges the card and deposits USDC into the user's smart wallet on Base.
3. User selects a city and amount. The platform constructs a UserOperation that calls BondingCurveFactory.buyToken() from the smart wallet.
4. A Bundler submits the UserOperation to the EntryPoint contract. The Paymaster covers the gas fee (subsidized by the platform from buy fee revenue).
5. Tokens appear in the user's portfolio. The user can hold, sell, or swap without ever interacting with blockchain infrastructure.

### Gas Sponsorship Economics

On Base L2, the average transaction cost is $0.001 to $0.01. The platform's 1.5% buy fee on a $100 purchase generates $1.50 in revenue. Even sponsoring 100 gas-subsidized transactions per user per month costs less than $1.00 on Base. The unit economics of gas sponsorship are strongly positive at any realistic user count.

---

## 20. Subgraph and Data Indexing

A subgraph (deployed on The Graph Network) indexes all on-chain events for the dApp frontend. Key entities indexed:

- **City:** treasury balance, token supply, spot price, buy/sell volume, holder count, season record, playoff status
- **User:** positions, portfolio value, transaction history, loyalty tier per city
- **TokenPurchase / TokenSale / CitySwap:** complete transaction records with prices, fees, and timestamps
- **Redistribution:** every game-day transfer with game ID, cities involved, result type, amounts
- **SeriesElimination / ChampionshipDistribution:** playoff milestone events
- **TradingLock:** active lockouts during live games
- **CityHourlySnapshot / CityDailySnapshot:** time-series data for charting price, treasury, and volume over time
- **ProtocolMetrics:** global singleton tracking total TVL, total revenue, total users, total games processed

---

## 21. Financial Projections

### Revenue Model

Platform revenue comes from three streams:
1. Transaction fees on buy/sell/swap operations
2. Redistribution fees (0.25% platform + 0.25% championship pool per game)
3. Championship pool platform share (15% at season end)

### Scenario Analysis

| Metric | 5K Users | 10K Users | 25K Users | 50K Users | 100K Users |
|--------|---------|----------|----------|----------|-----------|
| Average investment | $100 | $150 | $200 | $250 | $200 |
| Initial capital | $500K | $1.5M | $5.0M | $12.5M | $20.0M |
| Platform TVL | $493K | $1.48M | $4.93M | $12.3M | $19.7M |
| Estimated season volume | $800K | $2.4M | $8.0M | $20.0M | $32.0M |
| Total revenue | $24.5K | $73.5K | $245K | $613K | $980K |
| Infrastructure cost | $60.9K | $60.9K | $86.9K | $137K | $237K |
| Net profit / (loss) | ($36.4K) | $12.6K | $158K | $476K | $743K |
| Profit margin | -148.6% | 17.1% | 64.5% | 77.7% | 75.8% |
| Revenue per user | $4.90 | $7.35 | $9.80 | $12.25 | $9.80 |
| Breakeven users | 12,428 | 8,285 | 8,866 | 11,173 | 24,168 |

### Pre-Season Market Cap Distribution (10K Users, $150 avg)

| City | Treasury | Token Supply | Token Price |
|------|---------|-------------|-------------|
| Toronto | $84,140 | 17,616 | $11.79 |
| NY Rangers | $74,043 | 16,727 | $10.92 |
| Montreal | $67,312 | 16,092 | $10.31 |
| Chicago | $63,946 | 15,761 | $9.99 |
| Boston | $60,581 | 15,419 | $9.67 |
| ... | ... | ... | ... |
| Columbus | $30,290 | 11,623 | $6.37 |
| Anaheim | $30,290 | 11,623 | $6.37 |
| Arizona/Utah | $26,925 | 11,075 | $5.93 |

---

## 22. Sustainability Analysis

### Infrastructure Costs

| Component | Annual Cost | Notes |
|-----------|-----------|-------|
| Chainlink oracle calls | ~$656 | ~1,312 games * 2 calls * $0.25 |
| SAFE transaction execution | ~$262 | ~1,312 games * 2 txns * $0.10 |
| Backend hosting | $36,000 | $3,000/month for API, database, and frontend hosting |
| Customer support | $24,000 minimum | $2/user/year at scale, $24K floor |
| Chainlink subscription (LINK) | ~$2,000 | Annual subscription to Chainlink Functions DON |
| Subgraph hosting | ~$1,200 | The Graph Network indexing fees |
| Total fixed | ~$64,000 | Before scaling-dependent costs |

### Breakeven Analysis

The platform breaks even at approximately 8,000 to 10,000 active users with average investments of $100 to $150. Below this threshold, fixed hosting and support costs exceed fee revenue. Above this threshold, margins improve rapidly because the largest cost components (oracle calls, SAFE transactions, gas) are per-game rather than per-user, and the game count is fixed at approximately 1,312 regular season games plus playoffs.

### Revenue Sensitivity

Revenue is most sensitive to three variables:
1. Active user count (linear relationship with buy/sell/swap volume)
2. Average investment size (affects TVL, which affects redistribution base, which affects redistribution fees)
3. Transaction frequency (how often users buy, sell, or swap per month)

The model assumes 2% of users transact on any given game day. If this increases to 5% (through better engagement features or playoff excitement), revenue approximately doubles.

---

## 23. Risk Matrix

| Risk | Severity | Probability | Mitigation |
|------|----------|------------|------------|
| Smart contract exploit | Critical | Low | Multiple audit firms, bug bounty on Immunefi, UUPS proxy for emergency patching, SAFE AllowlistGuard restricts fund destinations |
| Oracle manipulation (false game results) | High | Low | Chainlink decentralized oracle network, 24-hour dispute window, admin override capability, multiple data source verification |
| Regulatory classification as gambling | High | Medium | No direct game-outcome wagering, DAO governance focus, community treasury model, UK jurisdiction with FCA engagement, legal opinions on token characterization |
| Low user adoption (under 8K users) | Medium | Medium | Credit card onramp reduces friction, perks program creates non-financial value, league partnership provides distribution channel, viral city-based social features |
| Large-market dominance killing small-market viability | Medium | Low | Smaller-treasury rule caps redistribution, bonding curve slippage limits whale manipulation, loyalty multiplier rewards commitment over capital |
| Season-end mass redemption (bank run) | Medium | Low | 3.5% sell fee creates friction, continuous model incentivizes holding through off-season, championship bonus distributed to holders not sellers, next season starts immediately |
| Oracle downtime during critical game | Low | Medium | Fallback to admin manual submission within 24-hour window, game marked as void if no result after 24 hours, queued redistribution on recovery |
| Base L2 outage or sequencer failure | Low | Low | Transactions queue and execute when L2 resumes, no fund loss risk (SAFE wallets are on L1 ultimately), migration path to Arbitrum or Optimism if needed |
| NHL API changes or deprecation | Low | Medium | Multiple secondary sources (ESPN API, sportsdata.io), adapter pattern in Chainlink Functions allows source swapping without contract changes |
| Competitor launches similar product | Medium | Medium | First-mover advantage, league partnership pipeline, community lock-in through loyalty multiplier (fans lose their tier if they switch platforms) |

---

## 24. League Partnership Strategy

### The Pitch

Puck.City is not asking the NHL for permission. It is building a product that the NHL will want to adopt because it creates value the league cannot create on its own: a real-time, liquid, on-chain market for fan sentiment across all 32 cities, with transparent data about which fanbases are most engaged, how fan capital flows in response to trades and performance, and what the financial value of "being a fan" actually is.

### What the League Gets

**Fan analytics:** Real-time data on which cities are attracting capital, which fanbases are most active, and how fan sentiment shifts around trades, injuries, draft picks, and playoff races. This is a new category of fan analytics that does not exist today.

**Engagement metrics:** Daily active user counts, transaction volumes, and holding durations that demonstrate genuine fan commitment beyond ticket sales and merchandise purchases.

**Revenue share:** The platform generates fee revenue that can be shared with the league as a licensing or partnership arrangement.

**Perks distribution channel:** The platform's loyalty tier system is a ready-made infrastructure for distributing unsold tickets, streaming subscriptions, and merchandise to the most engaged fans, turning dead inventory into engagement incentives.

### Integration Path

Phase 1: Build and launch independently. Prove the model works with 10,000+ users. Establish transparent on-chain treasury data.

Phase 2: Approach the NHL with data. Show the engagement metrics, the treasury flows, and the fan sentiment analytics. Propose a pilot partnership with 2 to 4 teams.

Phase 3: League-wide partnership. The NHL could become a co-signer on the SAFE multisig (adding a league key to the 3-of-5 threshold), provide official data feeds (replacing or supplementing the public API), and integrate Puck.City into NHL.com and the NHL app.

Phase 4: Multi-league expansion. The Fan.City parent model extends to NFL, NBA, MLB, and MLS using the same infrastructure with league-specific adaptations.

---

## 25. Deployment Roadmap

### Phase 1: Foundation (Months 1-2)

- Finalize bonding curve parameters through simulation and sensitivity analysis
- Complete BondingCurveFactory.sol and full test suite (Foundry)
- Complete RedistributionEngine.sol with corrected NHL rules
- Complete LoyaltyTracker.sol with batch-based FIFO logic
- Deploy to Base Sepolia testnet
- Internal testing with simulated game data

### Phase 2: Infrastructure (Months 2-3)

- Complete TreasuryManager.sol with SAFE integration
- Complete OracleConsumer.sol with Chainlink Functions
- Set up Chainlink Automation jobs for game monitoring
- Deploy subgraph for data indexing
- Configure ERC-4337 EntryPoint and Paymaster
- Integration testing with live NHL API data (historical games)

### Phase 3: Audit and Security (Months 3-4)

- Phase 1 audit: BondingCurveFactory and pricing math (Trail of Bits or OpenZeppelin)
- Phase 2 audit: Full system including integrations (two independent firms)
- Bug bounty program launch on Immunefi
- Remediation of any findings
- Formal verification of critical math functions

### Phase 4: Frontend and UX (Months 3-5, parallel with audit)

- Build marketing landing page
- Build dApp with 5 primary screens
- Integrate account abstraction (Web3Auth or Privy)
- Integrate fiat onramp (Stripe or MoonPay)
- User testing with 50 to 100 beta testers
- Iterate based on feedback

### Phase 5: Testnet Launch (Month 5)

- Public testnet with simulated game data
- Onboard 500 to 1,000 testnet users
- Run a simulated 2-week "season" with accelerated games
- Stress test redistribution, swaps, and loyalty calculations
- Collect and address user feedback

### Phase 6: Mainnet Launch (Month 6)

- Deploy to Base mainnet
- Seed initial liquidity for early adoption incentives
- Launch with credit card onramp active
- Target: 1,000 users in first month, 5,000 by end of first NHL season
- Begin collecting league partnership materials (engagement data, treasury analytics)

### Phase 7: Growth and Partnership (Months 7-12)

- Iterate on product based on live user data
- Expand perks partnerships with individual NHL teams
- Build league partnership pitch deck with real platform data
- Explore multi-league expansion feasibility
- Target: 10,000 active users by end of first full season

---

## 26. Open Questions and Next Steps

### Open Questions Requiring Resolution

1. **Exact bonding curve coefficient tuning:** The current coefficient (0.000005) produces reasonable prices at the simulated user counts, but should be validated through additional sensitivity analysis at higher user counts to ensure prices do not become prohibitively expensive for mainstream fans.

2. **Loyalty multiplier distribution frequency:** The current design calculates loyalty-weighted growth distribution via Merkle proofs. Should this happen after every game (most precise but highest oracle cost), daily (practical balance), or weekly (cheapest but least engaging)?

3. **Off-season redistribution:** Should there be any treasury movement during the off-season, or should treasuries be completely static between the Stanley Cup and the start of the next regular season? The current model has no off-season redistribution, but draft lottery results and free agency trades could trigger small "event-based" redistributions.

4. **Token transferability:** Should CITY tokens be freely transferable between wallets (enabling peer-to-peer trading outside the bonding curve) or restricted to buy/sell only through the curve? Free transferability enables secondary markets but could fragment liquidity. Restricted transferability keeps all trading on-curve but limits user flexibility.

5. **Maximum position size:** Should there be a cap on how many tokens of a single city one wallet can hold? A cap prevents whale dominance but limits large fans and institutional interest. No cap allows organic market dynamics but risks concentration.

6. **Regulatory jurisdiction:** The V5 whitepaper suggested the UK. V6 should conduct a formal legal analysis across multiple jurisdictions (UK, UAE/ADGM, Wyoming, Ontario) to determine the optimal domicile for Fan City Limited's operations.

7. **NHL trademark considerations:** The platform references NHL team names, city associations, and game data. A formal analysis of trademark fair use, data licensing requirements, and league approval paths is needed before mainnet launch.

### Immediate Next Steps

1. Complete BondingCurveFactory.sol implementation and Foundry test suite
2. Complete LoyaltyTracker.sol with batch-based FIFO logic
3. Complete TreasuryManager.sol with SAFE integration
4. Complete OracleConsumer.sol with Chainlink Functions
5. Run full game-by-game simulation using historical NHL season data
6. Engage legal counsel for regulatory jurisdiction analysis
7. Begin audit firm selection process

---

*This document is confidential and proprietary to Fan City Limited. All concepts, designs, specifications, and strategies described herein are the intellectual property of Zeshan Ahmad and Fan City Limited.*
