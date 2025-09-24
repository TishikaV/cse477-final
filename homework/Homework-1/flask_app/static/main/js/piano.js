// piano.js - local audio + image aware version
// Plays local audio on key presses and uses local creepy mp3 for the secret.

document.addEventListener('DOMContentLoaded', () => {

  // sound mapping from assignment (keyCode -> .wav url). Keep these remote files as note samples.
  const sound = {
    65: "http://carolinegabriel.com/demo/js-keyboard/sounds/040.wav",
    87: "http://carolinegabriel.com/demo/js-keyboard/sounds/041.wav",
    83: "http://carolinegabriel.com/demo/js-keyboard/sounds/042.wav",
    69: "http://carolinegabriel.com/demo/js-keyboard/sounds/043.wav",
    68: "http://carolinegabriel.com/demo/js-keyboard/sounds/044.wav",
    70: "http://carolinegabriel.com/demo/js-keyboard/sounds/045.wav",
    84: "http://carolinegabriel.com/demo/js-keyboard/sounds/046.wav",
    71: "http://carolinegabriel.com/demo/js-keyboard/sounds/047.wav",
    89: "http://carolinegabriel.com/demo/js-keyboard/sounds/048.wav",
    72: "http://carolinegabriel.com/demo/js-keyboard/sounds/049.wav",
    85: "http://carolinegabriel.com/demo/js-keyboard/sounds/050.wav",
    74: "http://carolinegabriel.com/demo/js-keyboard/sounds/051.wav",
    75: "http://carolinegabriel.com/demo/js-keyboard/sounds/052.wav",
    79: "http://carolinegabriel.com/demo/js-keyboard/sounds/053.wav",
    76: "http://carolinegabriel.com/demo/js-keyboard/sounds/054.wav",
    80: "http://carolinegabriel.com/demo/js-keyboard/sounds/055.wav",
    186: "http://carolinegabriel.com/demo/js-keyboard/sounds/056.wav"
  };

  const creepyUrl = "/static/main/audio/Creepy-piano-sound-effect.mp3";

  const keyCodeToChar = {
    65:'a', 87:'w', 83:'s', 69:'e', 68:'d', 70:'f', 84:'t', 71:'g',
    89:'y', 72:'h', 85:'u', 74:'j', 75:'k', 79:'o', 76:'l', 80:'p', 186:';'
  };

  const freqMap = {
    65:220, 87:233, 83:247, 69:262, 68:277, 70:294, 84:311, 71:330,
    89:349, 72:370, 85:392, 74:415, 75:440, 79:466, 76:494, 80:523, 186:587
  };

  const piano = document.getElementById('piano');
  const overlay = document.getElementById('overlay');
  const overlayImg = document.getElementById('great-old');

  if (!piano) return;

  // WebAudio context (used for fallback oscillator)
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  let audioCtx = null;
  function ensureAudioCtx() {
    if (!audioCtx && AudioContext) {
      try { audioCtx = new AudioContext(); }
      catch(e) { audioCtx = null; }
    }
    if (audioCtx && audioCtx.state === 'suspended') {
      audioCtx.resume().catch(()=>{});
    }
  }

  // Resume on first gesture
  const resumeOnce = () => { ensureAudioCtx(); document.removeEventListener('pointerdown', resumeOnce); document.removeEventListener('keydown', resumeOnce); };
  document.addEventListener('pointerdown', resumeOnce, { once:true });
  document.addEventListener('keydown', resumeOnce, { once:true });

  function playOsc(keyCode, duration = 0.45) {
    try {
      ensureAudioCtx();
      if (!audioCtx) return;
      const o = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      o.type = 'sine';
      o.frequency.value = freqMap[keyCode] || 220;
      g.gain.value = 0.18;
      o.connect(g);
      g.connect(audioCtx.destination);
      o.start();
      setTimeout(() => { try{ o.stop(); } catch(e){} }, duration * 1000);
    } catch(e){}
  }

  function playByKeyCode(code) {
    if (!code) return;
    const url = sound[code];
    if (url) {
      const a = new Audio(url);
      a.play().catch(() => playOsc(code));
    } else {
      playOsc(code);
    }
  }

  function highlightKey(el) {
    if (!el) return;
    el.classList.add('active');
    setTimeout(() => el.classList.remove('active'), 180);
  }

  function playAndHighlight(code) {
    if (awakened) return;
    playByKeyCode(code);
    const el = piano.querySelector(`[data-key="${code}"]`);
    highlightKey(el);
  }

  let typed = '';
  let awakened = false;
  function handleSecretFromChar(ch) {
    if (!ch || ch.length !== 1) return;
    if (!/[a-z]/.test(ch)) return;
    typed += ch;
    if (typed.length > 40) typed = typed.slice(-40);
    if (typed.endsWith('weseeyou')) awakenTheGreatOldOne();
  }

  document.addEventListener('keydown', (ev) => {
    if (awakened) return;
    const code = ev.keyCode || ev.which;
    if (!code) return;
    if (sound[code] || freqMap[code]) {
      ev.preventDefault();
      playAndHighlight(code);
    }
    let ch = keyCodeToChar[code];
    if (!ch && ev.key && ev.key.length === 1) ch = ev.key.toLowerCase();
    handleSecretFromChar(ch);
  });

  piano.addEventListener('pointerdown', (ev) => {
    if (awakened) return;
    const keyEl = ev.target.closest('[data-key]');
    if (!keyEl) return;
    let code = keyEl.getAttribute('data-key');
    if (!code) return;
    code = parseInt(code, 10);
    playAndHighlight(code);
    const ch = keyCodeToChar[code];
    if (ch) handleSecretFromChar(ch);
  });

  function awakenTheGreatOldOne() {
    if (awakened) return;
    awakened = true;

    piano.classList.add('awaken');
    if (overlay) overlay.classList.remove('hidden');

    const creep = new Audio(creepyUrl);
    creep.play().catch(() => {
      try {
        ensureAudioCtx();
        if (!audioCtx) return;
        const o = audioCtx.createOscillator();
        const g = audioCtx.createGain();
        o.type = 'sine';
        o.frequency.value = 80;
        g.gain.value = 0.18;
        o.connect(g);
        g.connect(audioCtx.destination);
        o.start();
        setTimeout(() => { try { o.stop(); } catch(e){} }, 2200);
      } catch(e){}
    });
  }

});

