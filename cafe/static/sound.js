/* 손님 화면 체감 효과음 (순수 Web Audio API, 외부 오디오 파일·네트워크 요청 없음).
   심야식당·동물의 숲 감성의 따뜻하고 잔잔한 소리. 첫 사용자 입력 뒤 AudioContext 생성. */

const STORAGE_KEY = 'diner_muted';

function readMuted() {
  try {
    return typeof localStorage !== 'undefined' && localStorage.getItem(STORAGE_KEY) === '1';
  } catch {
    return false;
  }
}

function writeMuted(flag) {
  try {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(STORAGE_KEY, flag ? '1' : '0');
    }
  } catch {}
}

let ctx = null;
let master = null;
let noiseBuf = null;
let rainBuf = null;
let muted = readMuted();
let silent = false;
let lastChopAt = 0;
let activeLoop = null; // { kind, gain, nodes, timers, stop }
let activeAmbience = null; // { gain, nodes, timers }
let ambienceWanted = false;
const muteListeners = new Set();

function buildNoiseBuffer(c) {
  const len = Math.floor(c.sampleRate * 2);
  const buf = c.createBuffer(1, len, c.sampleRate);
  const ch = buf.getChannelData(0);
  // 3-tap warm pink-ish filter so noise bursts never sound harsh or tinny
  let b0 = 0, b1 = 0, b2 = 0;
  for (let i = 0; i < len; i++) {
    const white = Math.random() * 2 - 1;
    b0 = 0.997 * b0 + white * 0.029;
    b1 = 0.985 * b1 + white * 0.032;
    b2 = 0.950 * b2 + white * 0.048;
    ch[i] = Math.max(-1, Math.min(1, (b0 + b1 + b2 + white * 0.14) * 1.1));
  }
  return buf;
}

function buildRainBuffer(c) {
  const len = Math.floor(c.sampleRate * 4);
  const fade = Math.min(2048, Math.floor(len * 0.05));
  const raw = new Float32Array(len + fade);
  // Paul Kellet warm pink-noise filter (no raw white hiss, loops without a gap)
  let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0;
  for (let i = 0; i < raw.length; i++) {
    const w = Math.random() * 2 - 1;
    b0 = 0.99886 * b0 + w * 0.0555179;
    b1 = 0.99332 * b1 + w * 0.0750759;
    b2 = 0.96900 * b2 + w * 0.1538520;
    b3 = 0.86650 * b3 + w * 0.3104856;
    b4 = 0.55000 * b4 + w * 0.5329522;
    b5 = -0.7616 * b5 - w * 0.0168980;
    raw[i] = Math.max(-1, Math.min(1, (b0 + b1 + b2 + b3 + b4 + b5) * 0.11));
  }
  const buf = c.createBuffer(1, len, c.sampleRate);
  const ch = buf.getChannelData(0);
  for (let i = 0; i < len; i++) {
    if (i < fade) {
      const k = i / fade;
      ch[i] = raw[i] * k + raw[len + i] * (1 - k);
    } else {
      ch[i] = raw[i];
    }
  }
  return buf;
}

function ensureCtx() {
  if (muted || silent) return null;
  if (typeof window === 'undefined') return null;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  try {
    if (!ctx) {
      ctx = new AC();
      const lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.value = 4600;
      lp.Q.value = 0.5;
      master = ctx.createGain();
      master.gain.value = 0.78;
      master.connect(lp);
      lp.connect(ctx.destination);
      noiseBuf = buildNoiseBuffer(ctx);
    }
    if (ctx.state !== 'running') {      // 아이폰은 전화가 오면 interrupted 상태로 변경
      ctx.resume().catch(() => {});
    }
    return ctx;
  } catch {
    return null;
  }
}

function safePlay(fn) {
  if (silent || muted) return;
  try {
    const c = ensureCtx();
    if (!c || !master) return;
    fn(c, c.currentTime);
  } catch {}
}

function tone(c, t0, {
  type = 'sine',
  freq = 440,
  toFreq = null,
  start = 0,
  dur = 0.15,
  gain = 0.1,
  attack = 0.012,
  lp = 2600,
  dest = master,
}) {
  const at = t0 + start;
  const osc = c.createOscillator();
  const filt = c.createBiquadFilter();
  const g = c.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(Math.max(20, freq), at);
  if (toFreq != null) {
    osc.frequency.exponentialRampToValueAtTime(Math.max(20, toFreq), at + dur);
  }
  filt.type = 'lowpass';
  filt.frequency.setValueAtTime(lp, at);
  filt.Q.value = 0.6;
  const peak = Math.max(0.0002, gain);
  const atk = Math.min(attack, dur * 0.45);
  g.gain.setValueAtTime(0.0001, at);
  g.gain.linearRampToValueAtTime(peak, at + atk);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  osc.connect(filt);
  filt.connect(g);
  g.connect(dest);
  osc.start(at);
  osc.stop(at + dur + 0.02);
}

function noise(c, t0, {
  start = 0,
  dur = 0.08,
  gain = 0.07,
  attack = 0.008,
  filter = 'bandpass',
  freq = 1200,
  toFreq = null,
  q = 1.4,
  dest = master,
}) {
  if (!noiseBuf) return;
  const at = t0 + start;
  const src = c.createBufferSource();
  src.buffer = noiseBuf;
  src.loop = true;
  const filt = c.createBiquadFilter();
  filt.type = filter;
  filt.frequency.setValueAtTime(Math.max(40, freq), at);
  if (toFreq != null) {
    filt.frequency.exponentialRampToValueAtTime(Math.max(40, toFreq), at + dur);
  }
  filt.Q.value = q;
  const g = c.createGain();
  const peak = Math.max(0.0002, gain);
  const atk = Math.min(attack, dur * 0.45);
  g.gain.setValueAtTime(0.0001, at);
  g.gain.linearRampToValueAtTime(peak, at + atk);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  src.connect(filt);
  filt.connect(g);
  g.connect(dest);
  const offset = Math.random() * Math.max(0.1, noiseBuf.duration - dur - 0.1);
  src.start(at, offset);
  src.stop(at + dur + 0.02);
}

function normalizeCookKind(kind) {
  const k = String(kind || 'stove').toLowerCase();
  if (k === 'boil') return 'boil';
  if (k === 'stir' || k === 'stove') return 'stove';
  if (k === 'grill') return 'grill';
  if (k === 'fry') return 'fry';
  if (k === 'steam') return 'steam';
  if (k === 'mix') return 'mix';
  if (k === 'dough' || k === 'shape' || k === 'roll' || k === 'pin') return 'dough';
  if (k === 'blend') return 'blend';
  if (k === 'oven' || k === 'bake') return 'oven';
  return 'stove';
}

function stopCook() {
  if (!activeLoop) return;
  const loop = activeLoop;
  activeLoop = null;
  try {
    loop.timers.forEach((id) => clearInterval(id));
    loop.timers.length = 0;
    if (ctx && loop.gain) {
      const now = ctx.currentTime;
      try {
        loop.gain.gain.cancelScheduledValues(now);
        loop.gain.gain.setValueAtTime(Math.max(0.0001, loop.gain.gain.value || 0.0001), now);
        loop.gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.14);
      } catch {}
    }
    const nodes = loop.nodes.slice();
    setTimeout(() => {
      for (const n of nodes) {
        try { if (typeof n.stop === 'function') n.stop(); } catch {}
        try { if (typeof n.disconnect === 'function') n.disconnect(); } catch {}
      }
      try { loop.gain && loop.gain.disconnect(); } catch {}
    }, 180);
  } catch {}
}

function startCookLoop(rawKind) {
  if (silent || muted) return;
  const kind = normalizeCookKind(rawKind);
  if (activeLoop && activeLoop.kind === kind) return;
  stopCook();
  safePlay((c, t0) => {
    const loopGain = c.createGain();
    loopGain.gain.setValueAtTime(0.0001, t0);
    loopGain.gain.linearRampToValueAtTime(1.0, t0 + 0.22);
    loopGain.connect(master);

    const nodes = [];
    const timers = [];

    const addBed = ({ filter = 'bandpass', freq = 1000, q = 1.0, gain = 0.05 }) => {
      if (!noiseBuf) return null;
      const src = c.createBufferSource();
      src.buffer = noiseBuf;
      src.loop = true;
      const f = c.createBiquadFilter();
      f.type = filter;
      f.frequency.setValueAtTime(freq, t0);
      f.Q.value = q;
      const g = c.createGain();
      g.gain.setValueAtTime(gain, t0);
      src.connect(f);
      f.connect(g);
      g.connect(loopGain);
      src.start(t0, Math.random() * 0.8);
      nodes.push(src, f, g);
      return { src, f, g };
    };

    const addTimer = (ms, cb) => {
      const id = setInterval(() => {
        if (silent || muted || !activeLoop || activeLoop.gain !== loopGain) return;
        try {
          if (ctx && ctx.state === 'running') cb(ctx, ctx.currentTime);
        } catch {}
      }, ms);
      timers.push(id);
    };

    if (kind === 'boil') {
      addBed({ filter: 'bandpass', freq: 520, q: 1.0, gain: 0.045 });
      addTimer(280, (ac, now) => {
        if (Math.random() < 0.25) return;
        const f = 210 + Math.random() * 140;
        tone(ac, now, { type: 'sine', freq: f, toFreq: f * 1.45, dur: 0.06, gain: 0.045, attack: 0.008, lp: 950, dest: loopGain });
      });
    } else if (kind === 'stove') {
      addBed({ filter: 'bandpass', freq: 1350, q: 0.9, gain: 0.05 });
      addTimer(260, (ac, now) => {
        if (Math.random() < 0.35) {
          const f = 240 + Math.random() * 120;
          tone(ac, now, { type: 'sine', freq: f, toFreq: f * 1.3, dur: 0.05, gain: 0.032, attack: 0.006, lp: 900, dest: loopGain });
        } else {
          noise(ac, now, { dur: 0.04, gain: 0.038, freq: 1900 + Math.random() * 900, q: 1.8, dest: loopGain });
        }
      });
    } else if (kind === 'grill') {
      addBed({ filter: 'bandpass', freq: 1950, q: 0.8, gain: 0.058 });
      addTimer(210, (ac, now) => {
        if (Math.random() < 0.2) return;
        noise(ac, now, { dur: 0.038, gain: 0.048, freq: 2400 + Math.random() * 1200, q: 1.9, dest: loopGain });
      });
    } else if (kind === 'fry') {
      addBed({ filter: 'bandpass', freq: 2150, q: 0.65, gain: 0.07 });
      addBed({ filter: 'bandpass', freq: 480, q: 1.1, gain: 0.035 });
      addTimer(160, (ac, now) => {
        noise(ac, now, { dur: 0.032, gain: 0.042, freq: 2700 + Math.random() * 1300, q: 1.7, dest: loopGain });
      });
    } else if (kind === 'steam') {
      const bed = addBed({ filter: 'bandpass', freq: 1850, q: 0.6, gain: 0.055 });
      if (bed) {
        const lfo = c.createOscillator();
        const lfoGain = c.createGain();
        lfo.frequency.setValueAtTime(0.42, t0);
        lfoGain.gain.setValueAtTime(0.016, t0);
        lfo.connect(lfoGain);
        lfoGain.connect(bed.g.gain);
        lfo.start(t0);
        nodes.push(lfo, lfoGain);
      }
    } else if (kind === 'mix') {
      let step = 0;
      addTimer(340, (ac, now) => {
        step++;
        noise(ac, now, { dur: 0.16, attack: 0.035, gain: 0.052, freq: step % 2 ? 520 : 680, toFreq: step % 2 ? 980 : 480, q: 1.3, dest: loopGain });
        if (step % 2 === 0) {
          tone(ac, now, { start: 0.05, type: 'sine', freq: 380 + Math.random() * 50, dur: 0.05, gain: 0.022, attack: 0.008, lp: 1100, dest: loopGain });
        }
      });
    } else if (kind === 'dough') {
      let step = 0;
      addTimer(370, (ac, now) => {
        step++;
        const v = 0.94 + Math.random() * 0.12;
        noise(ac, now, { dur: 0.11, attack: 0.02, gain: 0.058, filter: 'lowpass', freq: 680 * v, q: 0.9, dest: loopGain });
        tone(ac, now, { type: 'sine', freq: (step % 2 ? 120 : 105) * v, toFreq: 72 * v, dur: 0.075, gain: 0.055, attack: 0.006, lp: 320, dest: loopGain });
      });
    } else if (kind === 'blend') {
      const lp = c.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.setValueAtTime(420, t0);
      lp.connect(loopGain);
      const o1 = c.createOscillator();
      const o2 = c.createOscillator();
      const g1 = c.createGain();
      const g2 = c.createGain();
      o1.type = 'triangle';
      o1.frequency.setValueAtTime(112, t0);
      o2.type = 'sine';
      o2.frequency.setValueAtTime(168, t0);
      g1.gain.setValueAtTime(0.048, t0);
      g2.gain.setValueAtTime(0.024, t0);
      o1.connect(g1); g1.connect(lp);
      o2.connect(g2); g2.connect(lp);
      o1.start(t0); o2.start(t0);
      nodes.push(o1, o2, g1, g2, lp);
      addBed({ filter: 'bandpass', freq: 490, q: 1.4, gain: 0.042 });
    } else if (kind === 'oven') {
      const o = c.createOscillator();
      const g = c.createGain();
      const lp = c.createBiquadFilter();
      o.type = 'sine';
      o.frequency.setValueAtTime(98, t0);
      lp.type = 'lowpass';
      lp.frequency.setValueAtTime(240, t0);
      g.gain.setValueAtTime(0.024, t0);
      o.connect(lp); lp.connect(g); g.connect(loopGain);
      o.start(t0);
      nodes.push(o, lp, g);
      let tick = 0;
      addTimer(420, (ac, now) => {
        tick++;
        noise(ac, now, { dur: 0.02, attack: 0.003, gain: 0.034, freq: tick % 2 ? 1250 : 940, q: 3.0, dest: loopGain });
      });
    }

    activeLoop = { kind, gain: loopGain, nodes, timers };
  });
}

function teardownAmbience(fadeSec = 0.32) {
  if (!activeAmbience) return;
  const amb = activeAmbience;
  activeAmbience = null;
  try {
    amb.timers.forEach((id) => clearInterval(id));
    amb.timers.length = 0;
    if (ctx && amb.gain) {
      const now = ctx.currentTime;
      try {
        amb.gain.gain.cancelScheduledValues(now);
        amb.gain.gain.setValueAtTime(Math.max(0.0001, amb.gain.gain.value || 0.0001), now);
        amb.gain.gain.exponentialRampToValueAtTime(0.0001, now + fadeSec);
      } catch {}
    }
    const nodes = amb.nodes.slice();
    const waitMs = Math.round(fadeSec * 1000) + 50;
    const tid = setTimeout(() => {
      for (const n of nodes) {
        try { if (typeof n.stop === 'function') n.stop(); } catch {}
        try { if (typeof n.disconnect === 'function') n.disconnect(); } catch {}
      }
      try { amb.gain && amb.gain.disconnect(); } catch {}
    }, waitMs);
    if (tid && typeof tid.unref === 'function') tid.unref();
  } catch {}
}

function startAmbienceNodes() {
  if (silent || muted || activeAmbience) return;
  safePlay((c, t0) => {
    if (!rainBuf) rainBuf = buildRainBuffer(c);
    const ambGain = c.createGain();
    ambGain.gain.setValueAtTime(0.0001, t0);
    ambGain.gain.linearRampToValueAtTime(1.0, t0 + 1.4);
    ambGain.connect(master);

    const nodes = [];
    const timers = [];

    // 1) 멀리서 내리는 부드러운 밤비 (밴드패스 + 로우패스 이중 필터로 치찰음·고주파 0%)
    const rainSrc = c.createBufferSource();
    rainSrc.buffer = rainBuf;
    rainSrc.loop = true;
    const rainBp = c.createBiquadFilter();
    rainBp.type = 'bandpass';
    rainBp.frequency.setValueAtTime(520, t0);
    rainBp.Q.value = 0.55;
    const rainLp = c.createBiquadFilter();
    rainLp.type = 'lowpass';
    rainLp.frequency.setValueAtTime(1180, t0);
    rainLp.Q.value = 0.5;
    const rainGain = c.createGain();
    rainGain.gain.setValueAtTime(0.036, t0);
    rainSrc.connect(rainBp);
    rainBp.connect(rainLp);
    rainLp.connect(rainGain);
    rainGain.connect(ambGain);
    rainSrc.start(t0, Math.random() * Math.max(0.1, rainBuf.duration * 0.4));
    nodes.push(rainSrc, rainBp, rainLp, rainGain);

    // 아주 천천히 숨 쉬듯 일렁이는 빗줄기 LFO
    const lfo = c.createOscillator();
    const lfoGain = c.createGain();
    lfo.type = 'sine';
    lfo.frequency.setValueAtTime(0.09, t0);
    lfoGain.gain.setValueAtTime(0.007, t0);
    lfo.connect(lfoGain);
    lfoGain.connect(rainGain.gain);
    lfo.start(t0);
    nodes.push(lfo, lfoGain);

    // 2) 창밖에서 전해지는 아주 은은한 저음 실내 울림
    const roomSrc = c.createBufferSource();
    roomSrc.buffer = rainBuf;
    roomSrc.loop = true;
    const roomLp = c.createBiquadFilter();
    roomLp.type = 'lowpass';
    roomLp.frequency.setValueAtTime(210, t0);
    roomLp.Q.value = 0.65;
    const roomGain = c.createGain();
    roomGain.gain.setValueAtTime(0.028, t0);
    roomSrc.connect(roomLp);
    roomLp.connect(roomGain);
    roomGain.connect(ambGain);
    roomSrc.start(t0, Math.max(0, rainBuf.duration * 0.5));
    nodes.push(roomSrc, roomLp, roomGain);

    // 3) 간헐적 처마·창가 미세 빗방울 (부드러운 중저역만, 고주파 없음)
    const dropTimer = setInterval(() => {
      if (silent || muted || !activeAmbience || activeAmbience.gain !== ambGain) return;
      try {
        if (!ctx || ctx.state !== 'running') return;
        if (Math.random() > 0.42) return;
        const now = ctx.currentTime;
        if (Math.random() < 0.25) {
          const f = 420 + Math.random() * 210;
          tone(ctx, now, {
            type: 'sine',
            freq: f,
            toFreq: f * 0.86,
            dur: 0.048,
            gain: 0.007 + Math.random() * 0.005,
            attack: 0.006,
            lp: 1050,
            dest: ambGain,
          });
        } else {
          noise(ctx, now, {
            dur: 0.02 + Math.random() * 0.015,
            attack: 0.004,
            gain: 0.008 + Math.random() * 0.008,
            filter: 'bandpass',
            freq: 620 + Math.random() * 440,
            q: 2.2,
            dest: ambGain,
          });
        }
      } catch {}
    }, 480);
    timers.push(dropTimer);

    activeAmbience = { gain: ambGain, nodes, timers };
  });
}

function ambienceStart() {
  if (silent) return;
  ambienceWanted = true;
  if (muted) return;
  if (typeof document !== 'undefined' && document.hidden) return;
  startAmbienceNodes();
}

function ambienceStop() {
  ambienceWanted = false;
  teardownAmbience(0.32);
}

function setMuted(flag) {
  const next = !!flag;
  if (muted === next) return muted;
  muted = next;
  writeMuted(muted);
  if (muted) {
    stopCook();
    teardownAmbience(0.18);
  }
  if (ctx && master) {
    try {
      const now = ctx.currentTime;
      master.gain.cancelScheduledValues(now);
      master.gain.setValueAtTime(Math.max(0.0001, master.gain.value || 0.0001), now);
      master.gain.linearRampToValueAtTime(muted ? 0.0001 : 0.78, now + 0.06);
    } catch {}
  }
  if (!muted && ambienceWanted && !silent && !(typeof document !== 'undefined' && document.hidden)) {
    startAmbienceNodes();
  }
  muteListeners.forEach((fn) => {
    try { fn(muted); } catch {}
  });
  return muted;
}

function unlock() {
  if (muted || silent) return;
  const c = ensureCtx();
  if (c && ambienceWanted && !activeAmbience && !(typeof document !== 'undefined' && document.hidden)) {
    startAmbienceNodes();
  }
}

if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
  const onFirstGesture = () => {
    unlock();
    if (ctx && ctx.state === 'running') {
      for (const ev of ['pointerdown', 'keydown', 'touchstart', 'click']) {
        window.removeEventListener(ev, onFirstGesture, true);
      }
    }
  };
  for (const ev of ['pointerdown', 'keydown', 'touchstart', 'click']) {
    window.addEventListener(ev, onFirstGesture, { capture: true, passive: true });
  }
  window.addEventListener('pagehide', () => {
    stopCook();
    teardownAmbience(0.12);
  });
  window.addEventListener('pageshow', () => {
    if (ambienceWanted && !muted && !silent && !(typeof document !== 'undefined' && document.hidden)) {
      startAmbienceNodes();
    }
  });
  if (typeof document !== 'undefined' && typeof document.addEventListener === 'function') {
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        stopCook();
        teardownAmbience(0.18);
      } else if (ambienceWanted && !muted && !silent) {
        startAmbienceNodes();
      }
    });
  }
}

export const sound = {
  get silent() {
    return silent;
  },
  set silent(flag) {
    silent = !!flag;
  },

  withSilent(fn) {
    const prev = silent;
    silent = true;
    try {
      return fn();
    } finally {
      silent = prev;
    }
  },

  isMuted() {
    return muted;
  },

  setMuted,

  toggleMute() {
    return setMuted(!muted);
  },

  onMuteChange(fn) {
    muteListeners.add(fn);
    return () => muteListeners.delete(fn);
  },

  unlock,

  activeCookKind() {
    return activeLoop ? activeLoop.kind : null;
  },

  // 심야식당 잔잔한 밤비 앰비언스 시작/정지
  ambienceStart,
  ambienceStop,

  isAmbienceActive() {
    return !!activeAmbience;
  },

  // 입장: 나무 문 열리는 느낌 + 맑고 따뜻한 작은 문종 소리
  door() {
    safePlay((c, t0) => {
      noise(c, t0, { start: 0, dur: 0.24, attack: 0.03, gain: 0.13, freq: 270, toFreq: 145, q: 1.2 });
      tone(c, t0, { start: 0.02, type: 'triangle', freq: 128, toFreq: 78, dur: 0.09, gain: 0.09, attack: 0.008, lp: 480 });
      // 작은 문종 두 음 (E5 -> B5)
      tone(c, t0, { start: 0.14, type: 'sine', freq: 659.25, dur: 0.62, gain: 0.085, attack: 0.01, lp: 2800 });
      tone(c, t0, { start: 0.14, type: 'sine', freq: 1318.5, dur: 0.36, gain: 0.022, attack: 0.008, lp: 3200 });
      tone(c, t0, { start: 0.24, type: 'sine', freq: 987.77, dur: 0.85, gain: 0.08, attack: 0.01, lp: 2800 });
      tone(c, t0, { start: 0.24, type: 'triangle', freq: 493.88, dur: 0.52, gain: 0.032, attack: 0.012, lp: 1800 });
    });
  },

  // 기분 적기 / 주문 확정: 부드러운 펜·나무 버튼 소리
  send() {
    safePlay((c, t0) => {
      noise(c, t0, { start: 0, dur: 0.045, attack: 0.006, gain: 0.048, freq: 1400, q: 1.6 });
      tone(c, t0, { start: 0, type: 'triangle', freq: 440, dur: 0.09, gain: 0.085, attack: 0.006, lp: 1600 });
      tone(c, t0, { start: 0.055, type: 'sine', freq: 587.33, dur: 0.16, gain: 0.085, attack: 0.008, lp: 2000 });
    });
  },

  // 메뉴 선택 / 가벼운 나무 클릭
  pick() {
    safePlay((c, t0) => {
      tone(c, t0, { start: 0, type: 'triangle', freq: 470, toFreq: 540, dur: 0.075, gain: 0.09, attack: 0.006, lp: 1500 });
      noise(c, t0, { start: 0, dur: 0.024, attack: 0.003, gain: 0.038, freq: 1100, q: 2.2 });
    });
  },

  // 칼질 도마 톡톡
  chop() {
    if (silent || muted) return;
    const nowMs = typeof performance !== 'undefined' ? performance.now() : Date.now();
    if (nowMs - lastChopAt < 90) return;
    lastChopAt = nowMs;
    safePlay((c, t0) => {
      const v = 0.92 + Math.random() * 0.16;
      tone(c, t0, { start: 0, type: 'triangle', freq: 185 * v, toFreq: 102 * v, dur: 0.055, gain: 0.135, attack: 0.004, lp: 640 });
      noise(c, t0, { start: 0, dur: 0.032, attack: 0.003, gain: 0.105, freq: 1050 * v, q: 2.3 });
    });
  },

  // 기구별 잔잔한 조리 루프 시작/전환
  cook(kind) {
    startCookLoop(kind);
  },

  // 조리 루프 부드럽게 정지
  stopCook,

  // 오븐 따뜻한 타이머 딩
  ding() {
    safePlay((c, t0) => {
      tone(c, t0, { start: 0, type: 'sine', freq: 1046.5, dur: 0.85, gain: 0.085, attack: 0.006, lp: 3000 });
      tone(c, t0, { start: 0, type: 'sine', freq: 523.25, dur: 0.62, gain: 0.042, attack: 0.008, lp: 2000 });
      tone(c, t0, { start: 0, type: 'sine', freq: 2093.0, dur: 0.34, gain: 0.016, attack: 0.006, lp: 3400 });
    });
  },

  // 담기: 부드러운 도자기·국자 소리
  plate() {
    safePlay((c, t0) => {
      tone(c, t0, { start: 0, type: 'triangle', freq: 240, toFreq: 190, dur: 0.06, gain: 0.042, attack: 0.006, lp: 700 });
      tone(c, t0, { start: 0.01, type: 'sine', freq: 523.25, dur: 0.13, gain: 0.068, attack: 0.008, lp: 2200 });
      tone(c, t0, { start: 0.055, type: 'sine', freq: 783.99, dur: 0.2, gain: 0.062, attack: 0.008, lp: 2400 });
    });
  },

  // 서빙: 나무 쟁반과 그릇 내려놓는 소리
  serve() {
    safePlay((c, t0) => {
      noise(c, t0, { start: 0, dur: 0.15, attack: 0.02, gain: 0.068, freq: 520, toFreq: 310, q: 1.1 });
      tone(c, t0, { start: 0.12, type: 'triangle', freq: 136, toFreq: 80, dur: 0.1, gain: 0.125, attack: 0.006, lp: 420 });
      tone(c, t0, { start: 0.15, type: 'sine', freq: 659.25, dur: 0.15, gain: 0.052, attack: 0.006, lp: 2200 });
      tone(c, t0, { start: 0.15, type: 'sine', freq: 987.77, dur: 0.11, gain: 0.026, attack: 0.006, lp: 2600 });
    });
  },

  // 먹기: 한 입 먹는 부드러운 소리
  bite() {
    safePlay((c, t0) => {
      noise(c, t0, { start: 0, dur: 0.05, attack: 0.006, gain: 0.062, freq: 780, q: 1.5 });
      tone(c, t0, { start: 0.02, type: 'triangle', freq: 260, toFreq: 340, dur: 0.08, gain: 0.055, attack: 0.008, lp: 920 });
      noise(c, t0, { start: 0.075, dur: 0.055, attack: 0.006, gain: 0.052, freq: 1080, q: 1.6 });
    });
  },

  // 영수증 나오는 종이 소리
  receipt() {
    safePlay((c, t0) => {
      for (let i = 0; i < 5; i++) {
        noise(c, t0, {
          start: i * 0.078,
          dur: 0.062,
          attack: 0.008,
          gain: 0.052,
          freq: 1850 + (i % 2) * 350,
          q: 1.2,
        });
      }
      noise(c, t0, { start: 0.4, dur: 0.11, attack: 0.01, gain: 0.058, freq: 1450, toFreq: 880, q: 1.1 });
    });
  },

  // 간직하기: 따뜻한 회상 화음 (Fmaj9 아르페지오)
  keep() {
    safePlay((c, t0) => {
      const notes = [349.23, 440.0, 523.25, 659.25, 783.99];
      notes.forEach((freq, i) => {
        const start = i * 0.072;
        tone(c, t0, { start, type: 'triangle', freq, dur: 0.92, gain: 0.065, attack: 0.016, lp: 2100 });
        tone(c, t0, { start, type: 'sine', freq, dur: 1.12, gain: 0.042, attack: 0.02, lp: 2400 });
      });
    });
  },

  // 게시판 쪽지 붙이기: 종이 + 코르크 보드 핀 소리
  note() {
    safePlay((c, t0) => {
      noise(c, t0, { start: 0, dur: 0.075, attack: 0.01, gain: 0.062, freq: 1750, q: 1.3 });
      tone(c, t0, { start: 0.07, type: 'triangle', freq: 170, toFreq: 94, dur: 0.06, gain: 0.105, attack: 0.005, lp: 480 });
      noise(c, t0, { start: 0.072, dur: 0.022, attack: 0.003, gain: 0.048, freq: 2200, q: 2.2 });
      tone(c, t0, { start: 0.09, type: 'sine', freq: 783.99, dur: 0.22, gain: 0.052, attack: 0.008, lp: 2200 });
    });
  },
};

export default sound;
