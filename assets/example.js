/* The static E30 example and link remain usable if scripting is off. */
(() => {
  'use strict';
  const group = document.querySelector('.example-choices');
  if (!group || !window.FuelMath) return;

  const link = document.getElementById('open-example');
  const options = group.querySelectorAll('button');
  options.forEach(button => button.addEventListener('click', () => {
    const target = Number(button.dataset.example);
    const data = {tank: 12, current: 0, currentE: 0, target, highE: 70, gasE: 10};
    const result = window.FuelMath.blend(data);
    if (!result.ok) return;
    options.forEach(option => option.setAttribute('aria-pressed', String(option === button)));
    document.querySelector('.mix-track span').style.width = (result.high / data.tank * 100) + '%';
    document.getElementById('high-amount').textContent = result.high + ' gal';
    document.getElementById('gas-amount').textContent = result.gas + ' gal';
    document.getElementById('target-note').textContent = 'Together, these make 12 gallons of E' + target + '.';
    link.setAttribute('href', '/e85-calculator.html?' + new URLSearchParams(data));
  }));
  group.hidden = false;
})();
