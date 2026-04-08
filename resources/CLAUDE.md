# CLAUDE.md -- Puck.City V6

## Project Identity

Puck.City is a city-based NHL fan engagement platform built by Fan City Limited. Users buy tokens representing the fanbases of all 32 NHL cities using USDC, USDT, or credit card. Each city has its own independent polynomial bonding curve and SAFE-managed USDC treasury on Base L2. Chainlink oracles deliver real NHL game results on-chain, triggering treasury-to-treasury redistribution that rewards winning teams' holders.

**Founder:** Zeshan Ahmad
**Entity:** Fan City Limited
**Parent concept:** Fan.City (multi-sport expansion model)
**Target chain:** Base L2 (Ethereum L2 by Coinbase)
**Settlement currency:** USDC (native on Base)
**Current version:** V6.0 (April 2026)
**Status:** Pre-development planning, smart contract architecture specified, core math library and redistribution engine written

---

## Critical Domain Knowledge

### NHL Rules That Affect Tokenomics

These rules are non-negotiable. Getting them wrong will destroy credibility with hockey fans.

**Regular season overtime:** Tied after 60 min regulation -> 5 min 3-on-3 OT -> shootout if still tied. Winner always gets 2 standings points. Loser gets 1 point if game went to OT or SO ("loser point"), 0 points for regulation loss. Regular season games distribute either 2 points (regulation win) or 3 points (OT/SO).

**Playoff overtime:** Tied after regulation -> continuous 20-minute 5-on-5 overtime periods until someone scores. First goal wins. NO shootouts in playoffs. NO loser points. NO time limit on OT. Games can go to 2OT, 3OT, 4OT, etc. Whether the game ended in regulation or in quadruple overtime does NOT affect redistribution. A playoff win is a playoff win, period.

**Playoff structure:** Best-of-7 series. Team that wins 4 games advances. 4 rounds: R1 (8 series), R2 (4 series), Conference Finals (2 series), Stanley Cup Final (1 series). 16 teams qualify based on regular season.

**Draft lottery:** 16 non-playoff teams participate. Results announced mid-May. Creates natural demand spikes for winning team's token.

**Trade deadline:** Early March. Last day to trade players for current season. Drives significant swap activity on the platform.

**Arizona/Utah:** The Arizona Coyotes relocated to Utah (Utah Hockey Club) starting 2024-25. NHL API uses triCode "UTA". City index 1 in our mapping.

**Shift to 84 Games Season in 2026-2027** In 2026-2027 the schedule shifts from 82 games to 84 games for each of the 32 teams, the season will commence in late September 2026. Disregard any reference to an 82 game season and revert to the fact that we are building this for an 84 game season

### What Puck.City Is NOT

- NOT a betting platform. No wagering on specific game outcomes. No odds, no spreads, no house.
- NOT a governance token project. There is no PUCK token. Users buy CITY tokens directly with stablecoins or fiat.
- NOT seasonal. Treasuries persist across seasons. The model is continuous year-round.

---

## Architecture Overview

### Smart Contracts (6 modules, all on Base L2)

| Contract | File | Status | Responsibility |
|----------|------|--------|----------------|
| BondingCurveFactory.sol | src/BondingCurveFactory.sol | NOT YET WRITTEN | Token minting, burning, pricing, swaps, trading locks |
| RedistributionEngine.sol | src/RedistributionEngine.sol | WRITTEN | Post-game treasury transfers, regular season + playoff logic |
| LoyaltyTracker.sol | src/LoyaltyTracker.sol | NOT YET WRITTEN | Batch-based FIFO holding duration, multiplier calculation |
| OracleConsumer.sol | src/OracleConsumer.sol | NOT YET WRITTEN | Chainlink Functions wrapper, dispute window |
| TreasuryManager.sol | src/TreasuryManager.sol | NOT YET WRITTEN | SAFE wallet interface layer for 33 SAFEs |
| EntryPoint (ERC-4337) | canonical | N/A | Gasless transactions for credit card users |

### Libraries

| Library | File | Status |
|---------|------|--------|
| BondingCurveMath.sol | src/libraries/BondingCurveMath.sol | WRITTEN | 

### Interfaces

| File | Status |
|------|--------|
| src/interfaces/IPuckCity.sol | WRITTEN (all 5 contract interfaces) |

### Chainlink Functions Jobs

| Job | File | Status |
|-----|------|--------|
| Game result fetcher | chainlink-functions/fetchGameResult.js | WRITTEN |
| Puck drop detector | chainlink-functions/detectPuckDrop.js | WRITTEN |

### Subgraph

| File | Status |
|------|--------|
| subgraph/schema.graphql | WRITTEN |

### Supporting Documents

| Document | Location | Description |
|----------|----------|-------------|
| Master Planning Document | PuckCity_V6_Master_Planning_Document.md | 9,300-word comprehensive planning doc, 26 sections |
| Tokenomics Model (PDF) | PuckCity_Tokenomics_V6.pdf | Formal tokenomics with math, projections, risk analysis |
| Smart Contract Spec (DOCX) | PuckCity_SmartContract_Architecture_V6.docx | 11-section contract architecture specification |
| Tokenomics Simulation (Python) | puckcity_tokenomics.py | Full season simulation engine with bonding curves |
| Product Architecture (SVG) | puckcity_product_architecture.svg | Visual diagram of marketing site + dApp screens |

---

## Core Tokenomics Parameters

### Bonding Curve

```
P(s) = 0.10 + 0.000005 * s^1.5
```

- Base price: $0.10 USDC (floor)
- Coefficient: 0.000005 (steepness)
- Exponent: 1.5 (subquadratic)
- Implementation: s^1.5 = s * sqrt(s), integral uses (2/5) * s^2 * sqrt(s)
- All math uses 18-decimal WAD fixed-point arithmetic
- Binary search (64 iterations) for tokens-for-exact-USDC inverse calculation

### Fee Schedule

| Action | Rate | Basis Points |
|--------|------|-------------|
| Buy (USDC/fiat to CITY) | 1.5% | 150 BPS |
| Sell (CITY to USDC/fiat) | 3.5% | 350 BPS |
| Swap (CITY to CITY) | 2.0% | 200 BPS |
| Redistribution to platform | 0.25% | 25 BPS |
| Redistribution to championship pool | 0.25% | 25 BPS |

### Redistribution Rates

| Context | Rate | Loser Consolation |
|---------|------|--------------------|
| Regular season regulation win | 1.0% of smaller treasury | None |
| Regular season OT/SO win | 0.5% of smaller treasury | 30% of net returned to loser |
| Playoff Round 1 | 2.0% of smaller treasury | None (no loser points in playoffs) |
| Playoff Round 2 | 3.0% | None |
| Conference Finals | 4.0% | None |
| Stanley Cup Final | 5.0% | None |
| Series elimination bonus | 2.0% of eliminated team's treasury (one-time) | N/A |

### Loyalty Tiers

| Tier | Days | Multiplier |
|------|------|------------|
| Bronze | 0-29 | 1.00x |
| Silver | 30-89 | 1.25x |
| Gold | 90-179 | 1.50x |
| Platinum | 180-364 | 1.75x |
| Diamond | 365+ | 2.00x |

Partial sells use FIFO. Retained tokens keep their loyalty tier. Only sold tokens reset.

### Championship Pool Distribution

| Recipient | Share |
|-----------|-------|
| Stanley Cup champion | 50% |
| Runner-up | 20% |
| Conference finals losers (split) | 15% |
| Platform | 15% |

---

## City Index Mapping (0-31)

```
0:ANA  1:UTA  2:BOS  3:BUF  4:CGY  5:CAR  6:CHI  7:COL
8:CBJ  9:DAL  10:DET 11:EDM 12:FLA 13:LAK 14:MIN 15:MTL
16:NSH 17:NJD 18:NYI 19:NYR 20:OTT 21:PHI 22:PIT 23:SJS
24:SEA 25:STL 26:TBL 27:TOR 28:VAN 29:VGK 30:WSH 31:WPG
```

32 cities = 32 SAFE wallets + 1 platform SAFE = 33 total SAFEs.

---

## Relative Market Strength (for simulation)

These weights drive simulated pre-season buying distribution. They are NOT encoded in the smart contracts. The bonding curve treats all cities identically; market strength emerges from demand.

```
Toronto: 2.5    NY Rangers: 2.2    Montreal: 2.0    Chicago: 1.9
Boston: 1.8     Detroit: 1.7       Philadelphia: 1.6 Pittsburgh: 1.6
Washington: 1.5 Edmonton: 1.5     Vegas: 1.5       Colorado: 1.4
Tampa Bay: 1.4  Florida: 1.3      Dallas: 1.3      Minnesota: 1.3
Los Angeles: 1.3 Carolina: 1.2    Calgary: 1.2     Nashville: 1.2
NY Islanders: 1.2 Seattle: 1.2    Vancouver: 1.2   New Jersey: 1.1
Winnipeg: 1.1   St. Louis: 1.1   Ottawa: 1.0      Buffalo: 1.0
San Jose: 1.0   Columbus: 0.9    Anaheim: 0.9     Utah: 0.8
```

---

## Financial Model Summary

Breakeven: ~8,000-10,000 active users.

| Scenario | Users | TVL | Revenue | Net Profit |
|----------|-------|-----|---------|------------|
| Conservative | 5K | $493K | $24.5K | ($36.4K) |
| Base Case | 10K | $1.48M | $73.5K | $12.6K |
| Optimistic | 25K | $4.93M | $245K | $158K |
| Bull Case | 50K | $12.3M | $613K | $476K |
| League Partner | 100K | $19.7M | $980K | $743K |

Infrastructure costs are dominated by hosting ($36K/yr) and support ($24K+ /yr). Oracle and gas costs are negligible on Base L2 (~$1K/yr total).

---

## Code Conventions

### Solidity

- Pragma: `^0.8.24`
- License: `UNLICENSED` (proprietary)
- Style: OpenZeppelin conventions (NatSpec on all public/external functions, explicit visibility, named return values where helpful)
- Math: 18-decimal WAD fixed-point for all internal calculations. USDC uses 6 decimals externally.
- Security: `nonReentrant` on all state-changing external functions, `whenNotPaused` on user-facing functions, checks-effects-interactions pattern
- Access control: OpenZeppelin AccessControl with role-based permissions
- Upgradeability: UUPS proxy pattern with 48-hour timelock on parameter changes
- City IDs: `uint8` (0-31), validated with `require(cityId < 32)`
- Game IDs: `uint256` (NHL API game ID, e.g., 2024020001)

### Naming

- City tokens: `$ANA`, `$BOS`, `$TOR`, etc. (3-letter NHL abbreviations preceded by $)
- Contract functions: camelCase (`buyToken`, `processRegularSeasonGame`)
- Events: PascalCase (`TokenPurchased`, `RegSeasonGameProcessed`)
- Constants: UPPER_SNAKE_CASE (`BASE_PRICE_WAD`, `PLAYOFF_R1_RATE`)
- Enum values: UPPER_SNAKE_CASE (`REG_WIN`, `OT_WIN`, `SO_WIN`)

### Testing

- Framework: Foundry (forge test)
- Test file naming: `ContractName.t.sol`
- Test function naming: `test_functionName_scenario_expectedBehavior`
- Fuzz testing on all math functions
- Invariant testing on bonding curve (treasury always >= total redemption value)

### Key Invariants to Maintain

1. **Solvency:** For every city, the SAFE treasury balance must always be >= the total USDC that would be returned if all outstanding tokens were sold back to the bonding curve at current supply. The bonding curve guarantees this by construction.
2. **Redistribution conservation:** The sum of (winner receives + loser consolation + platform fee + championship fee) must exactly equal the gross redistribution amount. No USDC is created or destroyed during redistribution.
3. **Supply consistency:** citySupply[cityId] in BondingCurveFactory must always equal CityToken(cityTokens[cityId]).totalSupply(). Minting and burning are the only supply-changing operations.
4. **Lock integrity:** A city can only be locked by OracleConsumer (via ORACLE_ROLE) and must be unlocked after every game result is processed. No city should remain locked for more than ~4 hours under normal operation.
5. **Fee accounting:** Total platform fees collected (tracked in ProtocolMetrics) must equal the sum of all fee events emitted.

---

## Product Screens (dApp at app.puck.city)

5 primary screens accessed via bottom tab bar (mobile) or side nav (desktop):

1. **Dashboard:** Portfolio value, 24h P&L, loyalty status, tonight's games for held cities, holdings breakdown, recent activity feed
2. **City Explorer:** 32-city sortable/filterable grid with live prices, sparklines, records. Smart filters: hot streaks, playoff contenders, rebuild bargains
3. **City Profile:** Price chart with bonding curve visualization, treasury balance, buy/sell trade panel, upcoming schedule, redistribution history, holder community chat
4. **Swap Terminal:** City-to-city atomic swap interface. From/to selectors, slippage estimate, 2% fee display, suggested swaps based on tonight's schedule
5. **League Feed:** Live scores ticker, real-time redistribution feed, city-specific chat rooms for holders

Marketing site (puck.city) is a single landing page with hero, live ticker, 3-step explainer, social proof, and one CTA. Separate from the product.

---

## External Dependencies

| Dependency | Role | Risk | Fallback |
|------------|------|------|----------|
| Base L2 | Settlement layer | Low | Migrate to Arbitrum/Optimism |
| USDC (Circle) | Settlement currency | Low | Add USDT as secondary |
| Chainlink Functions | Oracle data | Medium | Admin manual submission + dispute window |
| SAFE | Treasury custody | Low | Custom multisig (last resort) |
| NHL API (api-web.nhle.com) | Game data source | Low | ESPN API, sportsdata.io |
| Web3Auth or Privy | Social login for AA | Low | Swap providers (compatible APIs) |
| Stripe or MoonPay | Fiat onramp | Low | Transak as alternative processor |

---

## What NOT to Do

- Do NOT use em dashes in any output for this project. Use "to" for ranges, commas or semicolons for parentheticals.
- Do NOT create a PUCK governance token. Users buy CITY tokens directly. The PUCK token was eliminated in V6.
- Do NOT treat regular season and playoff overtime the same way. Regular season OT/SO gives the loser 1 point and triggers consolation. Playoff OT gives the loser nothing.
- Do NOT use shootouts in playoff logic. There are no shootouts in the NHL playoffs.
- Do NOT artificially weight bonding curves by market size. All 32 cities start on the same curve. Market demand creates the differentiation.
- Do NOT build a monolithic smart contract. The V5 PuckCity.sol approach failed. V6 uses 6 modular contracts.
- Do NOT use Ethereum mainnet or Polygon. The target chain is Base L2.
- Do NOT use the old Chainlink Client request/response pattern. Use Chainlink Functions.
- Do NOT store funds in smart contracts directly. All USDC flows through SAFE wallets.
- Do NOT build a content-heavy marketing website. The marketing site is a single landing page. The product is a 5-screen dApp.
- Do NOT use the term "Web3" in user-facing copy. Position as fan engagement, not crypto.

---

## Build Priority (What to Work on Next)

1. **BondingCurveFactory.sol** -- main user-facing contract. Depends on BondingCurveMath (done) and interfaces (done). Largest remaining contract (~400-500 lines).
2. **LoyaltyTracker.sol** -- batch-based FIFO holding duration tracking, Merkle proof distribution.
3. **TreasuryManager.sol** -- SAFE SDK integration for programmatic multisig execution.
4. **OracleConsumer.sol** -- Chainlink Functions wrapper, dispute window logic.
5. **Foundry test suite** -- math library tests, redistribution edge cases, integration tests with simulated game sequences.
6. **Deployment scripts** -- Base Sepolia testnet configuration, contract initialization, SAFE wallet creation.
7. **Subgraph mappings** -- event handler implementations for the schema.graphql.
8. **Frontend** -- React/Next.js dApp with the 5 screens specified above.
