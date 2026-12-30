const $ = s => document.querySelector(s);
const ENT = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ENT[c]);
const MSG = { new: 'The agent will read it next', reading: 'The agent is reading it', waiting: 'Waiting for your approval',
  person: 'A person must reply', sent: 'Reply approved' };
const PROMISE = { open: 'Not done yet', late: 'Late', kept: 'Done' };
const NOTHING = 'Nothing yet. When you approve a reply that promises something, the promise appears here with its team and its deadline.';
let sel = null, S = {}, shown = '';

const day = s => new Date(s).toLocaleString('en-US',
  { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });

async function api(path, body) {
  const post = body !== undefined;
  const r = await fetch(path, { method: post ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json' },
    body: post ? JSON.stringify(body) : undefined });
  if (!r.ok) throw Error((await r.json()).detail);
  return r.json();
}

async function refresh() {
  S = await api('/api/state');
  $('#sub').textContent = `The service agent of ${S.shop}, a made-up shop. It drafts replies, and it may promise only what the shop allows. AI model: ${S.model}`;
  $('#clockbar').hidden = !S.clock_moved;
  $('#clockbar').textContent = `Demo clock: the desk now works as if it is ${day(S.now)}.`;
  $('#list').innerHTML = S.messages.map(m => `<button class="item ${m.id === sel ? 'sel' : ''}" data-id="${m.id}">
    <b>${esc(m.customer)}</b><div class="t">${esc(m.text)}</div><span class="tag ${m.status}">${MSG[m.status]}</span></button>`).join('')
    || '<p class="small">No messages yet. Load the sample inbox to start.</p>';
  $('#promises').innerHTML = S.promises.map(p => `<div class="card"><b>We wrote to ${esc(p.customer)}:</b>
    <div>"${esc(p.promise)}"</div><div class="small">The ${esc(p.team)} team has until <b>${day(p.due_at)}</b></div>
    <span class="tag ${p.state}">${PROMISE[p.state]}</span>
    ${p.state === 'kept' ? '' : `<div class="row"><button data-keep="${p.id}">Mark as done</button></div>`}</div>`).join('')
    || `<p class="small">${NOTHING}</p>`;
  await show();
  if (S.messages.some(m => m.status === 'new' || m.status === 'reading')) setTimeout(refresh, 1500);
}

function highlighted(m) {
  const q = m.reading && m.reading.quote;
  const at = q ? m.text.toLowerCase().indexOf(q.toLowerCase()) : -1;
  if (at < 0) return esc(m.text);
  return `${esc(m.text.slice(0, at))}<mark>${esc(m.text.slice(at, at + q.length))}</mark>${esc(m.text.slice(at + q.length))}`;
}

function orderLine(o) {
  if (!o.item) return 'No order on record';
  const when = o.delivered_on ? ` on ${o.delivered_on}` : o.shipped_on ? ` on ${o.shipped_on}` : '';
  return esc(`Order ${o.order}: ${o.item}, $${o.price}, ${o.status}${when}`);
}

async function show() {
  if (!sel) {
    $('#detail').innerHTML = '<div class="card small">Choose a message on the left. You will see what the agent understood, and the reply that waits for you.</div>';
    shown = '';
    return;
  }
  const m = await api(`/api/messages/${sel}`);
  const key = `${sel}|${m.status}|${m.steps.length}`;
  if (key === shown) return;   // do not redraw while a person is typing
  shown = key;
  const can = m.status === 'waiting' || m.status === 'person';
  const parts = [`<div class="card"><h3>${esc(m.customer)} writes to the shop</h3><div class="msg">${highlighted(m)}</div>
    <p class="small order">${orderLine(m.order)}</p></div>`];
  if (m.reason) parts.push(`<div class="card warn"><b>A person must reply to ${esc(m.customer)}</b>
    <div>${esc(m.reason[0].toUpperCase() + m.reason.slice(1))}.</div></div>`);
  if (can) parts.push(`<div class="card"><h3>${m.status === 'waiting'
    ? 'The agent drafted this reply. Nothing is sent until you approve it.'
    : 'Write the reply yourself. The agent did not draft one.'}</h3>
    <textarea id="msg" aria-label="Reply">${esc(m.draft)}</textarea>
    <div class="row"><button class="main" id="ok">Approve this reply</button></div></div>`);
  if (m.sent) parts.push(`<div class="card"><h3>${esc(m.sent_by)}, approved this reply to ${esc(m.customer)}</h3>
    <div class="reply">${esc(m.sent)}</div></div>`);
  parts.push(`<div class="card"><h3>What happened to this message, step by step</h3>
    <ol>${m.steps.map(s => `<li><b>${esc(s.who)}:</b> ${esc(s.detail)}</li>`).join('')}</ol></div>`);
  $('#detail').innerHTML = parts.join('');
  if (can) $('#ok').onclick = async () => {
    const text = $('#msg').value.trim();
    if (!text) return $('#msg').focus();
    await api(`/api/messages/${sel}/approve`, { text });
    refresh();
  };
}

$('#list').onclick = e => {
  const b = e.target.closest('[data-id]');
  if (b) { sel = +b.dataset.id; shown = ''; refresh(); }
};
$('#promises').onclick = async e => {
  const b = e.target.closest('[data-keep]');
  if (b) { await api(`/api/promises/${b.dataset.keep}/keep`, {}); refresh(); }
};
$('#load').onclick = async () => { sel = null; await api('/api/demo/load', {}); refresh(); };
$('#clock').onclick = async () => { await api('/api/demo/clock/72', {}); refresh(); };
$('#add').onclick = async () => {
  const customer = $('#who').value.trim(), text = $('#txt').value.trim();
  if (!customer || !text) return;
  sel = (await api('/api/messages', { customer, text })).id;
  $('#txt').value = '';
  refresh();
};
refresh();
