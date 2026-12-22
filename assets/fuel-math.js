/* Percent inputs are 0–100. Volumes are in US gallons. */
(function (root) {
  'use strict';

  const EPSILON = 1e-8;
  const percent = value => Number.isFinite(value) && value >= 0 && value <= 100;
  const invalid = (field, message) => ({ok: false, title: 'Check your inputs', field, message});
  const volumeSupported = value => {
    const units = value * 1000;
    return Number.isSafeInteger(Math.round(units)) && Math.abs(units - Math.round(units)) < EPSILON;
  };

  // Round the endpoints inward so a displayed endpoint can always be selected.
  // Very narrow ranges, or an accepted target near an edge, may need more digits.
  function reachable(min, max, target) {
    if (max - min <= EPSILON) return 'E' + Number(min.toFixed(8));
    const valid = target >= min - EPSILON && target <= max + EPSILON;
    for (let digits = 1; digits <= 8; digits++) {
      const scale = 10 ** digits;
      const lo = Math.ceil((min - EPSILON / 2) * scale) / scale;
      const hi = Math.floor((max + EPSILON / 2) * scale) / scale;
      if (lo >= hi || (valid && (target < lo - EPSILON || target > hi + EPSILON))) continue;
      return 'E' + lo.toFixed(digits) + '–E' + hi.toFixed(digits);
    }
    return 'E' + Number(min.toFixed(8)) + '–E' + Number(max.toFixed(8));
  }

  // Preserve the exact solution in high/gas. For display, round the total and
  // one component only, then give the other component the exact remainder.
  function pumpAmounts({tank, current, currentE, highE, gasE}, high) {
    const hundredths = x => Math.abs(x * 100 - Math.round(x * 100)) < EPSILON;
    const digits = hundredths(tank) && hundredths(current) ? 2 : 3;
    const scale = 10 ** digits;
    const total = Math.round((tank - current) * scale);
    const highUnits = Math.min(total, Math.round(high * scale + 1e-10));
    const gasUnits = total - highUnits;
    const ethanol = (current * currentE + (highUnits * highE + gasUnits * gasE) / scale) / tank;
    return {
      high: (highUnits / scale).toFixed(digits),
      gas: (gasUnits / scale).toFixed(digits),
      volume: tank.toFixed(digits),
      ethanol: ethanol.toFixed(1)
    };
  }

  function blend(input) {
    const {tank, current, currentE, target, highE, gasE} = input;
    if (!Number.isFinite(tank) || tank <= 0) return invalid('tank', 'Enter a tank size greater than zero.');
    if (!Number.isFinite(current) || current < 0 || current > tank) {
      return invalid('current', 'Enter the gallons left in your tank, from 0 to ' + tank + '.');
    }
    if (!volumeSupported(tank) || tank < 0.001) return invalid('tank', 'Enter gallons to at most three decimal places, starting at 0.001.');
    if (!volumeSupported(current)) return invalid('current', 'Enter the gallons left to at most three decimal places.');
    if (!percent(currentE)) return invalid('currentE', 'Enter the ethanol in your tank from 0% to 100%.');
    if (!percent(highE)) return invalid('highE', 'Enter the high-ethanol pump reading from 0% to 100%.');
    if (!percent(gasE)) return invalid('gasE', 'Enter the gasoline ethanol content from 0% to 100%.');
    if (highE <= gasE) return invalid('highE', 'The high-ethanol fuel must contain more ethanol than the gasoline.');
    if (!percent(target)) return invalid('target', 'Enter a target from 0% to 100%.');

    const fill = tank - current;
    const min = (current * currentE + fill * gasE) / tank;
    const max = (current * currentE + fill * highE) / tank;
    const range = reachable(min, max, target);
    if (target < min - EPSILON || target > max + EPSILON) {
      const message = fill === 0
        ? 'The tank is full at ' + range + '. There is no room to adjust the blend.'
        : 'A full tank can reach ' + range + '. Check your target and both pump readings.';
      return {ok: false, field: 'target', title: 'Target not reachable', min, max, range, message};
    }
    const high = Math.max(0, Math.min(fill, (tank * target - current * currentE - fill * gasE) / (highE - gasE)));
    const gas = fill - high;
    const ethanol = (current * currentE + high * highE + gas * gasE) / tank;
    return {ok: true, high, gas, ethanol, volume: tank, min, max, range, display: pumpAmounts(input, high)};
  }

  function cost({tank, target, highE, gasE, highPrice, gasPrice, mpg, loss, measuredMpg}) {
    if (!Number.isFinite(highPrice) || highPrice < 0) return invalid('highPrice', 'Enter a pump price of $0 or more per gallon.');
    if (!Number.isFinite(gasPrice) || gasPrice < 0) return invalid('gasPrice', 'Enter a gasoline price of $0 or more per gallon.');
    if (!Number.isFinite(mpg) || mpg < 0.01) return invalid('mpg', 'Enter your gasoline MPG, starting at 0.01.');
    const measured = measuredMpg != null;
    if (measured && (!Number.isFinite(measuredMpg) || measuredMpg < 0.01)) {
      return invalid('measured', 'Enter blend MPG of 0.01 or more, or clear this field for an estimate.');
    }
    if (!measured && (!Number.isFinite(loss) || loss < 0 || loss >= 100)) {
      return invalid('loss', 'Enter an MPG loss from 0% to less than 100%.');
    }

    const fill = blend({tank, current: 0, currentE: 0, target, highE, gasE});
    if (!fill.ok) {
      if (fill.range) return {...fill, message: 'From empty, these pumps can reach ' + fill.range + '. Check the target or pump readings.'};
      return fill;
    }

    const fraction = fill.high / tank;
    const blendMpg = measured ? measuredMpg : mpg * (1 - loss / 100 * fraction);
    const fillPrice = fill.high * highPrice + fill.gas * gasPrice;
    const gasFill = tank * gasPrice;
    const gasPer100 = gasPrice / mpg * 100;
    const blendPer100 = fillPrice / tank / blendMpg * 100;
    const miles = blendMpg * tank;
    if (![gasPer100, blendPer100, miles, gasFill, fillPrice].every(x => Number.isSafeInteger(Math.round(x * 100)))) {
      return invalid('mpg', 'Check the prices and MPG. This result is too large to display.');
    }
    return {...fill, blendMpg, fillPrice, gasFill, gasPer100, blendPer100, miles, measured};
  }

  const api = {blend, cost};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.FuelMath = api;
})(typeof window !== 'undefined' ? window : globalThis);
