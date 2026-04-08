// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.24;

/// @title BondingCurveMath
/// @author Fan City Limited
/// @notice Fixed-point math library for polynomial bonding curve pricing
/// @dev All calculations use 18-decimal fixed-point (WAD) precision.
///      Price function: P(s) = BASE_PRICE + COEFFICIENT * s^EXPONENT
///      where s = circulating supply, EXPONENT = 1.5 (3/2)
///
///      Using s^(3/2) = s * sqrt(s) avoids the need for a general
///      power function, making the math exact and gas-efficient.
///
///      The integral of s^(3/2) is (2/5) * s^(5/2) = (2/5) * s^2 * sqrt(s)
///      This is used for cost-to-buy and proceeds-from-sell calculations.
library BondingCurveMath {
    /// @dev 1e18 scaling factor (WAD)
    uint256 internal constant WAD = 1e18;

    /// @dev Base price floor: 0.10 USDC = 100000 in 6-decimal USDC
    ///      Stored as WAD for internal math: 0.1e18
    uint256 internal constant BASE_PRICE_WAD = 0.1e18;

    /// @dev Coefficient controlling curve steepness.
    ///      Calibrated so that at supply=10000, spot price ~= $5.10 USDC
    ///      5e-6 in WAD = 5e12
    uint256 internal constant COEFFICIENT_WAD = 5e12;

    /// @dev Exponent is 3/2 (1.5). We implement this as s * sqrt(s)
    ///      rather than using a general pow function, for exactness.

    /// @dev USDC has 6 decimals
    uint256 internal constant USDC_DECIMALS = 1e6;

    // =========================================================================
    // SQRT via Babylonian method (integer square root, then scale to WAD)
    // =========================================================================

    /// @notice Computes floor(sqrt(x)) for a uint256
    /// @param x The value to take the square root of
    /// @return z The integer square root
    function sqrt(uint256 x) internal pure returns (uint256 z) {
        if (x == 0) return 0;
        z = x;
        uint256 y = (z + 1) / 2;
        while (y < z) {
            z = y;
            y = (z + x / z) / 2;
        }
    }

    /// @notice Computes sqrt(x) in WAD precision
    /// @dev sqrt(x * WAD^2) / WAD = sqrt(x) in WAD
    /// @param x Value in WAD (i.e., the actual number * 1e18)
    /// @return Square root in WAD
    function sqrtWad(uint256 x) internal pure returns (uint256) {
        if (x == 0) return 0;
        // To get sqrt in WAD precision: sqrt(x * WAD)
        // But x is already in WAD, so we want sqrt of the raw value * 1e18
        // sqrt(x * 1e18) gives us the result in WAD
        return sqrt(x * WAD);
    }

    // =========================================================================
    // CORE PRICING FUNCTIONS
    // =========================================================================

    /// @notice Spot price at a given supply level
    /// @param supply Current circulating supply (raw token count, 18 decimals)
    /// @return price Price in WAD (divide by 1e18 and multiply by USDC_DECIMALS for USDC)
    function spotPrice(uint256 supply) internal pure returns (uint256) {
        if (supply == 0) return BASE_PRICE_WAD;
        // P(s) = BASE_PRICE + COEFFICIENT * s^(3/2)
        // s^(3/2) = s * sqrt(s)
        uint256 sqrtS = sqrtWad(supply);
        // supply is in WAD, sqrtS is in WAD
        // supply * sqrtS / WAD = s^(3/2) in WAD
        uint256 sPow = (supply * sqrtS) / WAD;
        // COEFFICIENT * s^(3/2) / WAD (since both are WAD-scaled)
        uint256 curvePart = (COEFFICIENT_WAD * sPow) / WAD;
        return BASE_PRICE_WAD + curvePart;
    }

    /// @notice Cost to buy `amount` tokens starting from `currentSupply`
    /// @dev Integral of P(s) from currentSupply to currentSupply + amount
    ///      = BASE_PRICE * amount + COEFFICIENT * integral(s^(3/2)) from a to b
    ///      integral(s^(3/2)) = (2/5) * s^(5/2)
    ///      s^(5/2) = s^2 * sqrt(s)
    /// @param currentSupply Current supply before purchase (WAD)
    /// @param amount Number of tokens to buy (WAD)
    /// @return cost Total cost in WAD
    function costToBuy(uint256 currentSupply, uint256 amount) internal pure returns (uint256) {
        if (amount == 0) return 0;

        uint256 newSupply = currentSupply + amount;

        // Base component: BASE_PRICE * amount
        uint256 baseCost = (BASE_PRICE_WAD * amount) / WAD;

        // Curve component: COEFFICIENT * (2/5) * [newSupply^(5/2) - currentSupply^(5/2)]
        uint256 integralNew = _integralAt(newSupply);
        uint256 integralOld = _integralAt(currentSupply);
        uint256 curveCost = (COEFFICIENT_WAD * (integralNew - integralOld)) / WAD;

        return baseCost + curveCost;
    }

    /// @notice Proceeds from selling `amount` tokens starting from `currentSupply`
    /// @dev Integral of P(s) from (currentSupply - amount) to currentSupply
    /// @param currentSupply Current supply before sale (WAD)
    /// @param amount Number of tokens to sell (WAD)
    /// @return proceeds Total USDC received in WAD
    function proceedsFromSell(uint256 currentSupply, uint256 amount) internal pure returns (uint256) {
        if (amount == 0 || amount > currentSupply) return 0;

        uint256 remainingSupply = currentSupply - amount;

        uint256 basePart = (BASE_PRICE_WAD * amount) / WAD;

        uint256 integralHigh = _integralAt(currentSupply);
        uint256 integralLow = _integralAt(remainingSupply);
        uint256 curvePart = (COEFFICIENT_WAD * (integralHigh - integralLow)) / WAD;

        return basePart + curvePart;
    }

    /// @notice Compute how many tokens can be bought with a given USDC amount
    /// @dev Binary search over costToBuy. 64 iterations gives precision to ~1e-18
    /// @param currentSupply Current supply (WAD)
    /// @param usdcAmountWad USDC to spend (in WAD for internal calc)
    /// @return tokenAmount Number of tokens that can be purchased (WAD)
    function tokensForExactUSDC(uint256 currentSupply, uint256 usdcAmountWad) internal pure returns (uint256) {
        if (usdcAmountWad == 0) return 0;

        // Upper bound: at minimum price (BASE_PRICE), max tokens = usdcAmount / BASE_PRICE * 2
        uint256 low = 0;
        uint256 high = (usdcAmountWad * WAD * 2) / BASE_PRICE_WAD;

        // Binary search
        for (uint256 i = 0; i < 64; i++) {
            uint256 mid = (low + high) / 2;
            if (mid == 0) break;

            uint256 cost = costToBuy(currentSupply, mid);
            if (cost <= usdcAmountWad) {
                low = mid;
            } else {
                high = mid;
            }

            // Convergence check
            if (high - low <= 1) break;
        }

        // Verify we don't overshoot
        if (costToBuy(currentSupply, low + 1) <= usdcAmountWad) {
            return low + 1;
        }
        return low;
    }

    // =========================================================================
    // INTERNAL HELPERS
    // =========================================================================

    /// @notice Evaluate (2/5) * s^(5/2) at a given supply
    /// @dev s^(5/2) = s^2 * sqrt(s)
    ///      We compute this step by step to avoid overflow:
    ///      1. sqrtS = sqrt(s) in WAD
    ///      2. sSquared = s * s / WAD (s^2 in WAD)
    ///      3. result = sSquared * sqrtS / WAD (s^(5/2) in WAD)
    ///      4. Multiply by 2 and divide by 5 for the (2/5) factor
    /// @param s Supply value in WAD
    /// @return The integral value (2/5) * s^(5/2) in WAD
    function _integralAt(uint256 s) internal pure returns (uint256) {
        if (s == 0) return 0;

        uint256 sqrtS = sqrtWad(s);
        // s^2 in WAD: (s * s) / WAD
        uint256 sSquared = (s * s) / WAD;
        // s^(5/2) in WAD: sSquared * sqrtS / WAD
        uint256 sPow5_2 = (sSquared * sqrtS) / WAD;
        // (2/5) * s^(5/2)
        return (2 * sPow5_2) / 5;
    }

    // =========================================================================
    // CONVERSION HELPERS
    // =========================================================================

    /// @notice Convert WAD price to 6-decimal USDC amount
    /// @param wadAmount Amount in WAD (18 decimals)
    /// @return USDC amount (6 decimals)
    function wadToUSDC(uint256 wadAmount) internal pure returns (uint256) {
        return wadAmount / (WAD / USDC_DECIMALS);
    }

    /// @notice Convert 6-decimal USDC to WAD
    /// @param usdcAmount Amount in USDC (6 decimals)
    /// @return WAD amount (18 decimals)
    function usdcToWad(uint256 usdcAmount) internal pure returns (uint256) {
        return usdcAmount * (WAD / USDC_DECIMALS);
    }
}
