/**
 * Puck.City - Chainlink Functions: NHL Game Result Fetcher
 * =========================================================
 * 
 * This JavaScript runs inside a Chainlink Functions DON (Decentralized Oracle Network).
 * It fetches game results from the NHL API and returns structured data on-chain.
 * 
 * The NHL API (api-web.nhle.com) is public and does not require authentication.
 * 
 * Key NHL API behavior:
 * - Regular season games can end in regulation, overtime (OT), or shootout (SO)
 * - Playoff games can ONLY end in regulation or overtime (NO shootouts in playoffs)
 * - Playoff overtime is continuous 20-minute periods until a goal is scored
 * - The API field "gameOutcome.lastPeriodType" indicates how the game ended:
 *     "REG" = regulation
 *     "OT"  = overtime  
 *     "SO"  = shootout (regular season only)
 * - The API field "gameType" indicates:
 *     2 = regular season
 *     3 = playoff
 * 
 * Input args (passed from the smart contract):
 *   args[0] = gameId (NHL API game ID, e.g. "2024020001")
 * 
 * Returns (ABI-encoded):
 *   gameId (uint256)
 *   homeCityIndex (uint8) - mapped from NHL team triCode to our 0-31 index
 *   awayCityIndex (uint8)
 *   homeScore (uint8)
 *   awayScore (uint8)
 *   isRegSeasonOT (bool) - true only for regular season OT wins
 *   isRegSeasonSO (bool) - true only for regular season shootout wins
 *   isPlayoff (bool)
 *   playoffRound (uint8) - 0 for regular season, 1-4 for playoff rounds
 */

// NHL team triCode to Puck.City city index (0-31) mapping
const TEAM_TO_CITY = {
  "ANA": 0,  "UTA": 1,  "BOS": 2,  "BUF": 3,
  "CGY": 4,  "CAR": 5,  "CHI": 6,  "COL": 7,
  "CBJ": 8,  "DAL": 9,  "DET": 10, "EDM": 11,
  "FLA": 12, "LAK": 13, "MIN": 14, "MTL": 15,
  "NSH": 16, "NJD": 17, "NYI": 18, "NYR": 19,
  "OTT": 20, "PHI": 21, "PIT": 22, "SJS": 23,
  "SEA": 24, "STL": 25, "TBL": 26, "TOR": 27,
  "VAN": 28, "VGK": 29, "WSH": 30, "WPG": 31
};

// Note: Arizona Coyotes relocated to Utah (Utah Hockey Club) for 2024-25 season.
// The triCode "UTA" is used for the Utah/Arizona franchise at city index 1.
// If the franchise changes triCode in future seasons, update this mapping.

const gameId = args[0];

if (!gameId) {
  throw new Error("Missing gameId argument");
}

// Fetch game data from NHL API
// The gamecenter endpoint provides complete game details
const url = `https://api-web.nhle.com/v1/gamecenter/${gameId}/boxscore`;

const response = await Functions.makeHttpRequest({
  url: url,
  method: "GET",
  timeout: 10000,
});

if (response.error) {
  throw new Error(`NHL API request failed: ${response.error}`);
}

const game = response.data;

// Validate game is final
if (game.gameState !== "OFF" && game.gameState !== "FINAL") {
  throw new Error(`Game ${gameId} is not final. State: ${game.gameState}`);
}

// Extract team triCodes
const homeTriCode = game.homeTeam.abbrev;
const awayTriCode = game.awayTeam.abbrev;

// Map to city indices
const homeCityIndex = TEAM_TO_CITY[homeTriCode];
const awayCityIndex = TEAM_TO_CITY[awayTriCode];

if (homeCityIndex === undefined || awayCityIndex === undefined) {
  throw new Error(`Unknown team: home=${homeTriCode}, away=${awayTriCode}`);
}

// Extract scores
const homeScore = game.homeTeam.score;
const awayScore = game.awayTeam.score;

if (homeScore === awayScore) {
  throw new Error(`Tied game should not be final: ${homeScore}-${awayScore}`);
}

// Determine game type and how it was decided
const gameType = game.gameType; // 2 = regular season, 3 = playoff
const isPlayoff = gameType === 3;

// How the game ended
const lastPeriodType = game.gameOutcome?.lastPeriodType || "REG";

let isRegSeasonOT = false;
let isRegSeasonSO = false;

if (!isPlayoff) {
  // Regular season: track whether it went to OT or SO
  // This matters because the loser gets a standings point in OT/SO
  isRegSeasonOT = lastPeriodType === "OT";
  isRegSeasonSO = lastPeriodType === "SO";
}
// In playoffs: we do not track OT vs regulation because it does not
// affect redistribution. A playoff win is a playoff win, period.
// The API will show lastPeriodType as "OT" for playoff OT games,
// but we intentionally ignore this for redistribution purposes.

// Determine playoff round
// The NHL API includes playoff series information
let playoffRound = 0;
if (isPlayoff) {
  // The gameId encodes the round:
  // 2024030 + round(1-4) + series(1-8) + game(1-7)
  // Example: 2024030111 = 2024 playoffs, round 1, series 1, game 1
  // We extract the round digit
  const gameIdStr = String(gameId);
  if (gameIdStr.length >= 9) {
    const roundDigit = parseInt(gameIdStr.charAt(7));
    if (roundDigit >= 1 && roundDigit <= 4) {
      playoffRound = roundDigit;
    }
  }
  
  // Fallback: if we cannot parse the round from gameId, default to round 1
  if (playoffRound === 0) {
    playoffRound = 1;
  }
}

// Encode the result for on-chain consumption
// Pack into a bytes response that the contract will decode
// Format: gameId(uint256) | homeCityIndex(uint8) | awayCityIndex(uint8) | 
//         homeScore(uint8) | awayScore(uint8) | isRegSeasonOT(bool) | 
//         isRegSeasonSO(bool) | isPlayoff(bool) | playoffRound(uint8)
return Functions.encodeUint256(BigInt(gameId))
  // For more complex encoding, we pack multiple values:
  // bits [255:248] = homeCityIndex
  // bits [247:240] = awayCityIndex  
  // bits [239:232] = homeScore
  // bits [231:224] = awayScore
  // bits [223:216] = flags (bit 0 = isRegSeasonOT, bit 1 = isRegSeasonSO, bit 2 = isPlayoff)
  // bits [215:208] = playoffRound

const flags = (isRegSeasonOT ? 1 : 0) 
            | (isRegSeasonSO ? 2 : 0) 
            | (isPlayoff ? 4 : 0);

const packed = BigInt(homeCityIndex) << 248n
             | BigInt(awayCityIndex) << 240n
             | BigInt(homeScore) << 232n
             | BigInt(awayScore) << 224n
             | BigInt(flags) << 216n
             | BigInt(playoffRound) << 208n;

return Functions.encodeUint256(packed);
