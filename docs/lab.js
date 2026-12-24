// Build a customer: the small additive model, with exact reasons.
{
  const $ = (id) => document.getElementById(id);
  const MONTHS = ["August", "July", "June", "May", "April"];
  const PRESETS = {
    "Steady payer": { limit: 240000, balance: 40000, payment: 5000, latest: 1, months: [0, 0, 0, 0, 0] },
    "Looks fine, but…": { limit: 50000, balance: 30000, payment: 1500, latest: 1, months: [0, 1, 1, 0, 1] },
    "Already late": { limit: 50000, balance: 46000, payment: 0, latest: 3, months: [1, 1, 0, 0, 0] },
  };
  const GROUPS = {
    "This month's status": ["latest"], "Earlier late payments": ["earlier_late", "since_late"],
    "Credit limit": ["limit"], "Balance and usage": ["balance", "usage"], "Latest payment": ["payment"],
  };
  const INPUTS = ["limit", "balance", "payment", "latest", "cost", "saved"];
  const state = { cost: 500, saved: 10 };
  const load = (p) => Object.assign(state, p, { months: p.months.map(Boolean) });

  for (const name in PRESETS) {
    const b = document.createElement("button");
    b.textContent = name;
    b.onclick = () => { load(PRESETS[name]); update(); };
    $("presets").append(b);
  }
  [4, 3, 2, 1, 0].forEach((i) => { // oldest on the left
    const b = document.createElement("button");
    b.dataset.i = i;
    b.setAttribute("aria-label", MONTHS[i] + " late");
    b.innerHTML = `<b>${MONTHS[i].slice(0, 3)}</b><span></span>`;
    b.onclick = () => { state.months[i] = !state.months[i]; update(); };
    $("months").append(b);
  });
  for (const k of INPUTS) $(k).oninput = () => { state[k] = +$(k).value; update(); };

  function update() {
    state.balance = Math.min(state.balance, state.limit);
    $("balance").max = state.limit;
    for (const k of INPUTS) $(k).value = state[k];
    for (const k of ["limit", "balance", "payment", "cost"]) $(k + "Out").textContent = nt(state[k]);
    $("savedOut").textContent = state.saved + "%";
    for (const b of $("months").children) {
      const late = state.months[b.dataset.i];
      b.setAttribute("aria-pressed", late);
      b.lastChild.textContent = late ? "Late" : "OK";
    }
    for (const b of $("presets").children) {
      const p = PRESETS[b.textContent];
      b.setAttribute("aria-pressed", ["limit", "balance", "payment", "latest"].every((k) => p[k] === state[k])
        && p.months.every((m, i) => !!m === state.months[i]));
    }
    const { risk, parts } = score(MODEL, toFeatures(state));
    $("risk").textContent = $("mini").textContent = Math.round(risk * 100) + "%";
    $("arc").style.strokeDasharray = `${risk * 100} 200`;
    const level = risk < MODEL.average ? 0 : risk < 0.5 ? 1 : 2; // below average, raised, more likely than not
    $("plastic").style.setProperty("--card", ["#1f4fb8", "#96580a", "#ad2f28"][level]);
    $("arc").style.setProperty("--level", ["#2563eb", "#e08a00", "#e5483b"][level]);
    $("cardBalance").textContent = nt(state.balance);
    $("cardLimit").textContent = nt(state.limit);
    $("cardStatus").textContent = ["Paid in full", "Paid part", "1 month late", "2+ months late"][state.latest];
    const below = MODEL.percentiles.filter((q) => q < risk).length;
    $("rank").textContent = `Riskier than about ${Math.min(99, Math.max(0, below - 1))}% of customers. The mark shows the average, ${Math.round(MODEL.average * 100)}%.`;
    $("why").innerHTML = Object.entries(GROUPS).map(([name, keys]) => {
      const v = keys.reduce((s, k) => s + parts[k], 0), w = Math.min(50, Math.abs(v) * 25);
      const word = Math.abs(v) < 0.02 ? "about average" : v > 0 ? "raises risk" : "lowers risk";
      return `<span>${name}</span><div class="track" role="img" aria-label="${word}"><div class="bar" style="width:${w}%;${v > 0
        ? "left:50%;background:var(--red);border-radius:0 3px 3px 0" : "right:50%;background:var(--blue);border-radius:3px 0 0 3px"}"></div></div>`;
    }).join("");
    const gain = (risk * state.balance * state.saved) / 100, call = gain > state.cost;
    $("stamp").textContent = call ? "✓ Worth calling them" : "✕ Not worth a call";
    $("maths").textContent = `A call is expected to save ${(risk * 100).toFixed(1)}% × ${nt(state.balance)} × ${state.saved}% = ${nt(gain)}, and costs ${nt(state.cost)}.`;
  }
  $("tick").setAttribute("transform", `rotate(${MODEL.average * 180 - 90} 110 110)`);
  load(PRESETS["Looks fine, but…"]);
  update();
}
