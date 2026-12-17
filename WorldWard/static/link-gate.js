'use strict';
// When account linking is switched on and this computer is not linked yet, show the link page
// first, once per window. It does nothing at all while linking is switched off.
(async () => {
  try {
    if (sessionStorage.getItem('worldloom-link-asked')) return;
    const status = await (await fetch('/api/link/status')).json();
    if (!status.must_link) return;
    sessionStorage.setItem('worldloom-link-asked', '1');
    location.assign('/link');
  } catch (error) { /* the game stays usable if this check cannot run */ }
})();
