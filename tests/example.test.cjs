const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {runInNewContext} = require('node:vm');
const FuelMath = require('../assets/fuel-math.js');
const source = name => readFileSync(join(__dirname, '..', name), 'utf8');

test('both lessons link to the same sample and preserve their no-script fallback', () => {
  const example = name => source(name).match(/<div class="blend-demo">[\s\S]*?id="open-example"[^>]*>[^<]*<\/a>/)[0];
  const home = example('index.html');
  assert.equal(example('features.html'), home);
  assert.match(home, /4 gal/);
  assert.match(home, /8 gal/);
  assert.match(home, /current=0&amp;currentE=0&amp;target=30&amp;highE=70&amp;gasE=10/);
  for (const page of ['features.html','index.html']) {
    const html = source(page);
    assert(!html.includes('mobile-download'));
    assert(!html.includes('pump-screen.webp'));
    assert(html.indexOf('fuel-math.js') >= 0 && html.indexOf('fuel-math.js') < html.indexOf('example.js'));
  }
});

test('every lesson button updates both amounts, the accessible selection and the full calculator URL', () => {
  const buttons = [...source('index.html').matchAll(/data-example="(\d+)"/g)].map(m => ({
    dataset:{example:m[1]},
    addEventListener(key,fn) {this[key] = fn;},
    setAttribute(key,value) {this[key] = value;}
  }));
  assert.deepEqual(buttons.map(b=>b.dataset.example),['20','30','40','50']);
  const group = {hidden:true,querySelectorAll:()=>buttons};
  const bar = {style:{}};
  const nodes = {'open-example':{setAttribute(k,v){this[k]=v;}},'high-amount':{},'gas-amount':{},'target-note':{}};
  const document = {
    querySelector:sel=>({'.example-choices':group,'.mix-track span':bar})[sel],
    getElementById:id=>nodes[id]
  };
  runInNewContext(source('assets/example.js'),{document,window:{FuelMath},URLSearchParams});
  assert(!group.hidden);
  for(const [i,button] of buttons.entries()) {
    button.click();
    const high = (i+1)*2, target = Number(button.dataset.example);
    assert.equal(nodes['high-amount'].textContent,high+' gal');
    assert.equal(nodes['gas-amount'].textContent,(12-high)+' gal');
    assert.equal(nodes['target-note'].textContent,'Together, these make 12 gallons of E'+target+'.');
    assert.equal(button['aria-pressed'],'true');
    assert.equal(buttons.filter(b=>b['aria-pressed']==='true').length,1);
    assert.equal(nodes['open-example'].href,'/e85-calculator.html?tank=12&current=0&currentE=0&target='+target+'&highE=70&gasE=10');
  }
});
