// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.24;

/// @title IBondingCurveFactory
/// @notice Interface for the main user-facing bonding curve contract
interface IBondingCurveFactory {
    event TokenPurchased(address indexed buyer, uint8 indexed cityId, uint256 tokenAmount, uint256 usdcAmount);
    event TokenSold(address indexed seller, uint8 indexed cityId, uint256 tokenAmount, uint256 usdcProceeds);
    event CitySwapped(
        address indexed user, uint8 indexed fromCityId, uint8 indexed toCityId,
        uint256 fromAmount, uint256 toAmount
    );
    event TradingLocked(uint8 indexed cityA, uint8 indexed cityB, uint256 gameId);
    event TradingUnlocked(uint8 indexed cityA, uint8 indexed cityB, uint256 gameId);

    function buyToken(uint8 cityId, uint256 usdcAmount) external;
    function sellToken(uint8 cityId, uint256 tokenAmount) external;
    function swapCity(uint8 fromCityId, uint8 toCityId, uint256 tokenAmount) external;

    function getSpotPrice(uint8 cityId) external view returns (uint256);
    function getCostToBuy(uint8 cityId, uint256 tokenAmount) external view returns (uint256);
    function getProceedsFromSell(uint8 cityId, uint256 tokenAmount) external view returns (uint256);
    function getTokensForExactUSDC(uint8 cityId, uint256 usdcAmount) external view returns (uint256);
    function getCitySupply(uint8 cityId) external view returns (uint256);
    function isCityLocked(uint8 cityId) external view returns (bool);

    function lockCities(uint8 cityA, uint8 cityB, uint256 gameId) external;
    function unlockCities(uint8 cityA, uint8 cityB, uint256 gameId) external;
}

/// @title ITreasuryManager
/// @notice Interface for SAFE treasury wallet management
interface ITreasuryManager {
    event Deposited(uint8 indexed cityId, uint256 amount);
    event Withdrawn(uint8 indexed cityId, address indexed recipient, uint256 amount);
    event Transferred(uint8 indexed fromCityId, uint8 indexed toCityId, uint256 amount);
    event PlatformDeposited(uint256 amount);
    event ChampionshipPoolDeposited(uint256 amount);

    function deposit(uint8 cityId, uint256 amount) external;
    function withdraw(uint8 cityId, address recipient, uint256 amount) external;
    function transfer(uint8 fromCityId, uint8 toCityId, uint256 amount) external;
    function depositPlatform(uint256 amount) external;
    function depositChampionshipPool(uint256 amount) external;
    function getBalance(uint8 cityId) external view returns (uint256);
    function getPlatformBalance() external view returns (uint256);
    function getChampionshipPoolBalance() external view returns (uint256);
}

/// @title IRedistributionEngine
/// @notice Interface for game-day treasury redistribution
///
/// NHL OVERTIME RULES (critical for correct tokenomics):
///
/// REGULAR SEASON:
///   - Tied after 60 min regulation -> 5 min 3-on-3 overtime -> shootout if still tied
///   - Winner ALWAYS gets 2 standings points regardless of how game was decided
///   - Loser gets 1 point if game went to OT or SO (the "loser point")
///   - Loser gets 0 points if game was decided in regulation
///   - This means reg season games distribute either 2 points (reg win) or 3 points (OT/SO)
///   - Redistribution: OT/SO losses get consolation (reflecting the loser point value)
///
/// PLAYOFFS:
///   - Tied after 60 min regulation -> continuous 20 min 5-on-5 overtime periods
///   - First goal wins. No time limit on OT. No shootouts. Games can go to 2OT, 3OT, etc.
///   - NO LOSER POINTS in the playoffs. Winner takes the game, loser gets nothing.
///   - Whether the game ended in regulation or 4OT does NOT affect redistribution
///   - The only variable for playoff redistribution is which round (R1, R2, CF, SCF)
///   - Each round is a best-of-7 series. Team that wins 4 games advances.
///   - When a team is eliminated from a series, a one-time elimination bonus transfers
interface IRedistributionEngine {
    /// @notice Regular season result types (how the game was decided)
    /// REG_WIN: Decided in regulation. Winner 2 pts, loser 0 pts.
    /// OT_WIN: Decided in 3-on-3 overtime. Winner 2 pts, loser 1 pt.
    /// SO_WIN: Decided in shootout. Winner 2 pts, loser 1 pt.
    enum RegSeasonResultType { REG_WIN, OT_WIN, SO_WIN }

    event RegSeasonGameProcessed(
        uint256 indexed gameId,
        uint8 indexed winnerCityId,
        uint8 indexed loserCityId,
        RegSeasonResultType resultType,
        uint256 winnerReceived,
        uint256 loserPaid,
        uint256 loserConsolation
    );

    /// @notice Playoff result event. No result subtype needed because
    ///         every playoff game is a binary win/loss with no loser point.
    event PlayoffGameProcessed(
        uint256 indexed gameId,
        uint8 indexed winnerCityId,
        uint8 indexed loserCityId,
        uint8 playoffRound,
        uint256 winnerReceived,
        uint256 loserPaid
    );

    event SeriesEliminationProcessed(
        uint8 indexed eliminatedCityId,
        uint8 indexed advancingCityId,
        uint256 bonusAmount
    );

    event ChampionshipPoolDistributed(
        uint8 indexed championCityId,
        uint256 championAmount,
        uint8 indexed runnerUpCityId,
        uint256 runnerUpAmount
    );

    /// @notice Process a regular season game result
    function processRegularSeasonGame(
        uint256 gameId,
        uint8 winnerCityId,
        uint8 loserCityId,
        RegSeasonResultType resultType
    ) external;

    /// @notice Process a playoff game result
    /// @dev No result subtype. Playoff OT does not change the redistribution.
    ///      The rate depends solely on playoffRound.
    function processPlayoffGame(
        uint256 gameId,
        uint8 winnerCityId,
        uint8 loserCityId,
        uint8 playoffRound
    ) external;

    /// @notice Process series elimination when a team loses 4 games in a best-of-7
    function processSeriesElimination(
        uint8 eliminatedCityId,
        uint8 advancingCityId
    ) external;

    /// @notice End-of-season championship pool distribution
    function distributeChampionshipPool(
        uint8 championCityId,
        uint8 runnerUpCityId,
        uint8[2] calldata confFinalists
    ) external;
}

/// @title ILoyaltyTracker
/// @notice Interface for holding duration and loyalty multiplier tracking
interface ILoyaltyTracker {
    enum LoyaltyTier { BRONZE, SILVER, GOLD, PLATINUM, DIAMOND }

    event PurchaseRegistered(address indexed user, uint8 indexed cityId, uint256 amount, uint256 batchId);
    event SaleRegistered(address indexed user, uint8 indexed cityId, uint256 amount);

    function registerPurchase(address user, uint8 cityId, uint256 amount) external;
    function registerSale(address user, uint8 cityId, uint256 amount) external;
    function getEffectiveMultiplier(address user, uint8 cityId) external view returns (uint256);
    function getUserTier(address user, uint8 cityId) external view returns (LoyaltyTier);
    function getUserHoldingDays(address user, uint8 cityId) external view returns (uint256);
}

/// @title IOracleConsumer
/// @notice Interface for NHL data oracle integration via Chainlink Functions
interface IOracleConsumer {
    event GameResultReceived(
        uint256 indexed gameId,
        uint8 homeCityId, uint8 awayCityId,
        uint8 homeScore, uint8 awayScore,
        bool isRegSeasonOT, bool isRegSeasonSO,
        bool isPlayoff, uint8 playoffRound
    );
    event PuckDropDetected(
        uint256 indexed gameId,
        uint8 indexed homeCityId,
        uint8 indexed awayCityId
    );
    event ManualResultSubmitted(uint256 indexed gameId, address indexed submitter);

    function requestGameResult(uint256 gameId) external;
    function requestPuckDrop(uint256 gameId) external;

    function submitManualResult(
        uint256 gameId,
        uint8 homeCityId,
        uint8 awayCityId,
        uint8 homeScore,
        uint8 awayScore,
        bool isRegSeasonOT,
        bool isRegSeasonSO,
        bool isPlayoff,
        uint8 playoffRound
    ) external;
}
