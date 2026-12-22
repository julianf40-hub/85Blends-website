/* Shared navigation, blend planner and driving-cost comparison. */
(function () {
  'use strict';

  const $ = id => document.getElementById(id);
  const text = (id, value) => {
    const node = $(id);
    if (node.textContent !== value) node.textContent = value;
  };
  const number = id => $(id).value.trim() === '' ? NaN : Number($(id).value);
  const menu = $('mobile-navigation');
  const toggle = $('menu-toggle');

  function setMenu(open) {
    menu.hidden = !open;
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    document.body.classList.toggle('menu-open', open);
  }

  toggle.addEventListener('click', () => setMenu(menu.hidden));
  menu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setMenu(false)));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !menu.hidden) {
      setMenu(false);
      toggle.focus();
    }
  });
  window.matchMedia('(min-width:1101px)').addEventListener('change', event => {
    if (event.matches) setMenu(false);
  });

  // Share only explicit numeric inputs. No persistent state or automatic carryover.
  const shared = ['tank', 'target', 'highE', 'gasE'];
  function importPlan(fields, forCost) {
    if (!window.location?.search) return false;
    const params = new URLSearchParams(window.location.search);
    const keys = Object.keys(fields).filter(key => params.has(key));
    if (!keys.length || (forCost && !shared.every(key => params.has(key)))) return false;
    const updates = [];
    for (const key of keys) {
      const raw = params.get(key);
      if (!/^\d+(?:\.\d+)?$/.test(raw) || params.getAll(key).length !== 1) return false;
      const value = Number(raw);
      if (!Number.isFinite(value) || (key === 'tank' && value <= 0)) return false;
      if (key !== 'tank' && key !== 'current' && value > 100) return false;
      updates.push([fields[key], raw]);
    }
    for (const [id, raw] of updates) $(id).value = raw;
    return true;
  }

  function fieldFeedback(ids, result) {
    const invalid = result.ok ? null : ids[result.field];
    for (const id of Object.values(ids)) {
      $(id).setAttribute('aria-invalid', String(invalid === id));
      $(id + '-error').hidden = invalid !== id;
      text(id + '-error', invalid === id ? result.message : '');
    }
    return invalid;
  }

  function resetLink() {
    // A refresh after Reset should not restore a scenario from the incoming link.
    if (!window.location?.search || !window.history?.replaceState) return;
    const url = new URL(window.location.href);
    for (const key of [...shared, 'current', 'currentE']) url.searchParams.delete(key);
    try {
      window.history.replaceState(window.history.state, '', url);
    } catch {
      // Offline previews may disallow URL changes. Keep the reset usable.
    }
  }

  const blendForm = $('blend-form');
  if (blendForm) {
    const fields = {tank: 'tank', current: 'currentGallons', currentE: 'currentE', target: 'targetE', highE: 'e85E', gasE: 'gasE'};
    const presets = document.querySelectorAll('[data-target]');
    const result = $('blend-result');
    const compare = $('compare-blend');
    let example = true;
    importPlan(fields, false);

    function calculate(focus = false) {
      const data = Object.fromEntries(Object.entries(fields).map(([key, id]) => [key, number(id)]));
      $('currentE').disabled = data.current === 0;
      if (data.current === 0) data.currentE = 0;
      const plan = FuelMath.blend(data);
      const invalid = fieldFeedback(fields, plan);
      const emptyTankPossible = data.target >= data.gasE && data.target <= data.highE;

      result.classList.toggle('error', !plan.ok);
      $('blend-metrics').hidden = !plan.ok;
      compare.hidden = !plan.ok || !emptyTankPossible;
      $('compare-hint').hidden = !plan.ok;
      text('blend-example', example ? 'Example only. Replace the sample values with your own.' : 'Check every value, including the prefilled pump readings.');
      text('blend-state', example ? 'Example only' : 'Full-tank estimate');
      text('blend-result-title', plan.ok ? (data.current === data.tank ? 'Tank already full' : 'What to add') : plan.title);
      text('reachable', plan.range ? 'Full-tank range ' + plan.range : '');
      presets.forEach(button => button.setAttribute('aria-pressed', String(Number(button.dataset.target) === data.target)));

      if (plan.ok) {
        const {high, gas, volume, ethanol} = plan.display;
        const share = plan.high + plan.gas > 0 ? plan.high / (plan.high + plan.gas) : 0;
        $('mix-bar').hidden = data.current === data.tank;
        $('high-share').setAttribute('style', 'width:' + (share * 100) + '%');
        text('added-high', 'E' + data.highE + ' pump fuel');
        text('added-gas', 'E' + data.gasE + ' gasoline');
        text('e85Gallons', high + ' gal');
        text('gasGallons', gas + ' gal');
        text('finalGallons', volume + ' gal');
        text('finalE', 'E' + ethanol);
        text('resultNote', example
          ? 'These amounts use example inputs. Confirm your tank, target and both pump readings first.'
          : 'Estimate based on rounded amounts. Check your vehicle limits and verify both pump readings.');
        if (emptyTankPossible) {
          const query = shared.map(key => key + '=' + encodeURIComponent(data[key])).join('&');
          compare.setAttribute('href', '/?' + query + '#blend-calculator');
          text('compare-hint', 'Compare this tank, target and pump pair starting from empty.');
        } else {
          text('compare-hint', 'Cost comparison starts from empty. This target requires the fuel already in your tank.');
        }
      } else {
        text('resultNote', plan.message);
      }
      if (focus) (invalid ? $(invalid) : result).focus();
    }

    function update() {
      example = false;
      calculate();
    }

    blendForm.addEventListener('submit', event => {
      event.preventDefault();
      calculate(true);
    });
    blendForm.addEventListener('input', update);
    blendForm.addEventListener('reset', () => setTimeout(() => {
      example = true;
      resetLink();
      calculate();
    }, 0));
    presets.forEach(button => button.addEventListener('click', () => {
      $('targetE').value = button.dataset.target;
      update();
    }));
    calculate();
  }

  const costForm = $('cost-form');
  if (costForm) {
    const fields = {
      tank: 'cost-tank', target: 'cost-target', highE: 'cost-highE', gasE: 'cost-gasE',
      highPrice: 'cost-highPrice', gasPrice: 'cost-gasPrice', mpg: 'cost-mpg',
      measured: 'cost-measured', loss: 'cost-loss'
    };
    const options = $('cost-options');
    const result = $('cost-result');
    const imported = importPlan(Object.fromEntries(shared.map(key => [key, fields[key]])), true);
    const cents = dollars => Math.round((dollars + Number.EPSILON * dollars) * 100);
    const money = value => '$' + (value / 100).toFixed(2);
    const sample = 'Example prices and mileage. Enter your own values below.';
    if (imported) {
      text('cost-state', 'Tank size, target and pump readings carried over. Replace the example prices and MPG below.');
    }

    function calculateCost(focus = false) {
      const data = Object.fromEntries(Object.entries(fields).map(([key, id]) => [key, number(id)]));
      const measured = $('cost-measured');
      const hasOverride = measured.value.trim() !== '' || measured.validity?.badInput;
      $('cost-loss').disabled = Boolean(hasOverride);
      if (hasOverride) data.measuredMpg = data.measured;
      const plan = FuelMath.cost(data);
      const invalid = fieldFeedback(fields, plan);
      result.classList.toggle('error', !plan.ok);
      $('cost-metrics').hidden = !plan.ok;
      $('cost-detail').hidden = !plan.ok;
      $('cost-outcome').className = 'cost-outcome';
      if (!plan.ok) {
        text('cost-basis', plan.title);
        text('cost-outcome', plan.message);
        if (shared.includes(plan.field) || plan.field === 'loss') options.open = true;
      } else {
        const basis = plan.measured
          ? 'Measured blend MPG replaces the estimate.'
          : 'Assumes ' + data.loss + '% MPG loss on E' + data.highE + ', scaled to your mix.';
        text('cost-basis', 'Empty ' + data.tank + ' gal tank, filled to E' + data.target + ' with E' + data.highE + ' and E' + data.gasE + '. ' + basis);
        text('cost-label', 'E' + data.target + ' blend');
        // Compare the amounts on screen. Independent delta rounding can otherwise
        // show savings even when both displayed prices are exactly the same.
        const gas = cents(plan.gasPer100), blend = cents(plan.blendPer100);
        const gasFill = cents(plan.gasFill), blendFill = cents(plan.fillPrice);
        const driveDelta = blend - gas, fillDelta = blendFill - gasFill;
        text('gas-per100', money(gas));
        text('blend-per100', money(blend));
        text('cost-outcome', driveDelta === 0 ? 'Same cost per 100 miles.' :
          'Blend costs ' + money(Math.abs(driveDelta)) + (driveDelta > 0 ? ' more' : ' less') + ' per 100 miles.');
        const fill = fillDelta === 0
          ? 'Both fills cost ' + money(gasFill) + '.'
          : 'Full tank · ' + money(blendFill) + ' blend vs ' + money(gasFill) + ' gasoline (' +
            money(Math.abs(fillDelta)) + (fillDelta > 0 ? ' more' : ' less') + ' for the blend).';
        text('cost-detail', fill + ' ' + (plan.measured ? 'Measured' : 'Estimated') + ' blend MPG ' +
          Number(plan.blendMpg.toFixed(2)) + ' · about ' + Math.round(plan.miles) + ' miles per tank.');
      }
      if (focus) (invalid ? $(invalid) : result).focus();
    }

    costForm.addEventListener('input', () => {
      text('cost-state', 'Check the prices, mileage and blend assumptions for your drive.');
      calculateCost();
    });
    costForm.addEventListener('submit', event => {
      event.preventDefault();
      calculateCost(true);
    });
    costForm.addEventListener('reset', () => setTimeout(() => {
      options.open = false;
      text('cost-state', sample);
      resetLink();
      calculateCost();
    }, 0));
    calculateCost();
  }
})();
