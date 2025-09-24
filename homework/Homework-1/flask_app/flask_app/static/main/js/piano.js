// piano.js - robust piano interactivity
// Works by key character (ev.key) and by clicking keys. Falls back to WebAudio if audio file fails.

document.addEventListener('DOMContentLoaded', () => {
  // Map key characters (lowercase) to sound file URLs.
  // These are lightweight single-note .wav files used by many demos.
  const soundMap = {
    'a': "http://carolinegabriel.com/demo/js-keyboard/sounds/040.wav",
    'w': "http://carolinegabriel.com/demo/js-keyboard/sounds/041.wav",
    's': "http://carolinegabriel.com/demo/js-keyboard/sounds/042.wav",
    'e': "http://carolinegabriel.com/demo/js-keyboard/sounds/043.wav",
    'd': "http://carolinegabriel.com/demo/js-keyboard/sounds/044.wav",
    'f': "http://carolinegabriel.com/demo/js-keyboard/sounds/045.wav",
    't': "http://carolinegabriel.com/demo/js-keyboard/sounds/046.wav",
    'g': "http://carolinegabriel.com/demo/js-keyboard/sounds/047.wav",
    'y': "http://carolinegabriel.com/demo/js-keyboard/sounds/048.wav",
    'h': "http://carolinegabriel.com/demo/js-keyboard/sounds/049.wav",
    'u': "http://carolinegabriel.com/demo/js-keyboard/sounds/050.wav",
    'j': "http://carolinegabriel.com/demo/js-keyboard/sounds/051.wav",
    'k': "http://carolinegabriel.com/demo/js-keyboard/sounds/052.wav",
    'o': "http://carolinegabriel.com/demo/js-keyboard/sounds/053.wav",
    'l': "http://carolinegabriel.com/demo/js-keyboard/sounds/054.wav",
    'p': "http://carolinegabriel.com/demo/js-keyboard/sounds/055.wav",
    ';': "http://carolinegabriel.com/demo/js-keyboard/sounds/056.wav"
  };

  // Creepy awakening sound (HTTPS)
  const creepyUrl = "https://orangefreesounds.com/wp-content/uploads/2020/09/Creepy-piano-sound-effect.mp3?_=1";

  // Fallback frequency map (if audio cannot be loaded/played)
  const freqMap = {
    'a': 220, 'w': 233, 's': 247, 'e': 262, 'd': 277,
    'f': 294, 't': 311, 'g': 330, 'y': 349, 'h': 370,
    'u': 392, 'j': 415, 'k': 440, 'o': 466, 'l': 494,
    'p': 523, ';': 587
  };

  const piano = document.getElementById('piano');
  const overlay = document.getElementById('overlay');
  if (!piano) return; // safety

  let awakened = false;
  let typed = '';

  // WebAudio fall back player
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  let audioCtx = null;
  function playOsc(freq, duration = 0.45) {
    try {
      if (!audioCtx) audioCtx = new AudioContext();
      const o = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      o.type = 'sine';
      o.frequency.value = freq;
      g.gain.value = 0.18;
      o.connect(g);
      g.connect(audioCtx.destination);
      o.start();
      setTimeout(() => {
        o.stop();
      }, duration * 1000);
    } catch (e) {
      // ignore if audio context blocked
      // console.warn('WebAudio failed', e);
    }
  }

  // Try to play a URL; if it errors, fallback to oscillator
  function playUrlOrFallback(url, keyChar) {
    if (!url) {
      const f = freqMap[keyChar];
      if (f) playOsc(f);
      return;
    }
    const a = new Audio(url);
    a.volume = 1.0;
    // Some browsers require a user gesture before audio will play; attempt play and fallback silently
    a.play().catch(() => {
      const f = freqMap[keyChar];
      if (f) playOsc(f);
    });
  }

  // Highlight helper
  function highlightKey(el) {
    if (!el) return;
    el.classList.add('active');
    setTimeout(() => el.classList.remove('active'), 180);
  }

  // Play by character like 'a', 's', 'w' or ';'
  function playByChar(ch) {
    if (awakened) return;
    ch = (ch || '').toLowerCase();
    if (!ch) return;
    // find a key element with matching label text (span.label) or matching data-key attribute
    let el = Array.from(piano.querySelectorAll('[data-key]')).find(k => {
      const lbl = (k.querySelector('.label') && k.querySelector('.label').textContent || '').trim().toLowerCase();
      if (lbl === ch) return true;
      // also check if data-key numeric corresponds to keyCode for semicolon on some systems (optional)
      return false;
    });

    // If not found by label, try to find by mapping char to known mapping (some keys are black/white and labelled differently)
    if (!el) {
      // fallback: find first element whose label contains ch
      el = Array.from(piano.querySelectorAll('[data-key]')).find(k => {
        const lbl = (k.querySelector('.label') && k.querySelector('.label').textContent || '').trim().toLowerCase();
        return lbl === ch;
      });
    }

    // Play mapped URL or fallback oscillator
    const url = soundMap[ch];
    playUrlOrFallback(url, ch);
    highlightKey(el);
  }

  // Keydown handler uses ev.key for robust behavior across browsers
  document.addEventListener('keydown', (ev) => {
    if (awakened) return;
    const k = ev.key; // may be 'a','A',';' etc
    if (!k) return;
    // normalize to single char (for letters / semicolon)
    const ch = (k.length === 1) ? k.toLowerCase() : '';
    // If ch maps to a note (or semicolon), play it
    if (ch && (soundMap[ch] || freqMap[ch])) {
      ev.preventDefault();
      playByChar(ch);
    }

    // build typed letters for secret (only letters)
    if (ch && /[a-z]/.test(ch)) {
      typed += ch;
      if (typed.length > 40) typed = typed.slice(-40);
      if (typed.endsWith('weseeyou')) {
        awakenTheGreatOldOne();
      }
    }
  });

  // Mouse / touch interaction: clicking on key elements
  piano.addEventListener('pointerdown', (ev) => {
    if (awakened) return;
    const keyEl = ev.target.closest('[data-key]');
    if (!keyEl) return;
    // determine the label character if present
    const lbl = (keyEl.querySelector('.label') && keyEl.querySelector('.label').textContent || '').trim().toLowerCase();
    // play by label char if available, else attempt to map using dataset.key numeric -> find label
    if (lbl) {
      playByChar(lbl);
    } else {
      // no label text found, try numeric dataset
      const num = keyEl.dataset.key;
      // try to find element's label by searching for same data-key attribute
      const other = piano.querySelector(`[data-key="${num}"]`);
      const lab = other && other.querySelector('.label') ? other.querySelector('.label').textContent.trim().toLowerCase() : null;
      if (lab) playByChar(lab);
    }
  });

  // The awakening behavior
  function awakenTheGreatOldOne() {
    awakened = true;
    // fade piano and show overlay
    piano.classList.add('awaken');
    if (overlay) overlay.classList.remove('hidden');
    // play creepy audio
    const creep = new Audio(creepyUrl);
    creep.play().catch(() => {
      // fallback: play a deep oscillator if audio blocked
      playOsc(80, 2.2);
    });
  }

  // Ensure overlay click doesn't re-enable anything (spec explicitly said it should remain awakened)
  if (overlay) {
    overlay.addEventListener('click', (e) => {
      // do nothing (keep awakened)
      e.preventDefault();
    });
  }

  // UX: make sure labels reveal on hover is handled in CSS (already present)
});

