// Shared by every challenge page. Hides the task until the clock starts,
// counts input on the page, and hands the answer to the grader.
// Records only the kind of input and when. Never what was typed.
(() => {
  let events = [], live = false;
  const cover = document.createElement('div');
  cover.style.cssText = 'position:fixed;inset:0;z-index:99999;display:grid;place-items:center;' +
    'background:#10243b;color:#fff;font:600 28px system-ui,sans-serif';
  cover.textContent = 'Waiting for the run to start';
  document.body.append(cover);
  document.body.inert = true;  // also hides the task from screen-reading agents

  const send = extra => {
    const batch = events;
    events = [];
    return fetch('event', {method: 'POST', body: JSON.stringify({events: batch, ...extra})});
  };
  const note = kind => e => { if (live) events.push([kind, Date.now(), e.isTrusted]); };
  addEventListener('pointerdown', note('click'), true);
  // Some agents press a control through accessibility, which gives a click with no pointer press.
  addEventListener('click', e => { if (e.detail === 0) note('click')(e); }, true);
  addEventListener('keydown', note('key'), true);
  let lastScroll = 0;
  addEventListener('wheel', e => {
    if (e.timeStamp - lastScroll > 400) note('scroll')(e);
    lastScroll = e.timeStamp;
  }, {capture: true, passive: true});

  const finish = () => {
    live = false;
    document.body.inert = true;
    clearInterval(timer);
    cover.textContent = 'Run finished';
    cover.style.display = 'grid';
  };
  const timer = setInterval(async () => {
    try {
      const state = await (await fetch('state')).json();
      if (state.done) return finish();
      if (state.started && !live) {
        live = true;
        cover.style.display = 'none';
        document.body.inert = false;
      }
      if (events.length) await send();
    } catch { finish(); }
  }, 250);

  window.SkyBench = {submit: answer => send({answer}).then(finish)};
})();
