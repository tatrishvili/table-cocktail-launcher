/*
 * Lecture de la table cocktail MMI dans un navigateur.
 * Même numérotation que le Table Cocktail Toolkit (Unity) et que hardwaretester.com/gamepad :
 *
 *   boutons B0..B11, 3 par place :  bas B0-B2 · gauche B3-B5 · haut B6-B8 · droite B9-B11
 *   slot 0 = bouton de gauche du joueur (vu depuis sa place), 1 = milieu, 2 = droite
 *   joystick de façade : AXIS 0 = -1 quand il est poussé
 *
 * Clavier de secours (positions physiques, marche aussi en AZERTY) :
 *   bas 1 2 3 · gauche Q W E (A Z E) · haut 7 8 9 · droite U I O · joystick Retour arrière
 *
 * Utilisation dans un jeu web servi par le lanceur :
 *   <script src="/table.js"></script>
 *   Table.on('down', (b, seat, slot) => ...)   // bouton pressé
 *   Table.on('up',   (b, seat, slot) => ...)   // bouton relâché
 *   Table.on('joystick', pushed => ...)        // joystick poussé (true) / relâché (false)
 *   Table.isDown(4), Table.joystickHeld
 *   Table.backToMenu()                         // revenir au menu du lanceur
 */
(function () {
  'use strict';

  const BUTTONS = 12;
  const SEATS = ['bottom', 'left', 'top', 'right'];
  const FALLBACK_KEYS = [
    'Digit1', 'Digit2', 'Digit3',   // bas
    'KeyQ', 'KeyW', 'KeyE',         // gauche
    'Digit7', 'Digit8', 'Digit9',   // haut
    'KeyU', 'KeyI', 'KeyO',         // droite
  ];
  const JOYSTICK_KEY = 'Backspace';
  const AXIS_THRESHOLD = 0.5;

  const kb = new Array(BUTTONS).fill(false);
  const pad = new Array(BUTTONS).fill(false);
  let kbJoy = false, padJoy = false;
  const listeners = { down: [], up: [], joystick: [] };

  function emit(type, ...args) {
    Table.lastInput = performance.now();
    for (const fn of listeners[type]) {
      try { fn(...args); } catch (e) { console.error(e); }
    }
  }

  function setButton(b, src, value) {
    const before = kb[b] || pad[b];
    src[b] = value;
    const after = kb[b] || pad[b];
    if (after !== before) emit(after ? 'down' : 'up', b, SEATS[Math.floor(b / 3)], b % 3);
  }

  function setJoy(isKeyboard, value) {
    const before = kbJoy || padJoy;
    if (isKeyboard) kbJoy = value; else padJoy = value;
    const after = kbJoy || padJoy;
    if (after !== before) emit('joystick', after);
  }

  window.addEventListener('keydown', (e) => {
    const b = FALLBACK_KEYS.indexOf(e.code);
    if (e.code === JOYSTICK_KEY) { e.preventDefault(); if (!e.repeat) setJoy(true, true); return; }
    if (b < 0) return;
    e.preventDefault();
    if (!e.repeat) setButton(b, kb, true);
  }, true);

  window.addEventListener('keyup', (e) => {
    const b = FALLBACK_KEYS.indexOf(e.code);
    if (e.code === JOYSTICK_KEY) { setJoy(true, false); return; }
    if (b >= 0) setButton(b, kb, false);
  }, true);

  window.addEventListener('blur', () => {
    for (let b = 0; b < BUTTONS; b++) if (kb[b]) setButton(b, kb, false);
    setJoy(true, false);
  });

  function poll() {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    const now = new Array(BUTTONS).fill(false);
    let joy = false;
    for (const p of pads) {
      if (!p) continue;
      for (let b = 0; b < BUTTONS; b++) if (p.buttons[b] && p.buttons[b].pressed) now[b] = true;
      if (p.axes.length && p.axes[0] <= -AXIS_THRESHOLD) joy = true;
    }
    for (let b = 0; b < BUTTONS; b++) if (now[b] !== pad[b]) setButton(b, pad, now[b]);
    if (joy !== padJoy) setJoy(false, joy);
    requestAnimationFrame(poll);
  }
  requestAnimationFrame(poll);

  const Table = {
    BUTTONS,
    SEATS,
    FALLBACK_KEYS,
    /** Rotation CSS (degrés) pour qu'un élément soit lisible depuis une place. */
    READING_ROTATION: { bottom: 0, left: 90, top: 180, right: -90 },
    /** Couleur physique des boutons de la place. */
    isRed: (seat) => seat === 'bottom' || seat === 'top',
    seatOf: (b) => SEATS[Math.floor(b / 3)],
    slotOf: (b) => b % 3,
    buttonOf: (seat, slot) => SEATS.indexOf(seat) * 3 + slot,
    isDown: (b) => kb[b] || pad[b],
    get joystickHeld() { return kbJoy || padJoy; },
    get gamepadConnected() { return [...(navigator.getGamepads ? navigator.getGamepads() : [])].some(Boolean); },
    lastInput: performance.now(),
    on(type, fn) { listeners[type].push(fn); return () => this.off(type, fn); },
    off(type, fn) { const l = listeners[type]; const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); },
    /** Revenir au menu du lanceur (depuis un jeu web). */
    backToMenu() {
      if (window.parent && window.parent !== window) window.parent.postMessage({ type: 'launcher:quit' }, '*');
      else fetch('/api/quit', { method: 'POST' }).finally(() => { location.href = '/'; });
    },
  };

  window.Table = Table;
})();
