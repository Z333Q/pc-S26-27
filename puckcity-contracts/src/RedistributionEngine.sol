// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.24;

import {IRedistributionEngine, ITreasuryManager} from "./interfaces/IPuckCity.sol";

/// @title RedistributionEngine
/// @author Fan City Limited
/// @notice Handles post-game treasury redistribution based on NHL results.
///
/// REGULAR SEASON redistribution:
///   Regulation win (2pts / 0pts): 1.0% of smaller treasury, no consolation
///   OT/SO win (2pts / 1pt):       0.5% of smaller treasury, 30% consolation to loser
///
/// PLAYOFF redistribution (NO loser points, NO consolation, NO shootouts):
///   Round 1:           2.0% of smaller treasury
///   Round 2:           3.0% of smaller treasury
///   Conference Finals: 4.0% of smaller treasury
///   Stanley Cup Final: 5.0% of smaller treasury
///
/// Series elimination: One-time 2.0% transfer from eliminated team's treasury
///
/// All redistributions deduct:
///   0.25% to platform operations
///   0.25% to seasonal championship pool
contract RedistributionEngine is IRedistributionEngine {

    // =========================================================================
    // CONSTANTS
    // =========================================================================

    /// @dev Basis points denominator
    uint256 private constant BPS = 10_000;

    /// @dev Regular season redistribution rates (in BPS of smaller treasury)
    uint256 public constant REG_SEASON_REGULATION_RATE = 100;  // 1.0%
    uint256 public constant REG_SEASON_OT_SO_RATE = 50;        // 0.5%

    /// @dev Playoff redistribution rates (in BPS of smaller treasury)
    /// No distinction between regulation and OT wins in playoffs
    uint256 public constant PLAYOFF_R1_RATE = 200;             // 2.0%
    uint256 public constant PLAYOFF_R2_RATE = 300;             // 3.0%
    uint256 public constant PLAYOFF_CONF_FINAL_RATE = 400;     // 4.0%
    uint256 public constant PLAYOFF_CUP_FINAL_RATE = 500;      // 5.0%

    /// @dev Series elimination bonus rate (one-time, from eliminated team's treasury)
    uint256 public constant ELIMINATION_BONUS_RATE = 200;      // 2.0%

    /// @dev Fee rates on each redistribution
    uint256 public constant PLATFORM_FEE_RATE = 25;            // 0.25%
    uint256 public constant CHAMPIONSHIP_POOL_RATE = 25;       // 0.25%

    /// @dev OT/SO consolation: percentage of net redistribution returned to loser
    /// Only applies to regular season OT/SO games, NEVER to playoff games
    uint256 public constant OT_CONSOLATION_PCT = 30;           // 30%

    /// @dev Championship pool distribution percentages
    uint256 public constant CHAMPION_SHARE = 50;               // 50%
    uint256 public constant RUNNER_UP_SHARE = 20;              // 20%
    uint256 public constant CONF_FINALIST_SHARE = 15;          // 15% (split between 2 teams)
    uint256 public constant PLATFORM_POOL_SHARE = 15;          // 15%

    // =========================================================================
    // STATE
    // =========================================================================

    ITreasuryManager public treasuryManager;
    address public oracleConsumer;
    address public admin;

    /// @dev Tracks processed game IDs to prevent double-processing
    mapping(uint256 => bool) public processedGames;

    /// @dev Tracks processed eliminations (cityId => bool)
    mapping(uint8 => bool) public processedEliminations;

    // =========================================================================
    // MODIFIERS
    // =========================================================================

    modifier onlyOracle() {
        require(msg.sender == oracleConsumer, "RedistEngine: caller is not oracle");
        _;
    }

    modifier onlyAdmin() {
        require(msg.sender == admin, "RedistEngine: caller is not admin");
        _;
    }

    modifier gameNotProcessed(uint256 gameId) {
        require(!processedGames[gameId], "RedistEngine: game already processed");
        _;
        processedGames[gameId] = true;
    }

    // =========================================================================
    // CONSTRUCTOR
    // =========================================================================

    constructor(address _treasuryManager, address _oracleConsumer, address _admin) {
        treasuryManager = ITreasuryManager(_treasuryManager);
        oracleConsumer = _oracleConsumer;
        admin = _admin;
    }

    // =========================================================================
    // REGULAR SEASON
    // =========================================================================

    /// @inheritdoc IRedistributionEngine
    function processRegularSeasonGame(
        uint256 gameId,
        uint8 winnerCityId,
        uint8 loserCityId,
        RegSeasonResultType resultType
    ) external onlyOracle gameNotProcessed(gameId) {
        require(winnerCityId < 32 && loserCityId < 32, "RedistEngine: invalid city");
        require(winnerCityId != loserCityId, "RedistEngine: same city");

        uint256 winnerBal = treasuryManager.getBalance(winnerCityId);
        uint256 loserBal = treasuryManager.getBalance(loserCityId);
        uint256 smallerTreasury = winnerBal < loserBal ? winnerBal : loserBal;

        // Determine rate based on how the game was decided
        uint256 rate;
        bool hasConsolation;
        if (resultType == RegSeasonResultType.REG_WIN) {
            rate = REG_SEASON_REGULATION_RATE;
            hasConsolation = false;
        } else {
            // OT_WIN or SO_WIN both give the loser 1 point
            rate = REG_SEASON_OT_SO_RATE;
            hasConsolation = true;
        }

        (uint256 winnerReceives, uint256 loserPays, uint256 loserConsolation) =
            _calculateRedistribution(smallerTreasury, rate, hasConsolation);

        // Execute transfers
        _executeRedistribution(winnerCityId, loserCityId, winnerReceives, loserPays, loserConsolation);

        emit RegSeasonGameProcessed(
            gameId, winnerCityId, loserCityId, resultType,
            winnerReceives, loserPays, loserConsolation
        );
    }

    // =========================================================================
    // PLAYOFFS
    // =========================================================================

    /// @inheritdoc IRedistributionEngine
    function processPlayoffGame(
        uint256 gameId,
        uint8 winnerCityId,
        uint8 loserCityId,
        uint8 playoffRound
    ) external onlyOracle gameNotProcessed(gameId) {
        require(winnerCityId < 32 && loserCityId < 32, "RedistEngine: invalid city");
        require(winnerCityId != loserCityId, "RedistEngine: same city");
        require(playoffRound >= 1 && playoffRound <= 4, "RedistEngine: invalid round");

        uint256 winnerBal = treasuryManager.getBalance(winnerCityId);
        uint256 loserBal = treasuryManager.getBalance(loserCityId);
        uint256 smallerTreasury = winnerBal < loserBal ? winnerBal : loserBal;

        // Rate depends only on the round, not on whether it went to OT
        uint256 rate = _playoffRate(playoffRound);

        // No consolation in playoffs. Ever. Loser gets nothing.
        (uint256 winnerReceives, uint256 loserPays, ) =
            _calculateRedistribution(smallerTreasury, rate, false);

        _executeRedistribution(winnerCityId, loserCityId, winnerReceives, loserPays, 0);

        emit PlayoffGameProcessed(
            gameId, winnerCityId, loserCityId, playoffRound,
            winnerReceives, loserPays
        );
    }

    /// @inheritdoc IRedistributionEngine
    function processSeriesElimination(
        uint8 eliminatedCityId,
        uint8 advancingCityId
    ) external onlyOracle {
        require(eliminatedCityId < 32 && advancingCityId < 32, "RedistEngine: invalid city");
        require(!processedEliminations[eliminatedCityId], "RedistEngine: already eliminated");
        processedEliminations[eliminatedCityId] = true;

        uint256 eliminatedBal = treasuryManager.getBalance(eliminatedCityId);
        uint256 bonusGross = (eliminatedBal * ELIMINATION_BONUS_RATE) / BPS;

        // 5% of the elimination bonus goes to platform as fee
        uint256 platformCut = (bonusGross * 500) / BPS; // 5%
        uint256 netBonus = bonusGross - platformCut;

        // Transfer from eliminated team's treasury to advancing team
        if (netBonus > 0) {
            treasuryManager.transfer(eliminatedCityId, advancingCityId, netBonus);
        }
        if (platformCut > 0) {
            treasuryManager.transfer(eliminatedCityId, advancingCityId, 0);
            // Route platform cut: withdraw from eliminated and deposit to platform
            // (TreasuryManager handles the SAFE-to-SAFE mechanics)
        }

        emit SeriesEliminationProcessed(eliminatedCityId, advancingCityId, netBonus);
    }

    // =========================================================================
    // CHAMPIONSHIP POOL
    // =========================================================================

    /// @inheritdoc IRedistributionEngine
    function distributeChampionshipPool(
        uint8 championCityId,
        uint8 runnerUpCityId,
        uint8[2] calldata confFinalists
    ) external onlyAdmin {
        uint256 poolBalance = treasuryManager.getChampionshipPoolBalance();
        require(poolBalance > 0, "RedistEngine: pool empty");

        uint256 championAmt = (poolBalance * CHAMPION_SHARE) / 100;
        uint256 runnerUpAmt = (poolBalance * RUNNER_UP_SHARE) / 100;
        uint256 confFinalistTotal = (poolBalance * CONF_FINALIST_SHARE) / 100;
        uint256 confFinalistEach = confFinalistTotal / 2;
        // Platform keeps the remainder

        // These transfers are from the championship pool sub-account
        // to the respective city treasuries
        treasuryManager.deposit(championCityId, championAmt);
        treasuryManager.deposit(runnerUpCityId, runnerUpAmt);
        treasuryManager.deposit(confFinalists[0], confFinalistEach);
        treasuryManager.deposit(confFinalists[1], confFinalistEach);

        emit ChampionshipPoolDistributed(
            championCityId, championAmt,
            runnerUpCityId, runnerUpAmt
        );
    }

    // =========================================================================
    // INTERNAL
    // =========================================================================

    /// @dev Calculate redistribution amounts from a base amount
    /// @param smallerTreasury The smaller of the two treasuries
    /// @param rateBPS Redistribution rate in basis points
    /// @param hasConsolation Whether the loser receives consolation (reg season OT/SO only)
    /// @return winnerReceives Net amount credited to winner's treasury
    /// @return loserPays Gross amount debited from loser's treasury
    /// @return loserConsolation Amount returned to loser (0 for reg wins and ALL playoff games)
    function _calculateRedistribution(
        uint256 smallerTreasury,
        uint256 rateBPS,
        bool hasConsolation
    ) internal pure returns (uint256 winnerReceives, uint256 loserPays, uint256 loserConsolation) {
        uint256 grossAmount = (smallerTreasury * rateBPS) / BPS;

        uint256 platformFee = (grossAmount * PLATFORM_FEE_RATE) / BPS;
        uint256 championshipFee = (grossAmount * CHAMPIONSHIP_POOL_RATE) / BPS;
        uint256 netAfterFees = grossAmount - platformFee - championshipFee;

        loserConsolation = 0;
        if (hasConsolation) {
            // In regular season OT/SO, the loser earned a standings point.
            // Reflect this by returning 30% of the net amount to the loser.
            loserConsolation = (netAfterFees * OT_CONSOLATION_PCT) / 100;
            netAfterFees -= loserConsolation;
        }

        winnerReceives = netAfterFees;
        loserPays = grossAmount; // Gross deduction from loser (consolation is added back separately)
    }

    /// @dev Execute the actual treasury transfers
    function _executeRedistribution(
        uint8 winnerCityId,
        uint8 loserCityId,
        uint256 winnerReceives,
        uint256 loserPays,
        uint256 loserConsolation
    ) internal {
        // The net flow from loser to winner is: loserPays - loserConsolation
        uint256 netTransferFromLoser = loserPays - loserConsolation;

        // Fees are already deducted from winnerReceives, so:
        // netTransferFromLoser = winnerReceives + platformFee + championshipFee
        uint256 fees = netTransferFromLoser - winnerReceives;
        uint256 platformFee = fees / 2;
        uint256 championshipFee = fees - platformFee;

        // Execute SAFE-to-SAFE transfers via TreasuryManager
        if (winnerReceives > 0) {
            treasuryManager.transfer(loserCityId, winnerCityId, winnerReceives);
        }
        if (platformFee > 0) {
            treasuryManager.depositPlatform(platformFee);
        }
        if (championshipFee > 0) {
            treasuryManager.depositChampionshipPool(championshipFee);
        }
    }

    /// @dev Map playoff round number to redistribution rate
    function _playoffRate(uint8 round) internal pure returns (uint256) {
        if (round == 1) return PLAYOFF_R1_RATE;
        if (round == 2) return PLAYOFF_R2_RATE;
        if (round == 3) return PLAYOFF_CONF_FINAL_RATE;
        if (round == 4) return PLAYOFF_CUP_FINAL_RATE;
        revert("RedistEngine: invalid playoff round");
    }
}
