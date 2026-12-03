/*
 * Menu de la table cocktail.
 * Chaque joueur navigue avec ses 3 boutons : gauche = jeu précédent, milieu = jouer, droite = jeu suivant.
 * Le panneau central se tourne vers le dernier joueur qui a appuyé ; les 4 bandeaux restent lisibles par tous.
 *
 * Deux façons de l'utiliser :
 *  - site web (GitHub Pages ou n'importe quel hébergement) : jeux web seulement, rien à installer ;
 *    la page gère elle-même le retour au menu (joystick maintenu, inactivité).
 *  - avec le serveur launcher.py (lancer.bat) : jeux web + jeux Windows (.exe).
 */
(() => {
  'use strict';

  const SEATS = Table.SEATS;
  const SEAT_ANGLE = Table.READING_ROTATION;
  const REASONS = {
    idle: 'Partie arrêtée : plus personne ne jouait',
    hold: 'Retour au menu',
    quit: 'Merci d’avoir joué !',
    game: 'Merci d’avoir joué !',
  };

  const $ = (id) => document.getElementById(id);
  const body = document.body;
  const root = document.documentElement;
  const stage = $('stage');
  const carousel = $('carousel');
  const frame = $('webgame');
  const video = $('attract-video');
  const edges = [...document.querySelectorAll('.edge')];

  let games = [];
  let cards = [];
  let sel = 0;
  let seat = 'bottom';
  let angle = 0;
  let mode = 'menu';            // menu | launching | exe | web
  let serverMode = false;       // true si launcher.py répond (api/...)
  let cfg = { menuIdleSeconds: 60, idleSeconds: 180, holdSeconds: 3, hasAttractVideo: false };
  let attract = false;
  let attractTimer = null;
  let attractSeat = 0;
  let lastInput = performance.now();
  let ignoreUntil = 0;
  let joyBlocked = false;
  let S = 800;
  const pageLoaded = Date.now();

  // Partie web en cours (mode site web) : activité et joystick vus dans l'iframe du jeu.
  let gameActivity = 0;
  let frameJoy = false;
  let holdTime = 0;

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  async function api(path, data) {
    const r = await fetch(path, data === undefined ? { cache: 'no-store' } : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
    });
    if (!(r.headers.get('content-type') || '').includes('json')) throw new Error(`${path} : ${r.status}`);
    return r.json();
  }

  // ---------------------------------------------------------------- mise en page

  function layout() {
    const W = innerWidth, H = innerHeight;
    const t = Math.round(Math.min(W, H) * 0.12);           // épaisseur des bandeaux haut et bas
    S = Math.floor(Math.min(H - 2 * t, W - 2 * t));          // panneau central carré
    root.style.setProperty('--S', S + 'px');
    const side = (W - S) / 2;                                // colonne libre à gauche et à droite
    const sideT = Math.min(side * 0.9, t * 1.6);
    for (const e of edges) {
      const s = e.dataset.seat;
      const vertical = s === 'left' || s === 'right';
      const x = s === 'left' ? side / 2 : s === 'right' ? W - side / 2 : W / 2;
      const y = s === 'top' ? t / 2 : s === 'bottom' ? H - t / 2 : H / 2;
      e.style.setProperty('--x', x + 'px');
      e.style.setProperty('--y', y + 'px');
      e.style.setProperty('--t', (vertical ? sideT : t) + 'px');
      e.style.setProperty('--len', (vertical ? H * 0.9 : S) + 'px');
      e.style.setProperty('--r', SEAT_ANGLE[s] + 'deg');
    }
    placeCards(true);
  }

  // ---------------------------------------------------------------- affichage

  function buildCards() {
    carousel.innerHTML = '';
    cards = games.map((g) => {
      const c = document.createElement('div');
      c.className = 'card';
      if (g.color) c.style.setProperty('--c', g.color);
      c.innerHTML = (g.thumbnail ? `<img src="${esc(g.thumbnail)}" alt="">` : `<div class="letter">${esc(g.title.slice(0, 1))}</div>`)
        + (g.installed
          ? `<span class="badge">${g.type === 'web' ? 'WEB' : 'WINDOWS'}</span>`
          : '<span class="badge missing">À INSTALLER</span>');
      carousel.appendChild(c);
      return c;
    });
    $('dots').innerHTML = games.map(() => '<span></span>').join('');
  }

  function placeCards(instant) {
    const n = games.length;
    cards.forEach((c, i) => {
      let o = i - sel;
      if (n > 2) { if (o > n / 2) o -= n; if (o < -n / 2) o += n; }
      const a = Math.abs(o);
      // Une carte qui passe d'un bord à l'autre ne doit pas traverser l'écran.
      const jump = c._o !== undefined && Math.abs(c._o - o) > 1.5;
      c.style.transition = instant || jump ? 'none' : '';
      c._o = o;
      c.style.transform = `translate(-50%, -50%) translateX(${o * S * 0.52}px) scale(${1 - Math.min(1, a) * 0.32})`;
      c.style.opacity = a === 0 ? 1 : a <= 1 ? 0.45 : 0;
      c.style.filter = a === 0 ? '' : 'saturate(.4)';
      c.style.zIndex = String(10 - a);
      c.classList.toggle('sel', o === 0);
      if (instant || jump) void c.offsetWidth;
    });
  }

  function render() {
    const g = games[sel];
    body.classList.toggle('empty', games.length === 0);
    root.style.setProperty('--accent', (g && g.color) || '#8b5cf6');
    $('counter').textContent = games.length ? `${sel + 1} / ${games.length}` : '';
    $('title').textContent = g ? g.title : '';
    const meta = g ? [g.players && `${g.players} joueurs`, g.authors, g.year].filter(Boolean) : [];
    $('meta').innerHTML = meta.map(esc).join('<span class="sep">·</span>');
    $('description').textContent = g ? g.description : '';
    $('warning').textContent = g && !g.installed ? 'Pas encore installé sur cette table : lance installer-jeux.bat' : '';
    [...$('dots').children].forEach((d, i) => d.classList.toggle('on', i === sel));
    for (const e of edges) {
      e.innerHTML = `<div class="edge-title">${esc(g ? g.title : 'Table Cocktail')}</div>
        <div class="chips">
          <span class="chip"><i>◀</i></span>
          <span class="chip main"><i>●</i>Jouer</span>
          <span class="chip"><i>▶</i></span>
        </div>
        <div class="call">Appuie sur un bouton pour jouer !</div>`;
      e.classList.toggle('active', e.dataset.seat === seat);
    }
    placeCards(false);
  }

  function setSeat(s) {
    seat = s;
    const target = SEAT_ANGLE[s];
    const delta = ((((target - angle) % 360) + 540) % 360) - 180;   // plus court chemin
    angle += delta;
    stage.style.setProperty('--angle', angle + 'deg');
    for (const e of edges) e.classList.toggle('active', e.dataset.seat === s);
  }

  function flashEdge(s) {
    const e = edges.find((x) => x.dataset.seat === s);
    if (!e) return;
    e.classList.remove('flash');
    void e.offsetWidth;
    e.classList.add('flash');
  }

  let toastTimer = null;
  function toast(text) {
    const t = $('toast');
    t.textContent = text;
    t.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove('show'), 3500);
  }

  function move(d) {
    if (!games.length) return;
    sel = (sel + d + games.length) % games.length;
    render();
  }

  // ---------------------------------------------------------------- lancement et retour

  async function launch() {
    const g = games[sel];
    if (!g) return;
    if (!g.installed) { toast('Pas installé : lance installer-jeux.bat'); return; }
    if (!serverMode) {
      if (g.type === 'web') { toast(`Lancement de ${g.title}…`); startWeb(g.url); }
      else toast('Jeu Windows : seulement avec lancer.bat');
      return;
    }
    mode = 'launching';
    toast(`Lancement de ${g.title}…`);
    try {
      const r = await api('api/launch', { id: g.id });
      if (!r.ok) { mode = 'menu'; toast(r.error || 'Lancement impossible'); return; }
      if (r.type === 'web') startWeb(r.url); else startExe(g);
    } catch (e) {
      mode = 'menu';
      toast('Serveur du lanceur injoignable');
    }
  }

  function startExe(g) {
    mode = 'exe';
    $('running-title').textContent = g ? g.title : '';
    body.classList.add('running');
  }

  function startWeb(url) {
    mode = 'web';
    gameActivity = performance.now();
    holdTime = 0;
    frameJoy = false;
    body.classList.add('web');
    frame.onload = () => {
      try {
        const w = frame.contentWindow;
        if (w.location.href === 'about:blank') return;
        // Le clavier va dans l'iframe : on l'écoute pour le retour au menu et l'inactivité.
        const active = () => { gameActivity = performance.now(); };
        for (const t of ['keydown', 'pointerdown', 'touchstart']) w.addEventListener(t, active, true);
        w.addEventListener('keydown', (e) => { if (e.code === 'Backspace') frameJoy = true; }, true);
        w.addEventListener('keyup', (e) => { if (e.code === 'Backspace') frameJoy = false; }, true);
        w.addEventListener('blur', () => { frameJoy = false; });
        w.focus();
      } catch (e) { /* jeu sur un autre site : pas d'accès à son clavier */ }
    };
    frame.src = url;
    frame.focus();
  }

  async function backToMenu(reason) {
    if (mode !== 'exe' && mode !== 'web') return;
    mode = 'menu';
    body.classList.remove('running', 'web');
    frame.src = 'about:blank';
    frameJoy = false;
    window.focus();
    lastInput = performance.now();
    ignoreUntil = lastInput + 1500;   // les joueurs appuient encore sur leurs boutons
    joyBlocked = true;
    toast(REASONS[reason] || 'Retour au menu');
    await loadGames();
  }

  // Avec le serveur : il dit quand le jeu est fini (.exe fermé, joystick maintenu, inactivité).
  async function pollStatus() {
    try {
      const s = await api('api/status');
      if (s.running && mode === 'menu') {
        // Page rechargée pendant une partie : on se remet dans le bon état.
        const g = games.find((x) => x.id === s.running);
        if (s.type === 'web' && g) startWeb(g.url); else startExe(g);
      } else if (!s.running && (mode === 'exe' || mode === 'web')) {
        backToMenu(s.lastStop && s.lastStop.reason);
      }
    } catch (e) { /* serveur arrêté : on réessaie */ }
    setTimeout(pollStatus, 500);
  }

  // Sans serveur : la page surveille elle-même la partie web.
  // La table est lue aussi depuis l'iframe du jeu (c'est elle qui a le focus pendant la partie).
  let lastHomeAt = -Infinity;
  let framePadSig = '';
  function readFramePads() {
    try {
      const pads = frame.contentWindow.navigator.getGamepads();
      let home = false;
      let sig = '';
      for (const p of pads) {
        if (!p) continue;
        if (p.axes.length && p.axes[0] < -0.5) home = true;
        sig += p.buttons.map((b) => (b.pressed ? 1 : 0)).join('') + p.axes.map((a) => Math.round(a * 2)).join(',');
      }
      return { home, sig };
    } catch (e) {
      return { home: false, sig: framePadSig };
    }
  }

  setInterval(() => {
    if (serverMode || mode !== 'web') return;
    const now = performance.now();
    const pads = readFramePads();
    if (pads.sig !== framePadSig) { framePadSig = pads.sig; gameActivity = now; }
    if (Table.joystickHeld || frameJoy || pads.home) lastHomeAt = now;
    // Bouton Home maintenu. Une coupure de moins de 0,3 s ne remet pas le compteur à zéro :
    // certains navigateurs (Firefox) font clignoter l'axe pendant l'appui.
    holdTime = now - lastHomeAt < 300 ? holdTime + 0.1 : 0;
    if (holdTime >= cfg.holdSeconds) { backToMenu('hold'); return; }
    const last = Math.max(gameActivity, Table.lastInput);
    if (cfg.idleSeconds > 0 && now - last > cfg.idleSeconds * 1000) backToMenu('idle');
  }, 100);

  // Un jeu web peut demander le retour au menu : Table.backToMenu() ou postMessage('launcher:quit').
  window.addEventListener('message', (e) => {
    const d = e.data;
    if (d === 'launcher:quit' || (d && d.type === 'launcher:quit')) {
      if (serverMode) api('api/quit', { reason: 'game' }).catch(() => {});
      backToMenu('game');
    }
  });

  // ---------------------------------------------------------------- mode démo (attract)

  function startAttract() {
    // Site web : on recharge de temps en temps pour récupérer les nouvelles versions des jeux.
    if (!serverMode && Date.now() - pageLoaded > 60 * 60 * 1000) { location.reload(); return; }
    attract = true;
    body.classList.add('attract');
    if (cfg.hasAttractVideo) { video.currentTime = 0; video.play().catch(() => {}); }
    attractTimer = setInterval(() => {
      attractSeat = (attractSeat + 1) % SEATS.length;
      setSeat(SEATS[attractSeat]);
      move(1);
    }, 6000);
  }

  function stopAttract() {
    attract = false;
    body.classList.remove('attract');
    clearInterval(attractTimer);
    video.pause();
  }

  setInterval(() => {
    const idle = performance.now() - lastInput;
    if (mode === 'menu' && !attract && games.length && cfg.menuIdleSeconds > 0 && idle > cfg.menuIdleSeconds * 1000) startAttract();
  }, 1000);

  // ---------------------------------------------------------------- entrées

  function input(s, slot) {
    lastInput = performance.now();
    if (mode !== 'menu' || lastInput < ignoreUntil) return;
    if (s) { setSeat(s); flashEdge(s); }
    if (attract) { stopAttract(); return; }   // le premier appui réveille seulement le menu
    if (slot === 0) move(-1);
    else if (slot === 2) move(1);
    else launch();
  }

  Table.on('down', (b, s, slot) => input(s, slot));
  // Joystick poussé = jouer. Après un retour au menu, il faut d'abord le relâcher
  // (sinon le maintien qui vient de quitter le jeu le relancerait aussitôt).
  Table.on('joystick', (pushed) => {
    if (!pushed) { joyBlocked = false; return; }
    if (!joyBlocked) input(null, 1);
  });

  // Confort sur un PC normal : flèches et Entrée = joueur du bas.
  window.addEventListener('keydown', (e) => {
    if (e.repeat) return;
    if (e.code === 'ArrowLeft') input('bottom', 0);
    else if (e.code === 'ArrowRight') input('bottom', 2);
    else if (e.code === 'Enter' || e.code === 'Space') input('bottom', 1);
    else return;
    e.preventDefault();
  });

  // ---------------------------------------------------------------- démarrage

  async function fetchGames() {
    if (serverMode) return api('api/games');
    // Site web : liste écrite par « python launcher.py --index » ; seulement les jeux web.
    const list = await api('../games/games.json');
    return list.filter((g) => g.type === 'web');
  }

  async function loadGames() {
    const currentId = games[sel] && games[sel].id;
    try {
      games = await fetchGames();
    } catch (e) {
      console.error(e);
      games = [];
    }
    const i = games.findIndex((g) => g.id === currentId);
    sel = i >= 0 ? i : 0;
    buildCards();
    placeCards(true);
    render();
  }

  function bubbles() {
    const bg = $('bg');
    for (let i = 0; i < 16; i++) {
      const b = document.createElement('div');
      const size = 8 + Math.random() * 38;
      b.className = 'bubble';
      b.style.width = b.style.height = size + 'px';
      b.style.left = Math.random() * 100 + '%';
      b.style.animationDuration = 9 + Math.random() * 14 + 's';
      b.style.animationDelay = -Math.random() * 20 + 's';
      bg.appendChild(b);
    }
  }

  async function start() {
    bubbles();
    try {
      cfg = Object.assign(cfg, await api('api/config'));
      serverMode = true;
    } catch (e) {
      // Pas de serveur : réglages de config.json (à la racine du dépôt), sinon valeurs par défaut.
      try { cfg = Object.assign(cfg, await api('../config.json')); } catch (e2) { /* défauts */ }
      const r = await fetch('attract.mp4', { method: 'HEAD' }).catch(() => null);
      cfg.hasAttractVideo = !!(r && r.ok);
    }
    if (cfg.hasAttractVideo) { video.src = 'attract.mp4'; body.classList.add('has-video'); }
    await loadGames();
    layout();
    addEventListener('resize', layout);
    body.classList.remove('loading');
    if (serverMode) pollStatus();
  }

  start();
})();
