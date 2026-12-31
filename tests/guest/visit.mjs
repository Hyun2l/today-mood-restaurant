// 손님 한 명의 식당 방문 시험. 보이지 않는 Chrome으로 접속, 한 줄 적기, 식사, 영수증 보관까지 진행.
// 화면이 바뀔 때마다 그림과 글(log.txt)을 폴더에 저장. 사용법은 같은 폴더의 README.md 참고. Node 22 이상.
//   node tests/guest/visit.mjs <남길 폴더> <손님 이름> "<오늘 한 줄>" ["<영수증에 적을 한 줄>"]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const [, , folder, guest, line, diary = ''] = process.argv;
if (!folder || !guest || !line) {
  console.error('쓰는 법: node tests/guest/visit.mjs <남길 폴더> <손님 이름> "<오늘 한 줄>" ["<영수증에 적을 한 줄>"]');
  process.exit(2);
}
const env = process.env;
const [width, height] = (env.SIZE || '1280,720').split(',').map(Number);
const site = env.URL || 'http://127.0.0.1:8799/';

function findChrome() {
  const home = os.homedir(), names = ['Google Chrome for Testing', 'chrome-headless-shell', 'headless_shell', 'chrome', 'chrome.exe', 'chrome-headless-shell.exe'];
  const store = [path.join(home, 'Library/Caches/ms-playwright'), path.join(home, '.cache/ms-playwright'), path.join(env.LOCALAPPDATA || home, 'ms-playwright')].find(place => fs.existsSync(place));
  const kept = store ? fs.readdirSync(store, { recursive: true, withFileTypes: true }).filter(file => file.isFile() && names.includes(file.name)).map(file => path.join(file.parentPath, file.name)).sort() : [];
  const programs = [env.PROGRAMFILES, env['PROGRAMFILES(X86)'], env.LOCALAPPDATA].filter(Boolean);
  const places = [
    env.CHROME,
    ...kept,        // Playwright가 받아 둔 Chrome 우선 사용 (평소 쓰는 Chrome은 맥에서 30초쯤 뒤 스스로 꺼진 적 있음)
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    path.join(home, 'Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    ...programs.flatMap(root => [path.join(root, 'Google/Chrome/Application/chrome.exe'), path.join(root, 'Microsoft/Edge/Application/msedge.exe')]),
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  ];
  const found = places.find(place => place && fs.existsSync(place));
  if (!found) {
    console.error('Chrome을 찾지 못했습니다. npx playwright install chromium으로 받거나, CHROME=<실행 파일 위치>를 앞에 붙여 주세요.');
    process.exit(2);
  }
  return found;
}

const nap = ms => new Promise(done => setTimeout(done, ms));

// ---------- 브라우저 열기 ----------
fs.mkdirSync(folder, { recursive: true });
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'guest-'));        // 원래 쓰던 Chrome의 기록과 분리
const chrome = spawn(findChrome(), ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, `--window-size=${width},${height}`,
  '--no-first-run', '--enable-gpu', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : []), 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const opened = await new Promise((done, fail) => {
  let text = '';
  chrome.stderr.on('data', part => { text += part; const found = text.match(/ws:\/\/\S+/); if (found) done(found[0]); });
  chrome.on('exit', () => fail(new Error('Chrome이 바로 닫혔습니다.\n' + text.slice(-500))));
  chrome.on('error', fail);
});
const tabs = await (await fetch(`http://127.0.0.1:${new URL(opened).port}/json`)).json();
const socket = new WebSocket(tabs.find(tab => tab.type === 'page').webSocketDebuggerUrl);
await new Promise(done => { socket.onopen = done; });

let number = 0;
const waiting = {}, errors = [];
socket.onmessage = event => {
  const message = JSON.parse(event.data);
  if (message.id) waiting[message.id]?.(message);
  else if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.exception?.description || message.params.exceptionDetails.text);
};
let gone = false;
socket.onclose = () => { gone = true; for (const answer of Object.values(waiting)) answer(null); };        // Chrome이 도중에 꺼지면 중단 사실 표시 (응답을 기다리다 조용히 끝나는 것 방지)
const command = async (method, params = {}) => {
  const answer = gone ? null : await new Promise(done => { waiting[++number] = done; socket.send(JSON.stringify({ id: number, method, params })); });
  if (!answer) throw new Error('Chrome이 도중에 꺼졌다');
  return answer;
};
const run = async code => (await command('Runtime.evaluate', { expression: `(async()=>{${code}})()`, awaitPromise: true, returnByValue: true })).result?.result?.value;

// ---------- 보고 적기 ----------
const began = Date.now();
let shots = 0, shotAt = 0, watching = true;
function write(text) {
  const row = `${String(Math.round((Date.now() - began) / 1000)).padStart(3)}초 ${text}`;
  console.log(row);
  fs.appendFileSync(path.join(folder, 'log.txt'), row + '\n');
}
async function shoot() {
  const name = `${String(++shots).padStart(3, '0')}.jpg`;
  const picture = (await command('Page.captureScreenshot', { format: 'jpeg', quality: 80 })).result.data;
  fs.writeFileSync(path.join(folder, name), Buffer.from(picture, 'base64'));
  shotAt = Date.now();
  return name;
}
async function watch() {        // 글이 다 나온 화면마다, 글이 그대로여도 4초마다 한 장
  let before = '', written = '';
  while (watching) {
    const text = ((await run('return document.body.innerText')) || '').replace(/\s*\n+\s*/g, ' | ').trim();
    if (text === before && text !== written) { written = text; write(`[${await shoot()}] ${text.slice(0, 600)}`); }
    else if (Date.now() - shotAt > 4000) write(`[${await shoot()}] (그대로)`);
    before = text;
    await nap(350);
  }
}

// ---------- 손님이 하는 일 ----------
const seen = selector => run(`const e=document.querySelector(${JSON.stringify(selector)});if(!e||e.hidden)return false;
  const style=getComputedStyle(e);return style.visibility!=='hidden'&&style.display!=='none'&&e.getBoundingClientRect().width>0`);
const click = selector => run(`document.querySelector(${JSON.stringify(selector)}).click()`);
const fill = (selector, text) => run(`const e=document.querySelector(${JSON.stringify(selector)});if(e){e.value=${JSON.stringify(text)};e.dispatchEvent(new Event('input',{bubbles:true}))}`);
const canWrite = async () => await seen('#mood') && await seen('#tell') && await run("return !document.querySelector('#mood').disabled");
const cooking = () => seen('#skip');
const menuOpen = () => run("return !!document.querySelector('#order.chosen #menu button')");        // 메뉴판이 없는 버전에서는 항상 false
async function until(check, seconds, what) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await nap(250)) if (await check()) return;
  throw new Error(`${seconds}초를 기다려도 '${what}'에 이르지 못했다`);
}
async function tell(text) {
  await nap(1500);
  await fill('#mood', text);
  await nap(600);
  await shoot();
  await click('#tell');
  write(`>> 적었다: ${text}`);
  await nap(1500);
  await until(async () => await cooking() || await menuOpen() || await canWrite(), 110, '주인장의 답');
}

async function visit() {
  if (env.LATER) {
    await click('#backdoor');
    await nap(500);
    await run("[...document.querySelectorAll('button')].find(b=>b.textContent==='하루 뒤로').click()");
    await nap(1200);
    write('>> 하루 뒤로');
  }
  await click('#enter');
  write('>> 들어간다');
  await until(canWrite, 60, '한 줄 적기');
  await tell(line);
  if (env.REPLY && !await cooking() && !await menuOpen()) await tell(env.REPLY);
  if (await menuOpen()) {
    await nap(2500);
    write('>> 주인장 추천을 주문한다');
    await click('#tell');
  }
  if (!await cooking() && await canWrite()) return write('!! 요리가 나오지 않고 다시 묻는다. 되물은 것이면 REPLY로 대답을 준다');
  await until(cooking, 60, '조리');
  write('>> 조리 시작');
  if (env.SKIP) { await nap(3000); await click('#skip'); }
  await until(() => run("return document.querySelector('#talk').classList.contains('ready')"), 150, '먹는다');
  await nap(2000);
  await click('#eat');
  write('>> 먹는다');
  await until(() => seen('#keep'), 150, '영수증');
  await nap(4000);
  if (env.LEAVE) { await click('#leave'); write('>> 간직하지 않고 나간다'); }
  else { await fill('#diary', diary); await nap(500); await click('#keep'); write(`>> 간직한다: ${diary}`); }
  await nap(5000);
}

let failed = false;
try {
  await command('Runtime.enable');
  await command('Page.enable');
  await command('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 500 });
  await command('Page.navigate', { url: `${site}?guest=${encodeURIComponent(guest)}` });
  await until(() => run('return !!window.__ok'), 60, '첫 화면');
  await nap(1500);
  const watcher = watch().catch(error => error);          // 오류 원인은 아래 visit()에서 표시
  try { await visit(); } finally { watching = false; await watcher; }
} catch (error) {
  failed = true;
  write(`!! 멈춤: ${error.message}`);
} finally {
  write(`끝. 화면 오류 ${errors.length}개 ${errors.join(' / ')}`);
  chrome.removeAllListeners('exit');
  chrome.kill();
}
process.exit(failed || errors.length ? 1 : 0);
