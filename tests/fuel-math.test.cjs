const assert = require('node:assert/strict');
const {test} = require('node:test');
const {blend,cost} = require('../assets/fuel-math.js');
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8, a+' != '+b);
const base={tank:18.5,current:2,currentE:10,target:60,highE:70,gasE:10};
test('existing ethanol and both pump percentages are conserved',()=>{const r=blend(base);assert.equal(r.ok,true);near(r.high,15.416666666666666);near(r.gas,1.083333333333334);near(r.high+r.gas,16.5);near(r.ethanol,60);});
test('unreachable E85 on E70 pump shows reachable maximum',()=>{const r=blend({...base,target:85});assert.equal(r.ok,false);near(r.max,63.513513513513516);assert.equal(r.title,'Target not reachable');});
test('below reachable minimum fails without clamping a false success',()=>assert.equal(blend({...base,currentE:60,target:0}).ok,false));
test('empty tank E30 with E85/E10 uses 20/75 proportion',()=>{const r=blend({...base,current:0,target:30,highE:85});near(r.high,18.5*20/75);near(r.ethanol,30);});
test('full tank at its current target requires no fuel',()=>{const r=blend({...base,current:18.5,currentE:60});assert.equal(r.ok,true);near(r.high,0);near(r.gas,0);});
test('full tank cannot change target by adding fuel',()=>assert.equal(blend({...base,current:18.5,currentE:10}).ok,false));
test('negative, missing, out-of-range and equal/reversed pump inputs are rejected',()=>{for(const bad of [{tank:0},{current:-1},{current:20},{currentE:101},{target:-1},{highE:10},{highE:0},{gasE:NaN}])assert.equal(blend({...base,...bad}).ok,false);});
const costBase={tank:18.5,target:85,highE:85,gasE:10,highPrice:2.89,gasPrice:3.49,mpg:25,loss:25};
test('lower fill-up price can mean higher driving cost',()=>{const r=cost(costBase);near(r.gasPer100,13.96);near(r.blendPer100,2.89/18.75*100);assert.ok(r.fillPrice<r.gasFill);assert.ok(r.blendPer100>r.gasPer100);});
test('gasoline baseline incurs no ethanol MPG penalty',()=>{const r=cost({...costBase,target:10});near(r.blendMpg,25);near(r.blendPer100,r.gasPer100);});
test('partial blend MPG penalty scales with high-fuel proportion',()=>{const r=cost({...costBase,target:30});near(r.blendMpg,25*(1-.25*20/75));});
test('cost comparison rejects invalid MPG, losses, prices and unreachable target',()=>{for(const bad of [{mpg:0},{loss:100},{loss:-1},{highPrice:-1},{gasPrice:NaN},{highE:70}])assert.equal(cost({...costBase,...bad}).ok,false);});
test('zero fuel prices are valid and finite',()=>{const r=cost({...costBase,highPrice:0,gasPrice:0});assert.equal(r.ok,true);near(r.blendPer100,0);near(r.gasPer100,0);});


test('range rounds inward at the upper and lower boundaries', () => {
  const top = blend({...base, tank:14.5, current:3, highE:73});
  assert.equal(top.ok, false);
  assert.equal(top.range, 'E10.0–E59.9');
  assert.ok(top.message.includes(top.range));
  const bottom = blend({...base, tank:18.5, current:2, currentE:75, target:17});
  assert.equal(bottom.ok, false);
  assert.equal(bottom.range, 'E17.1–E70.5');
  assert.ok(bottom.message.includes(bottom.range));
});

test('very narrow ranges expand precision and full tanks have only one outcome', () => {
  const narrow = blend({...base, current:18.499});
  assert.equal(narrow.ok, false);
  assert.equal(narrow.range, 'E10.000–E10.003');
  const full = blend({...base, current:18.5, currentE:65.12});
  assert.equal(full.range, 'E65.12');
  assert.match(full.message, /full at E65.12/);
});

test('pump amounts reconcile and expected ethanol reflects the displayed quantities', () => {
  const r = blend({...base, tank:10, current:0, highE:74, target:30});
  near(r.high, 3.125);
  near(r.gas, 6.875);
  assert.deepEqual(r.display, {high:'3.13', gas:'6.87', volume:'10.00', ethanol:'30.0'});
  const third = blend({...base, current:2.111});
  near(Number(third.display.high)+Number(third.display.gas), 16.389);
  const tiny = blend({...base, tank:1, current:0, highE:74, target:30});
  assert.equal(tiny.display.ethanol, '29.8');
});

test('all seven presets reconcile across pump concentrations and tank sizes', () => {
  let valid = 0, rejected = 0;
  for (let tank = 10; tank <= 30; tank += 0.5) {
    for (const current of [0,1,2,3,5,9]) {
      for (let highE = 51; highE <= 83; highE++) {
        for (const target of [20,30,40,50,60,70,85]) {
          const r = blend({...base, tank, current, highE, target});
          const [low, high] = r.range.split('–').map(x => Number(x.slice(1)));
          assert.equal(target >= low && target <= high, r.ok);
          if (!r.ok) { rejected++; continue; }
          valid++;
          near(Number(r.display.high) + Number(r.display.gas), tank - current);
          near(r.high * highE + (r.gas + current) * 10, tank * target);
        }
      }
    }
  }
  assert.equal(valid, 33621);
  assert.equal(rejected, 23205);
});

test('invalid entries identify the field and explain how to correct it', () => {
  for (const [change,field] of [
    [{tank:0},'tank'], [{current:19},'current'], [{current:0.0001},'current'],
    [{highE:10},'highE'], [{gasE:110},'gasE'], [{target:85},'target']
  ]) {
    const r = blend({...base,...change});
    assert.equal(r.ok,false);
    assert.equal(r.field,field);
    assert.ok(r.message);
  }
  assert.equal(cost({...costBase, measuredMpg:-1}).field,'measured');
  assert.equal(cost({...costBase, highPrice:1e308}).ok,false);
});

test('measured blend MPG takes precedence over the estimated loss', () => {
  const r = cost({...costBase, measuredMpg:20, loss:NaN});
  assert.equal(r.measured,true);
  near(r.blendMpg,20);
  near(r.blendPer100,2.89 * 100 / 20);
  near(r.miles,370);
  assert.equal(cost({...costBase, measuredMpg:0}).ok,false);
});
