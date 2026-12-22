/* Run with node --test tests/*.test.cjs. This fixture exercises site.js against
   the real field IDs and default values without a browser or a DOM package. */
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {runInNewContext} = require('node:vm');
const FuelMath = require('../assets/fuel-math.js');
const read = file => readFileSync(join(__dirname, '..', file), 'utf8');
const ui = read('assets/site.js');

function page(file, query = '') {
  const elements = new Map();
  const presets = [];
  const get = id => elements.get(id);
  const document = {
    getElementById: get, body: {classList: {toggle() {}}}, addEventListener() {},
    querySelectorAll: selector => selector === '[data-target]' ? presets : []
  };
  for (const [tag] of read(file).matchAll(/<[a-z][^>]*>/gi)) {
    const attrs = Object.fromEntries(Array.from(tag.matchAll(/ ([\w-]+)="([^"]*)"/g), m => [m[1], m[2]]));
    if (!attrs.id && !attrs['data-target']) continue;
    const events = {};
    const node = {
      attrs, value: attrs.value || '', hidden: /\shidden\b/.test(tag), dataset: {target: attrs['data-target']},
      addEventListener(name, handler) { events[name] = handler; },
      dispatch(name) { events[name]({preventDefault() {}}); },
      classList: {toggle() {}}, querySelectorAll() { return []; },
      setAttribute(key, value) { attrs[key] = value; },
      focus() { document.activeElement = node; }
    };
    if (attrs.id) elements.set(attrs.id, node);
    if (attrs['data-target']) presets.push(node);
  }
  const window = {
    location: new URL(file + query, 'https://85blends.app/'),
    history: {replaceState(state, title, url) { window.location = url; }},
    matchMedia: () => ({addEventListener() {}})
  };
  runInNewContext(ui, {document, window, FuelMath, URL, URLSearchParams, setTimeout: f => f()});
  const form = get('blend-form') || get('cost-form');
  function change(values) {
    for (const [id, value] of Object.entries(values)) get(id).value = String(value);
    form.dispatch('input');
  }
  function reset() {
    for (const node of elements.values()) node.value = node.attrs.value || '';
    form.dispatch('reset');
  }
  return {change, reset, get, form, presets, document, window};
}

test('a teaching example carries the chosen tank, target and pumps into cost comparison', () => {
  const blend = page('e85-calculator.html', '?tank=12&current=0&currentE=0&target=30&highE=70&gasE=10');
  assert.equal(blend.get('blend-state').textContent, 'Example only');
  assert.equal(blend.get('currentE').disabled, true);
  assert.equal(blend.get('e85Gallons').textContent, '4.00 gal');
  assert.equal(blend.get('gasGallons').textContent, '8.00 gal');
  blend.change({currentGallons: 1, currentE: 10, e85E: 74, gasE: 5});
  const link = new URL(blend.get('compare-blend').attrs.href, blend.window.location);
  assert.equal(link.hash, '#blend-calculator');
  assert.deepEqual(Object.fromEntries(link.searchParams), {tank: '12', target: '30', highE: '74', gasE: '5'});
  const cost = page('index.html', link.search + link.hash);
  assert.match(cost.get('cost-basis').textContent, /Empty 12 gal tank, filled to E30 with E74 and E5/);
  assert.match(cost.get('cost-state').textContent, /example prices/);
  cost.reset();
  assert.equal(cost.window.location.search, '');
  assert.equal(cost.window.location.hash, '#blend-calculator');
  assert.equal(cost.get('cost-target').value, '60');
  assert.equal(cost.get('cost-options').open, false);
});

test('an invalid preset hides stale results and focuses the field on submit', () => {
  const blend = page('e85-calculator.html', '?target=30');
  const preset = blend.presets.find(node => node.dataset.target === '85');
  preset.dispatch('click');
  blend.form.dispatch('submit');
  const target = blend.get('targetE');
  assert.equal(preset.attrs['aria-pressed'], 'true');
  assert.equal(blend.document.activeElement, target);
  assert.equal(target.attrs['aria-invalid'], 'true');
  assert.ok(target.attrs['aria-describedby'].includes('targetE-error'));
  assert.equal(blend.get('targetE-error').hidden, false);
  assert.equal(blend.get('blend-metrics').hidden, true);
  assert.equal(blend.get('compare-blend').hidden, true);
  blend.reset();
  assert.equal(target.attrs['aria-invalid'], 'false');
  assert.equal(blend.get('blend-state').textContent, 'Example only');
  assert.equal(blend.get('blend-metrics').hidden, false);
  assert.equal(blend.get('compare-blend').hidden, false);
  assert.equal(blend.window.location.search, '');
});

test('a target requiring residual fuel cannot be sent to an empty-tank comparison', () => {
  const blend = page('e85-calculator.html');
  blend.change({currentGallons: 16, currentE: 85, targetE: 80, e85E: 70});
  assert.equal(blend.get('blend-metrics').hidden, false);
  assert.equal(blend.get('compare-blend').hidden, true);
  assert.match(blend.get('compare-hint').textContent, /requires the fuel already in your tank/);
});

test('ties use displayed cents and measured MPG replaces the estimated loss', () => {
  const cost = page('index.html');
  cost.change({'cost-target': 10});
  assert.equal(cost.get('cost-outcome').textContent, 'Same cost per 100 miles.');
  assert.match(cost.get('cost-detail').textContent, /^Both fills cost \$64\.57\./);
  cost.change({'cost-target': 70, 'cost-highPrice': 3.49001, 'cost-measured': 25});
  assert.equal(cost.get('cost-outcome').textContent, 'Same cost per 100 miles.');
  assert.match(cost.get('cost-detail').textContent, /Both fills cost.*Measured blend MPG 25/);
  assert.equal(cost.get('cost-loss').disabled, true);
  cost.change({'cost-measured': ''});
  assert.equal(cost.get('cost-loss').disabled, false);
  assert.match(cost.get('cost-outcome').textContent, /more per 100 miles/);
});

test('invalid cost input opens the relevant settings and repeated link fields are ignored', () => {
  const cost = page('index.html', '?tank=12&target=30&target=50&highE=70&gasE=10');
  assert.equal(cost.get('cost-tank').value, '18.5');
  cost.change({'cost-target': 85});
  cost.form.dispatch('submit');
  assert.equal(cost.get('cost-options').open, true);
  assert.equal(cost.get('cost-metrics').hidden, true);
  assert.equal(cost.document.activeElement, cost.get('cost-target'));
});
