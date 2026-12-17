'use strict';
// "Link this computer". This page only shows what the local host reports and passes on the
// player's button presses. It never sees the link key, and it asks for no password.
const main = document.querySelector('#link-main');
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
let token = null, timer = null;

async function api(path, post) {
  const options = {headers: {'X-IRGS-Token': token || ''}};
  if (post) Object.assign(options, {method: 'POST', body: '{}', headers: {...options.headers, 'Content-Type': 'application/json'}});
  const response = await fetch('/api/' + path, options);
  const data = await response.json().catch(() => ({error: 'The host sent an unreadable answer'}));
  if (!response.ok) throw new Error(data.error || 'The host refused this request');
  return data;
}
const when = text => { const d = new Date(text); return text && !isNaN(d) ? d.toLocaleString() : 'not yet'; };
const saves = '<a href="/#/my-campaigns">Go to my saved games</a>';

function render(s, problem) {
  clearTimeout(timer);
  const trouble = problem ? `<p class="link-problem" role="alert">${esc(problem)}</p>` : '';
  let body;
  if (!s || !s.enabled) {
    body = `<h2>Account linking is off</h2><p>${esc(s ? s.message : 'The host could not be reached.')}</p>
      <p class="note">This computer plays from the games saved on it. Nothing here needs an account yet.</p>
      <div class="link-actions"><a class="button" href="/#/home">Back to WorldLoom</a></div>`;
  } else if (s.state === 'linked') {
    body = `<h2 class="link-good">This computer is linked</h2>
      <p>Account: <strong>${esc(s.account_name)}</strong><br>This computer: <strong>${esc(s.device_name)}</strong></p>
      <p>You can play without internet. When this computer is online it checks now and then that the link still stands.</p>
      <p class="note">Linked ${esc(when(s.linked_at))}. Last checked ${esc(when(s.last_checked_at))}${s.last_check === 'offline' ? ' (the account service could not be reached since)' : ''}.</p>
      <div class="link-actions"><a class="button" href="/#/home">Play</a><button id="link-recheck">Check now</button><button id="link-forget">Forget the link on this computer</button></div>
      <p class="note">To unlink this computer for good, use the list of linked computers on your account page. Your saved games stay on this computer either way.</p>`;
  } else if (s.state === 'pending') {
    body = `<h2>Approve this computer</h2>
      <p>1. Open your account page in your browser and sign in there. This app never asks for your password.</p>
      <p class="link-address"><a href="${esc(s.verify_url)}" target="_blank" rel="noopener noreferrer">${esc(s.verify_url)}</a></p>
      <p>2. Check that the page shows this code and the name <strong>${esc(s.device_name)}</strong>, then approve it.</p>
      <div class="link-code" aria-label="Your code">${esc(s.user_code)}</div>
      <p class="note">Waiting for your approval. The code lasts about ${Math.max(1, Math.round(s.expires_in / 60))} more minute(s).</p>
      <div class="link-actions"><button id="link-cancel">Cancel</button></div>`;
    timer = setTimeout(() => act('link/check'), Math.max(2, s.interval || 5) * 1000);
  } else {
    body = `<h2>Link this computer to your account</h2>
      <p>${esc(s.message)}</p>
      <p>You do this once, while this computer is online. After that WorldLoom plays without internet.</p>
      <p class="note">The app will show a short code and open your account page (${esc(s.account_site)}). Your account will be told this computer's name, <strong>${esc(s.device_name)}</strong>, so you can recognise it in your list of linked computers. No password is typed into the game.</p>
      <div class="link-actions"><button class="primary" id="link-start">Link this computer</button>${saves}</div>`;
  }
  main.innerHTML = `<section class="link-card">${body}${trouble}</section>`;
  const bind = (id, path) => { const el = document.querySelector(id); if (el) el.addEventListener('click', () => act(path)); };
  bind('#link-start', 'link/start'); bind('#link-cancel', 'link/cancel'); bind('#link-forget', 'link/forget');
  const recheck = document.querySelector('#link-recheck');
  if (recheck) recheck.addEventListener('click', () => act('link/recheck_now'));
}

async function act(path) {
  try { render(await api(path, true)); }
  catch (error) { try { render(await api('link/status'), error.message); } catch (e) { render(null, error.message); } }
}
async function load() {
  try { token = (await api('campaigns')).token; render(await api('link/status')); }
  catch (error) { render(null, error.message); }
}
load();
