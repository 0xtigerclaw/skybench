// Shared by every challenge page. Hides the task until the clock starts,
// counts input on the page, and hands the answer to the grader.
// Records only the kind of input and when. Never what was typed.
(() => {
  let events = [], live = false;
  const el = (tag, css, text = '') => {
    const node = document.createElement(tag);
    node.style.cssText = css;
    node.textContent = text;
    return node;
  };
  const cover = el('div', 'position:fixed;inset:0;z-index:99999;display:grid;place-content:center;' +
    'justify-items:center;gap:18px;padding:24px;text-align:center;' +
    'background:#10243b;color:#fff;font:600 28px system-ui,sans-serif');
  const small = el('div', 'font-size:16px;font-weight:500;color:#b9c9dc');
  const big = el('div', 'font-size:28px', 'Waiting for the run to start');
  const help = el('div', 'font-size:20px;font-weight:500;line-height:1.6;white-space:pre-line');
  const button = el('button', 'display:none;font:600 22px system-ui,sans-serif;padding:14px 32px;border:0;' +
    'border-radius:10px;background:#ffd166;color:#10243b;cursor:pointer');
  cover.append(small, big, help, button);
  document.documentElement.append(cover);  // outside <body>, so its button still works
  document.body.inert = true;  // also hides the task from screen-reading agents

  const show = (size, text, extra, action) => {
    big.style.fontSize = size;
    big.textContent = text;
    help.textContent = extra;
    button.textContent = action;
    button.style.display = action ? '' : 'none';
  };
  let counting = false;
  button.onclick = () => fetch('event', {method: 'POST', body: JSON.stringify(counting ? {cancel: true} : {go: true})});
  const before = state => {
    if (!state.label) return;  // SkyBench starts this agent itself
    small.textContent = state.label;
    counting = state.count !== null;
    if (counting) {
      show('150px', String(state.count), state.count > 3
        ? 'Click at the end of the text in the agent\u2019s box.\nDo not press Return yet.'
        : 'Press Return once when the form appears.', 'Cancel');
    } else {
      show('28px', 'Ready?', '1. The task is typed in the agent\u2019s box, but not sent.\n' +
        '2. Press Start. You get a 10 second countdown.\n' +
        '3. Press Return in the agent\u2019s box on \u201cGo\u201d. Then hands off.', 'Start');
    }
  };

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
    show('28px', 'Run finished', '', '');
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
      if (!state.started) before(state);
      if (events.length) await send();
    } catch { finish(); }
  }, 250);

  window.SkyBench = {submit: answer => send({answer}).then(finish)};
})();
