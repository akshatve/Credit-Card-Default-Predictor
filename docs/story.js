// The customer view: one square per locked test customer.
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const whole = (v) => Math.round(v).toLocaleString("en-US");
const nt = (v) => (v < 0 ? "−" : "") + "NT$" + whole(Math.abs(v));

const C = CUSTOMERS, N = C.risk.length;
const every = [...Array(N).keys()];
const bad = every.map((i) => C.defaulted[i] === "1");
const isLate = every.map((i) => +C.status[i][0] >= 2);
const badFirst = (ids) => [...ids.filter((i) => bad[i]), ...ids.filter((i) => !bad[i])];
const quiet = every.filter((i) => !isLate[i]), late = every.filter((i) => isLate[i]);
const byRisk = [...quiet].sort((a, b) => C.risk[b] - C.risk[a]);
const tenths = [...Array(10).keys()].map((k) => // same split sizes as numpy.array_split
  { const q = Math.floor(byRisk.length / 10), r = byRisk.length % 10, s = k * q + Math.min(k, r); return byRisk.slice(s, s + q + (k < r)); });
const rate = (ids) => ids.filter((i) => bad[i]).length / ids.length;

const COST = 500, SAVED = 0.1;
const callOrder = [...every].sort((a, b) => C.risk[b] * C.balance[b] - C.risk[a] * C.balance[a]);
const net = [0], hits = [0];
callOrder.forEach((i, k) => {
  net.push(net[k] - COST + (bad[i] ? SAVED * C.balance[i] : 0));
  hits.push(hits[k] + bad[i]);
});
const modelCalls = callOrder.filter((i) => C.risk[i] * C.balance[i] * SAVED > COST).length;

const facts = { all: whole(N), bad: whole(bad.filter(Boolean).length), badLate: whole(late.filter((i) => bad[i]).length),
  badQuiet: whole(quiet.filter((i) => bad[i]).length), top: Math.round(rate(tenths[0]) * 100) + "%", low: Math.round(rate(tenths[9]) * 100) + "%" };
for (const el of document.querySelectorAll("[data-n]")) el.textContent = facts[el.dataset.n];

const canvas = document.getElementById("field"), ctx = canvas.getContext("2d");
const from = new Float32Array(N * 2), pos = new Float32Array(N * 2), to = new Float32Array(N * 2);
const tone = new Uint8Array(N); // 0 calm, 1 red, 2 faded calm, 3 faded red
const TONES = ["#a9bfe6", "#e5483b", "#e6ecf6", "#f6c5c0"];
let W, H, box, dot = 4, scene = 2, labels = [], started = 0, moving = false, calls = modelCalls;

function layout() {
  const put = (ids, x, bottom, cols, pitch) => ids.forEach((i, k) => {
    to[i * 2] = x + (k % cols) * pitch;
    to[i * 2 + 1] = bottom - (Math.floor(k / cols) + 1) * pitch;
  });
  tone.fill(0);
  labels = [];
  const { x, y, w, h } = box, bottom = y + h;
  if (scene === 1) {
    const pitch = Math.sqrt((w * h) / N) * 0.97, cols = Math.floor(w / pitch);
    dot = pitch * 0.8;
    put(every, x, bottom, cols, pitch);
    every.forEach((i) => (tone[i] = bad[i] ? 1 : 0));
  } else if (scene === 2) {
    const gap = w * 0.08, half = (w - gap) / 2;
    const pitch = Math.min(Math.sqrt((half * h) / quiet.length) * 0.97, half / 30), cols = Math.floor(half / pitch);
    dot = pitch * 0.8;
    [[late, x, "Already late"], [quiet, x + half + gap, "Not late"]].forEach(([ids, left, name]) => {
      put(badFirst(ids), left, bottom, cols, pitch);
      labels.push([name, left, bottom + 24], [`${whole(ids.length)} people`, left, bottom + 44, 1]);
    });
    every.forEach((i) => (tone[i] = bad[i] ? 1 : 0));
  } else if (scene === 3) {
    const step = w / 10, pitch = Math.min(Math.sqrt((step * 0.86 * h) / tenths[0].length) * 0.97, (step * 0.86) / 4);
    const cols = Math.max(4, Math.floor((step * 0.86) / pitch));
    dot = pitch * 0.8;
    tenths.forEach((ids, k) => {
      put(badFirst(ids), x + k * step, bottom, cols, pitch);
      labels.push([Math.round(rate(ids) * 100) + "%", x + k * step, bottom + 24]);
    });
    labels.push(["riskiest", x, bottom + 44, 1], ["safest", x + 9 * step, bottom + 44, 1]);
    every.forEach((i) => (tone[i] = bad[i] ? 1 : 0));
    late.forEach((i, k) => { to[i * 2] = x + (k / late.length) * w; to[i * 2 + 1] = -20 - (k % 9) * 6; }); // off the top
  } else {
    const pitch = Math.sqrt((w * h) / N) * 0.97, rows = Math.floor(h / pitch);
    dot = pitch * 0.8;
    callOrder.forEach((i, k) => { // column by column, best calls on the left
      to[i * 2] = x + Math.floor(k / rows) * pitch;
      to[i * 2 + 1] = bottom - ((k % rows) + 1) * pitch;
    });
    labels.push(["call first", x, bottom + 24, 1], ["call last", x + w - 56, bottom + 24, 1]);
    shade();
  }
}
function shade() {
  callOrder.forEach((i, k) => (tone[i] = (bad[i] ? 1 : 0) + (k < calls ? 0 : 2)));
}
function paint() {
  ctx.clearRect(0, 0, W, H);
  for (let t = 3; t >= 0; t--) {
    ctx.fillStyle = TONES[t];
    for (let i = 0; i < N; i++) if (tone[i] === t) ctx.fillRect(pos[i * 2], pos[i * 2 + 1], dot, dot);
  }
  if (moving) return;
  for (const [text, x, y, soft] of labels) {
    ctx.fillStyle = soft ? "#566176" : "#111827";
    ctx.font = `${soft ? 500 : 700} ${soft ? 13 : W < 420 ? 12 : 15}px system-ui, -apple-system, "Segoe UI", sans-serif`;
    ctx.fillText(text, x, y);
  }
}
function frame(now) {
  const t = (now - started) / 1100;
  for (let i = 0; i < N; i++) {
    const p = Math.min(1, Math.max(0, t * 1.45 - ((i * 7919) % 1000) / 2222)), e = p * p * (3 - 2 * p);
    pos[i * 2] = from[i * 2] + (to[i * 2] - from[i * 2]) * e;
    pos[i * 2 + 1] = from[i * 2 + 1] + (to[i * 2 + 1] - from[i * 2 + 1]) * e;
  }
  moving = t < 1;
  paint();
  if (moving) requestAnimationFrame(frame);
}
function show(next, jump) {
  scene = next;
  layout();
  for (const el of document.querySelectorAll("#views button")) el.setAttribute("aria-pressed", +el.dataset.scene === scene);
  for (const el of document.querySelectorAll(".captions p")) el.classList.toggle("on", +el.dataset.scene === scene);
  document.getElementById("play").classList.toggle("on", scene === 4);
  canvas.setAttribute("aria-label", document.querySelector(".captions .on").textContent);
  if (jump || calm) { pos.set(to); moving = false; paint(); return; }
  from.set(pos);
  started = performance.now();
  if (!moving) { moving = true; requestAnimationFrame(frame); }
}
function resize() {
  const r = canvas.parentElement.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1);
  if (r.width === W && r.height === H) return;
  W = r.width; H = r.height;
  canvas.width = W * d; canvas.height = H * d;
  ctx.setTransform(d, 0, 0, d, 0, 0);
  box = { x: 0, y: 4, w: W, h: H - 56 };
  show(scene, true);
}
const slider = document.getElementById("calls");
slider.max = N;
function setCalls(v) {
  calls = +v;
  slider.value = calls;
  document.getElementById("callsOut").textContent = whole(calls);
  document.getElementById("reached").textContent = `${whole(hits[calls])} of ${facts.bad}`;
  document.getElementById("wasted").textContent = whole(calls - hits[calls]);
  document.getElementById("net").textContent = nt(net[calls]);
  document.getElementById("callNote").textContent = calls === modelCalls
    ? `The model's choice: call whenever risk × balance × 10% beats NT$500.`
    : `${nt(Math.abs(net[modelCalls] - net[calls]))} ${net[calls] > net[modelCalls] ? "more" : "less"} than the model's choice of ${whole(modelCalls)} calls.`;
  if (scene === 4) { shade(); if (!moving) paint(); }
}
slider.oninput = () => setCalls(slider.value);
document.getElementById("modelCalls").onclick = () => setCalls(modelCalls);
setCalls(600);
for (const b of document.querySelectorAll("#views button")) b.onclick = () => show(+b.dataset.scene);
new ResizeObserver(resize).observe(canvas.parentElement);
resize();
