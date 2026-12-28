// Small stand-in for the Claude dashboard runtime, so dashboards made in Claude run on a plain page.
// A page names its data files in <div data-datasets='{"id":"/data/x.json"}'> and loads this after d3.
window.dash = (() => {
  const sets = {}, calcs = {}, draws = {};
  let done = {};
  const data = (id) => {
    if (calcs[id]) {
      if (done[id]) return done[id];
      const { inputs, fn } = calcs[id], got = inputs.map(data);
      const wait = got.find((g) => g.status !== 'ok');
      return wait ? { status: wait.status, data: null } : (done[id] = { status: 'ok', data: fn(...got.map((g) => g.data)) });
    }
    return sets[id] || { status: 'loading', data: [] };
  };
  const run = (name) => document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => draws[name] && draws[name](el));
  const all = () => { done = {}; Object.keys(draws).forEach(run); };
  addEventListener('DOMContentLoaded', () => {
    const el = document.querySelector('[data-datasets]');
    Promise.all(Object.entries(JSON.parse(el.dataset.datasets)).map(async ([id, url]) => {
      try {
        const r = await fetch(url);
        if (!r.ok) throw new Error(r.status);
        sets[id] = { status: 'ok', data: await r.json() };
      } catch (e) { sets[id] = { status: 'error', data: [] }; }
    })).then(() => (document.fonts ? document.fonts.ready : 0)).then(all);
    let w = innerWidth, t;
    addEventListener('resize', () => { if (innerWidth !== w) { w = innerWidth; clearTimeout(t); t = setTimeout(all, 120); } });
  });
  return {
    colors: ['var(--c1)', 'var(--c2)', 'var(--c3)'],
    data,
    calc: (id, def) => { calcs[id] = def; },
    draw: (name, fn) => { if (fn) draws[name] = fn; run(name); },
  };
})();
