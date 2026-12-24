// Beat the model: ten random test customers, five of whom defaulted.
{
  const $ = (id) => document.getElementById(id);
  const total = { rounds: 0, you: 0, model: 0 };
  let deal, picks, done;

  const draw = (ids, n) => {
    const chosen = new Set();
    while (chosen.size < n) chosen.add(ids[Math.floor(Math.random() * ids.length)]);
    return [...chosen];
  };
  const shuffle = (a) => {
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  };
  const strip = (status) => "<span class=strip>" + [5, 4, 3, 2, 1, 0].map((m) => {
    const d = +status[m];
    return `<span><b class="s${Math.min(d, 2)}">${d > 1 ? d - 1 : ""}</b>${["Sep", "Aug", "Jul", "Jun", "May", "Apr"][m]}</span>`;
  }).join("") + "</span>";

  function newDeal() {
    const pool = $("hard").checked ? quiet : every;
    deal = shuffle([...draw(pool.filter((i) => bad[i]), 5), ...draw(pool.filter((i) => !bad[i]), 5)]);
    picks = new Set();
    done = false;
    $("result").textContent = "";
    render();
  }
  function render() {
    const byModel = new Set([...deal].sort((a, b) => C.risk[b] - C.risk[a]).slice(0, 5));
    $("cards").innerHTML = deal.map((i) => `<button class="who${done && bad[i] ? " bad" : ""}" data-i="${i}" aria-pressed="${picks.has(i)}" ${done ? "disabled" : ""}>
      <span class="big">${nt(C.balance[i])}</span>owed
      <span class="line"><span>Limit</span><span>${nt(C.limit[i])}</span></span>
      <span class="line"><span>Last paid</span><span>${nt(C.payment[i])}</span></span>
      ${strip(C.status[i])}
      ${done ? `<span class="verdict">${bad[i] ? "✕ Defaulted" : "✓ Paid"}<small>You: ${picks.has(i) === bad[i] ? "right" : "wrong"}</small><small>Model: ${byModel.has(i) === bad[i] ? "right" : "wrong"} (${Math.round(C.risk[i] * 100)}% risk)</small></span>` : ""}
    </button>`).join("");
    $("go").textContent = done ? "Deal ten more" : picks.size < 5 ? `Pick ${5 - picks.size} more` : "Reveal";
    $("go").disabled = !done && picks.size < 5;
    $("tally").textContent = total.rounds ? `After ${total.rounds} ${total.rounds > 1 ? "rounds" : "round"}: you ${total.you}, model ${total.model}` : "";
    return byModel;
  }
  $("cards").onclick = (e) => {
    const card = e.target.closest(".who");
    if (!card || done) return;
    const i = +card.dataset.i;
    if (picks.has(i)) picks.delete(i);
    else if (picks.size < 5) picks.add(i);
    render();
    $("cards").querySelector(`[data-i="${i}"]`).focus();
  };
  $("go").onclick = () => {
    if (done) return newDeal();
    done = true;
    const model = [...render()].filter((i) => bad[i]).length, you = [...picks].filter((i) => bad[i]).length;
    total.rounds++; total.you += you; total.model += model;
    render();
    $("result").textContent = `You found ${you} of 5. The model found ${model}. ` + (you > model ? "You win." : you < model ? "The model wins." : "A draw.");
  };
  $("hard").onchange = newDeal;
  newDeal();
}
