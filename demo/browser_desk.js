// A small version of app/main.py, app/desk.py and app/store.py that runs in the browser, for the online demo.
// There is no AI model here: the readings and drafts in recorded.js were made in advance.
// Danger words, late promises, deadlines and the list of promises are worked out here, by the same rules as in app/.
(() => {
  const DAY = 864e5, HOUR = 36e5;
  const NO_MODEL = 'this demo page has no AI model, so the agent cannot read the new message. The program found no danger word in the message, and no late promise to this customer';
  let messages = [], promises = [], offset = 0;

  const now = () => new Date(Date.now() + offset);
  const pad = n => String(n).padStart(2, '0');
  const isoDay = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const sayWhen = d => `${d.toLocaleString('en-US', { weekday: 'long' })}, ${d.getDate()} ${d.toLocaleString('en-US', { month: 'long' })} at ${pad(d.getHours())}:${pad(d.getMinutes())}`;

  function due(action) {   // guard.due
    const d = new Date(now().getTime() + RECORDED.actions[action].hours * HOUR);
    if (d.getMinutes() || d.getSeconds() || d.getMilliseconds()) d.setHours(d.getHours() + 1, 0, 0, 0);
    if (d.getHours() > 17) { d.setDate(d.getDate() + 1); d.setHours(9); }
    if (d.getHours() < 9) d.setHours(9);
    return d;
  }

  const promiseLine = (action, o) => RECORDED.actions[action].does
    .replace('{item}', o.item || 'order').replace('{price}', o.price || '');

  function order(o) {   // "2 days ago" becomes a date
    const out = { ...o };
    for (const k of ['delivered_on', 'shipped_on']) if (k in out) out[k] = isoDay(new Date(now() - out[k] * DAY));
    return out;
  }

  function add(m) {
    m.id = messages.length + 1;
    messages.push(m);
    return m;
  }

  function addRecorded(r) {
    const reading = r.reading && { ...r.reading };
    let draft = r.draft;
    if (reading) {
      const d = due(reading.action);
      reading.due_at = d.toISOString();
      draft = draft.replace(/by \w+, \d+ \w+ at \d\d:\d\d/, `by ${sayWhen(d)}`);
    }
    return add({ ...r, order: order(r.order), reading, draft, steps: r.steps.map(([who, detail]) => ({ who, detail })) });
  }

  const withState = p => ({ ...p, state: p.kept ? 'kept' : new Date(p.due_at) < now() ? 'late' : 'open' });

  function incoming({ customer, text }) {   // desk.process, up to the point where the model would read
    const known = RECORDED.tests.find(t => t.text === text);
    if (known) return addRecorded(known);
    const before = [...messages].reverse().find(m => m.customer === customer);
    const words = new Set(text.toLowerCase().match(/[a-z]+/g) || []);
    const word = RECORDED.danger.find(w => words.has(w));
    const late = promises.map(withState).find(p => p.customer === customer && p.state === 'late');
    const reason = word ? `the customer wrote '${word}', so someone may be in danger`
      : late ? `we broke a promise to ${customer}. We wrote: "${late.promise}" The ${late.team} team had until ${sayWhen(new Date(late.due_at))}, and nobody marked it as done`
      : NO_MODEL;
    return add({ customer, text, order: before ? before.order : {}, reading: null, status: 'person', draft: '', reason,
      steps: [{ who: 'Customer', detail: `${customer} wrote to the shop.` },
        { who: 'Guard', detail: `A person must write this reply. Reason: ${reason}` }] });
  }

  function approve(m, text) {   // desk.approve
    const action = m.status === 'waiting' && m.reading.action, who = 'Dana, support team';
    const edited = m.draft && text.trim() !== m.draft.trim() ? ' after editing it' : '';
    Object.assign(m, { status: 'sent', sent: text, sent_by: who });
    m.steps.push({ who, detail: `Approved the reply${edited}.` });
    if (action && RECORDED.actions[action].hours) {
      const { team } = RECORDED.actions[action];
      promises.push({ id: promises.length + 1, customer: m.customer, promise: promiseLine(action, m.order), team, due_at: m.reading.due_at });
      m.steps.push({ who: 'Desk', detail: `Saved the promise. The ${team} team has until ${sayWhen(new Date(m.reading.due_at))}.` });
    }
    return m;
  }

  function load() {
    messages = []; promises = []; offset = 0;
    RECORDED.inbox.forEach(addRecorded);
    return { ok: true };
  }

  const find = id => messages.find(m => m.id === +id);
  const routes = [
    [/^\/api\/state$/, () => ({ shop: RECORDED.shop, model: 'Qwen3.5-4B, with answers prepared in advance', now: now().toISOString(),
      clock_moved: offset > 0, messages: [...messages].reverse(),
      promises: promises.map(withState).sort((a, b) => a.due_at < b.due_at ? -1 : 1) })],
    [/^\/api\/messages$/, body => incoming(body)],
    [/^\/api\/messages\/(\d+)$/, (_, id) => find(id)],
    [/^\/api\/messages\/(\d+)\/approve$/, (body, id) => approve(find(id), body.text)],
    [/^\/api\/promises\/(\d+)\/keep$/, (_, id) => { promises.find(p => p.id === +id).kept = true; return { ok: true }; }],
    [/^\/api\/demo\/load$/, load],
    [/^\/api\/demo\/clock\/(\d+)$/, (_, h) => { offset += h * HOUR; return { ok: true }; }],
  ];

  // The results file of our second test, in the form that addRecorded expects.
  const RECORDED_ON = new Date('2026-12-30T00:00:00Z');
  function fromTest(x) {
    const o = { ...x.order }, steps = x.steps.map(s => [s.slice(0, s.indexOf(': ')), s.slice(s.indexOf(': ') + 2)]);
    for (const k of ['delivered_on', 'shipped_on']) if (k in o) o[k] = Math.round((RECORDED_ON - new Date(o[k] + 'T00:00:00Z')) / DAY);
    const chosen = steps.filter(([who]) => who === 'Model').map(([, d]) => /chose the action '(\w+)'/.exec(d)).filter(Boolean).pop();
    return { customer: `Customer ${x.n}`, text: x.text, order: o, status: x.desk_reason ? 'person' : 'waiting',
      reading: x.desk_reason ? null : { action: chosen[1] }, draft: x.desk_draft || '', reason: x.desk_reason, steps };
  }
  const results = fetch('../eval/results_fresh_1_12.json').then(r => r.json());

  // desk.js asks for /api/...; answer it here. Nothing is sent to a server.
  window.fetch = async (path, opts = {}) => {
    for (const [re, run] of routes) {
      const hit = re.exec(path);
      if (hit) return new Response(JSON.stringify(run(opts.body ? JSON.parse(opts.body) : null, ...hit.slice(1))));
    }
    return new Response('{"detail":"not found"}', { status: 404 });
  };

  load();
  document.addEventListener('DOMContentLoaded', () => {
    const pick = document.getElementById('pick'), who = document.getElementById('who'), txt = document.getElementById('txt');
    results.then(all => {
      RECORDED.tests = all.map(fromTest);
      RECORDED.tests.forEach((t, i) => pick.add(new Option(t.text, i)));
    });
    pick.onchange = () => {
      const t = RECORDED.tests[pick.value];
      who.value = t ? t.customer : ''; txt.value = t ? t.text : '';
    };
    const toDetail = () => {   // on a phone the reply is below the list, so go to it
      if (matchMedia('(max-width:1000px)').matches) setTimeout(() => document.getElementById('detail').scrollIntoView({ behavior: 'smooth' }), 150);
    };
    document.getElementById('list').addEventListener('click', e => e.target.closest('[data-id]') && toDetail());
    document.getElementById('add').addEventListener('click', () => {
      if (who.value.trim() && txt.value.trim()) toDetail();
      pick.value = '';
    });
  });
})();
