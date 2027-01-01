/* 손님 화면 소리. 실제로 녹음한 소리(sounds/)를 장면에 맞춰 재생. 녹음이 나온 곳은 sounds/README.md. */

const STORAGE_KEY = 'diner_muted';

// 장면마다 재생할 파일. 여럿이면 차례로 바꿔 같은 소리의 반복 방지
const CLIPS = {
  door: ['enter'],
  send: ['send'],
  pick: ['pick1', 'pick2'],
  chop: ['chop1', 'chop2', 'chop3', 'chop4', 'chop5'],
  ding: ['ding'],
  plate: ['plate1', 'plate2', 'plate3'],
  serve: ['serve'],
  bite: ['bite'],
  receipt: ['receipt'],
  keep: ['keep'],
  note: ['note'],
};

// 이어서 되풀이하는 소리와 한 바퀴의 길이(초)
const LOOPS = { night: 24, boil: 9, stove: 11, grill: 10, fry: 5.6, steam: 11.5, mix: 5.6, dough: 4.6, blend: 4.2, oven: 9.5652 };
// 녹음별 음량 보정. 튀는 타격음과 영수증 인쇄음을 눌러 도트 심야 식당 분위기에 맞춤
const GAIN = {
  night: 1,
  boil: 0.76, stove: 0.74, grill: 0.74, fry: 0.72, steam: 0.76, mix: 0.82, dough: 0.9, blend: 0.72, oven: 0.85,
  door: 0.78, send: 0.78, pick: 0.68, chop: 0.58, ding: 0.8, plate: 0.65, serve: 0.68, bite: 0.82, receipt: 0.55, keep: 0.66, note: 0.62,
};
const LEAD = 0.2;        // 되풀이 파일의 앞뒤에 덧댄 길이. 압축하며 생기는 빈틈이 이음매에 들리지 않게 함
const LATE = 400;        // 이보다 늦게(밀리초) 준비된 효과음은 장면이 지났으므로 재생 생략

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
let decoder = null;
let muted = readMuted();
let silent = false;
let lastChopAt = 0;
let activeLoop = null;        // 조리 소리 { kind, loop }
let activeAmbience = null;    // 눈 오는 밤 소리
let ambienceWanted = false;
const loaded = new Map();     // 파일 이름 → { buffer, ready }
const turns = new Map();      // 장면 → 다음에 재생할 순서
const muteListeners = new Set();

const hidden = () => typeof document !== 'undefined' && document.hidden;
const nowMs = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());

function ensureCtx() {
  if (muted || silent) return null;
  if (typeof window === 'undefined') return null;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  try {
    if (!ctx) {
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 1;
      master.connect(ctx.destination);
    }
    if (ctx.state !== 'running') {      // 아이폰은 전화가 오면 interrupted 상태로 변경
      ctx.resume().catch(() => {});
    }
    return ctx;
  } catch {
    return null;
  }
}

// 첫 클릭 전에도 풀어 둘 수 있도록, 소리를 내지 않는 OfflineAudioContext로 변환
function decode(bytes) {
  const Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  if (!decoder && Offline) decoder = new Offline(1, 1, 44100);
  return (decoder || ctx).decodeAudioData(bytes);
}

function load(name) {
  const had = loaded.get(name);
  if (had) return had;
  const clip = { buffer: null, ready: null };
  loaded.set(name, clip);
  clip.ready = (async () => {
    const answer = await fetch(new URL(`./sounds/${name}.mp3`, import.meta.url));
    if (!answer.ok) throw new Error(`${answer.status} ${name}`);
    clip.buffer = await decode(await answer.arrayBuffer());
    return clip.buffer;
  })().catch(() => {      // 소리를 못 받아도 식당은 그대로 진행. 다음에 부를 때 다시 요청
    loaded.delete(name);
    return null;
  });
  return clip;
}

function loadAll() {
  if (muted || typeof window === 'undefined' || typeof fetch !== 'function') return;
  if (!window.AudioContext && !window.webkitAudioContext) return;
  for (const name of [...Object.values(CLIPS).flat(), ...Object.keys(LOOPS)]) load(name);
}

function whenReady(name, use) {
  const clip = load(name);
  if (clip.buffer) use(clip.buffer);
  else clip.ready.then((buffer) => { if (buffer) use(buffer); }).catch(() => {});
}

function play(kind, spread = 0) {
  if (silent || muted) return;
  try {
    const c = ensureCtx();
    if (!c || !master) return;
    const names = CLIPS[kind];
    const turn = turns.get(kind) || 0;
    turns.set(kind, turn + 1);
    const asked = nowMs();
    whenReady(names[turn % names.length], (buffer) => {
      if (muted || nowMs() - asked > LATE) return;
      const src = c.createBufferSource();
      const gain = c.createGain();
      src.buffer = buffer;
      src.playbackRate.value = 1 + (Math.random() * 2 - 1) * spread;      // 같은 소리도 칠 때마다 조금씩 다르게
      gain.gain.value = GAIN[kind] ?? 1;
      src.connect(gain);
      gain.connect(master);
      src.start();
    });
  } catch {}
}

function startLoop(name, fadeIn) {
  const c = ensureCtx();
  if (!c || !master) return null;
  const gain = c.createGain();
  gain.gain.setValueAtTime(0.0001, c.currentTime);
  gain.connect(master);
  const loop = { gain, src: null, over: false };
  whenReady(name, (buffer) => {
    if (loop.over) return;
    const src = c.createBufferSource();
    src.buffer = buffer;
    src.loop = true;
    src.loopStart = LEAD;
    src.loopEnd = LEAD + LOOPS[name];
    src.connect(gain);
    gain.gain.setValueAtTime(0.0001, c.currentTime);
    gain.gain.linearRampToValueAtTime(GAIN[name] ?? 1, c.currentTime + fadeIn);
    src.start(0, LEAD + Math.random() * LOOPS[name]);
    loop.src = src;
  });
  return loop;
}

function endLoop(loop, fadeOut) {
  if (!loop || loop.over) return;
  loop.over = true;
  try {
    const now = ctx.currentTime;
    loop.gain.gain.cancelScheduledValues(now);
    loop.gain.gain.setValueAtTime(Math.max(0.0001, loop.gain.gain.value || 0.0001), now);
    loop.gain.gain.exponentialRampToValueAtTime(0.0001, now + fadeOut);
  } catch {}
  const timer = setTimeout(() => {
    try { loop.src && loop.src.stop(); } catch {}
    try { loop.src && loop.src.disconnect(); } catch {}
    try { loop.gain.disconnect(); } catch {}
  }, Math.round(fadeOut * 1000) + 50);
  if (timer && typeof timer.unref === 'function') timer.unref();
}

function cookKind(kind) {
  const k = String(kind || 'stove').toLowerCase();
  if (k === 'shape' || k === 'roll' || k === 'pin') return 'dough';
  if (k === 'bake') return 'oven';
  return k !== 'night' && k in LOOPS ? k : 'stove';
}

function stopCook() {
  if (!activeLoop) return;
  endLoop(activeLoop.loop, 0.18);
  activeLoop = null;
}

function startCook(rawKind) {
  if (silent || muted) return;
  const kind = cookKind(rawKind);
  if (activeLoop && activeLoop.kind === kind) return;
  stopCook();
  const loop = startLoop(kind, 0.25);
  if (loop) activeLoop = { kind, loop };
}

function stopNight(fadeOut = 0.5) {
  endLoop(activeAmbience, fadeOut);
  activeAmbience = null;
}

function startNight() {
  if (silent || muted || activeAmbience) return;
  activeAmbience = startLoop('night', 2.2);
}

function ambienceStart() {
  if (silent) return;
  ambienceWanted = true;
  if (!hidden()) startNight();
}

function ambienceStop() {
  ambienceWanted = false;
  stopNight();
}

function resumeNight() {
  if (ambienceWanted && !hidden()) startNight();
}

function setMuted(flag) {
  const next = !!flag;
  if (muted === next) return muted;
  muted = next;
  writeMuted(muted);
  if (muted) {
    stopCook();
    stopNight(0.18);
  } else {
    loadAll();
  }
  if (ctx && master) {
    try {
      const now = ctx.currentTime;
      master.gain.cancelScheduledValues(now);
      master.gain.setValueAtTime(Math.max(0.0001, master.gain.value || 0.0001), now);
      master.gain.linearRampToValueAtTime(muted ? 0.0001 : 1, now + 0.06);
    } catch {}
  }
  resumeNight();
  muteListeners.forEach((fn) => {
    try { fn(muted); } catch {}
  });
  return muted;
}

function unlock() {
  if (muted || silent) return;
  if (ensureCtx()) resumeNight();
}

if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
  loadAll();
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
    stopNight(0.12);
  });
  window.addEventListener('pageshow', resumeNight);
  if (typeof document !== 'undefined' && typeof document.addEventListener === 'function') {
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        stopCook();
        stopNight(0.18);
      } else {
        resumeNight();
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

  isMuted: () => muted,
  setMuted,
  toggleMute: () => setMuted(!muted),
  onMuteChange(fn) {
    muteListeners.add(fn);
    return () => muteListeners.delete(fn);
  },
  unlock,

  // 눈 오는 밤: 멀리서 낮게 부는 바람
  ambienceStart,
  ambienceStop,
  isAmbienceActive: () => !!activeAmbience,

  // 조리 기구마다 다른 소리
  cook: startCook,
  stopCook,
  activeCookKind: () => (activeLoop ? activeLoop.kind : null),

  door: () => play('door'),             // 나무 문, 문에 달린 종
  send: () => play('send', 0.04),       // 연필로 한 줄 적기
  pick: () => play('pick', 0.05),       // 나무 탁자 두드리기
  chop() {                              // 도마 위 칼질
    const now = nowMs();
    if (silent || muted || now - lastChopAt < 90) return;
    lastChopAt = now;
    play('chop', 0.06);
  },
  ding: () => play('ding'),             // 오븐이 다 됐다는 종
  plate: () => play('plate', 0.05),     // 그릇에 담기
  serve: () => play('serve'),           // 그릇 내려놓기
  bite: () => play('bite', 0.04),       // 숟가락이 그릇에 닿기
  receipt: () => play('receipt'),       // 영수증 인쇄하고, 끝에 작은 종
  keep: () => play('keep'),             // 영수증을 뜯고, 장난감 글로켄슈필
  note: () => play('note', 0.04),       // 쪽지를 압정으로 꽂기
};

export default sound;
