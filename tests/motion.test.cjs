const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const load = name => fs.readFileSync(path.join(__dirname, "../trade_intel", name), "utf8");

function harness(reduced = false) {
  let observe, frame;
  const listeners = {};
  const events = {addEventListener(k,cb){listeners[k]=cb;}, removeEventListener(k){delete listeners[k];}};
  const context = vm.createContext({
    window: events, document: events, matchMedia: () => ({...events, matches:reduced}),
    requestAnimationFrame: cb => {frame = cb; return 1;},
    cancelAnimationFrame: () => {frame = null;},
    IntersectionObserver: class {
      constructor(cb) {observe = cb;}
      observe() {} unobserve() {} disconnect() {}
    }
  });
  const motion = vm.runInContext(load("viewport.js") + "\nviewportMotion", context);
  const el = {dataset:{}, isConnected:true, matches: () => false};
  const values = [];
  let mounts = 0;
  const controller = motion(() => p => values.push(p), 100, () => mounts++);
  controller.add(el);
  return {
    el, values, controller, listeners, mounts: () => mounts,
    see(height) {
      observe([{target:el, boundingClientRect:{height:100}, intersectionRect:{height,width:100},
        rootBounds:{height:600}, isIntersecting:height > 0}]);
    },
    step(now) {const next = frame; frame = null; next?.(now);}
  };
}

test("first visible pixel mounts a plot and invisible time does not advance it", () => {
  const h = harness();
  h.controller.setSpeed(1);
  h.see(0); h.step(100);
  assert.equal(h.mounts(), 0);
  h.see(1); h.step(200);
  assert.equal(h.mounts(), 1);
  h.see(20); h.step(250);
  assert.equal(h.values.at(-1), 0.5);
  h.see(0); h.step(5000);
  assert.equal(h.el.dataset.bpState, "paused");
  h.see(80); h.step(8000);
  assert.equal(h.values.at(-1), 0.5);
  h.step(8050);
  assert.equal(h.values.at(-1), 1);
  assert.equal(h.el.dataset.bpState, "done");
  h.see(0); h.see(100); h.step(9000);
  assert.equal(h.mounts(), 1);
});

test("default 0.7x speed, cleanup and reduced motion", () => {
  const h = harness();

  h.see(50); h.step(0); h.step(50); h.step(100);
  assert.ok(Math.abs(h.values.at(-1) - 0.784) < 1e-8);
  h.controller.dispose();
  assert.equal(h.values.at(-1), 1);
  const r = harness(true);
  assert.equal(r.mounts(), 1);
  assert.equal(r.el.dataset.bpState, "done");
  assert.deepEqual(r.values, []);
});

test("counters, bars, curve and points use the same progress and restore exact text", () => {
  const element = () => ({
    style: {setProperty(){}, removeProperty(){}}, dataset:{}, classList:{add(){},remove(){}},
    append(){}, remove(){}, setAttribute(k,v){this[k]=v;}, hasAttribute(){return false;},
    replaceChildren(child){this.child=child;}
  });
  const counts = ["-$1,234.50B","8/10","ASEAN-10","699"].map(count => ({...element(),dataset:{count}}));
  counts[3].hasAttribute = k => k === "data-identifier";
  const bar=element(), dot=element(), chart=element(), area=element(), line=element();
  chart.dataset.chartH = 200;
  chart.querySelector = () => dot;
  line.dataset = {pts:'[null,{"x":100,"y":20}]',flatPts:'[null,{"x":100,"y":80}]',
    curve:"primary",real:"M100 20"};
  const panel = {...element(),
    querySelector: s => s === ".bp-chart-wrap" ? chart : s === "[data-area]" ? area : element(),
    querySelectorAll: s => s === "[data-count]" ? counts : s === "[data-curve]" ? [line] : [bar]
  };
  const prepare = vm.runInNewContext(load("panel_motion.js") + "\npreparePanel", {
    preferredSpeed:()=>0.7, svgEl:element, document:{createElement:element}, viewportMotion(){}, mountPlot(){},
    buildSmoothPath: points => "M100 " + points[1].y
  });
  const paint = prepare(panel);
  paint(0.5);
  assert.equal(counts[0].child.textContent, "-$617.25B");
  assert.equal(counts[1].child.textContent, "4/10");
  assert.equal(counts[2].child, undefined);
  assert.equal(counts[3].child, undefined);
  assert.equal(bar.style.transform, "scaleY(0.5)");
  assert.equal(dot.style.top, "25.000%");
  assert.equal(line.d, "M100 50");
  assert.equal(area.d, line.d);
  paint(1);
  assert.equal(counts[0].textContent, counts[0].dataset.count);
  assert.equal(line.d, line.dataset.real);
  assert.equal(bar.style.transform, "");
});

test("printing or changing motion preference never mounts an active chart twice", () => {
  for (const event of ["beforeprint", "change", "focusin"]) {
    const h = harness();
    h.see(50); h.step(0); h.step(40);
    if (event === "focusin") h.el.matches = () => true;
    h.listeners[event]();
    assert.equal(h.mounts(), 1);
    assert.equal(h.el.dataset.bpState, "done");
    assert.equal(h.values.at(-1), 1);
    h.controller.dispose();
    assert.equal(h.listeners[event], undefined);
  }
});

test("a speed change continues the current animation without restarting", () => {
  const h = harness();
  h.see(10); h.step(0); h.step(50);
  const partial = h.values.at(-1);
  h.controller.setSpeed(1); h.step(100);
  assert.ok(h.values.at(-1) > partial && h.values.at(-1) < 1);
  h.step(115);
  assert.equal(h.values.at(-1), 1);
  assert.equal(h.mounts(), 1);
});
