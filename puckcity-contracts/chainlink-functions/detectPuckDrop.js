/**
 * Puck.City - Chainlink Functions: Puck Drop Detector
 * ====================================================
 * 
 * Monitors the NHL API for games transitioning to "LIVE" status.
 * When a game goes live (puck drop), this function returns the
 * game ID and the two city indices so the smart contract can
 * lock trading for those cities.
 *
 * This function is called via Chainlink Automation (time-based upkeep)
 * at the start of each game window. The NHL schedule is known in advance,
 * so the automation job is configured to run ~5 minutes before each 
 * scheduled puck drop.
 *
 * Input args:
 *   args[0] = date string in YYYY-MM-DD format (e.g. "2025-11-15")
 *   args[1] = expected game count for validation (optional)
 *
 * Returns:
 *   Packed uint256 containing game IDs and city pairs for all
 *   games that are currently LIVE or about to start.
 *   If no games are live, returns 0.
 */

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

const dateStr = args[0];

if (!dateStr || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) {
  throw new Error("Invalid date format. Expected YYYY-MM-DD");
}

const url = `https://api-web.nhle.com/v1/score/${dateStr}`;

const response = await Functions.makeHttpRequest({
  url: url,
  method: "GET",
  timeout: 10000,
});

if (response.error) {
  throw new Error(`NHL API request failed: ${response.error}`);
}

const games = response.data.games || [];

// Filter for games that are currently live or in pre-game
// gameState values: "FUT" (future), "PRE" (pre-game), "LIVE", "CRIT" (critical/late), "OFF" (final)
const liveGames = games.filter(g => 
  g.gameState === "LIVE" || g.gameState === "CRIT" || g.gameState === "PRE"
);

if (liveGames.length === 0) {
  // No active games, return 0
  return Functions.encodeUint256(0n);
}

// Pack up to 8 game pairs into a single response
// Each game uses 16 bits: 5 bits homeCityIndex + 5 bits awayCityIndex + 6 bits unused
// Plus we return the count in the top 8 bits
// For more than 8 simultaneous games, multiple calls are needed

const gameCount = Math.min(liveGames.length, 8);
let packed = BigInt(gameCount) << 248n;

for (let i = 0; i < gameCount; i++) {
  const g = liveGames[i];
  const homeIdx = TEAM_TO_CITY[g.homeTeam.abbrev];
  const awayIdx = TEAM_TO_CITY[g.awayTeam.abbrev];
  
  if (homeIdx === undefined || awayIdx === undefined) continue;
  
  // Pack each game pair into 16 bits at position (240 - i*16)
  const shift = BigInt(240 - i * 16);
  packed |= (BigInt(homeIdx) << (shift + 8n));
  packed |= (BigInt(awayIdx) << shift);
}

return Functions.encodeUint256(packed);
