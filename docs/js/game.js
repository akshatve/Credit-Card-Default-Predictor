// The "Play" section: ten real customers, five of whom defaulted.

const PICKS_NEEDED = 5;
const STRIP_MONTHS = ["Sep", "Aug", "Jul", "Jun", "May", "Apr"];

let gameCustomers = [];
let playerPicks = [];
let isRevealed = false;
const totals = { rounds: 0, player: 0, model: 0 };

// ---------- Deal the customers ----------

function pickRandom(list, count) {
  const chosen = new Set();
  while (chosen.size < count) {
    chosen.add(list[Math.floor(Math.random() * list.length)]);
  }
  return [...chosen];
}

function shuffle(list) {
  for (let i = list.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [list[i], list[j]] = [list[j], list[i]];
  }
  return list;
}

function startRound() {
  const hardMode = getElement("hard").checked;
  const pool = hardMode ? notLateCustomers : customers;
  const defaulters = pool.filter((customer) => customer.defaulted);
  const payers = pool.filter((customer) => !customer.defaulted);

  gameCustomers = shuffle([...pickRandom(defaulters, 5), ...pickRandom(payers, 5)]);
  playerPicks = [];
  isRevealed = false;
  getElement("result").textContent = "";
  showGame();
}

// The model picks the five customers with the highest risk
function getModelPicks() {
  const riskiestFirst = [...gameCustomers].sort((a, b) => b.risk - a.risk);
  return riskiestFirst.slice(0, PICKS_NEEDED);
}

function countCorrect(picks) {
  return picks.filter((customer) => customer.defaulted).length;
}

// ---------- Show the cards ----------

function createStatusStrip(status) {
  let html = "";
  for (let month = 5; month >= 0; month--) {
    const code = status[month];
    const color = Math.min(code, 2); // 0 = paid in full, 1 = paid part, 2 = late
    const monthsLate = code >= 2 ? code - 1 : "";
    html += `<span><b class="s${color}">${monthsLate}</b>${STRIP_MONTHS[month]}</span>`;
  }
  return `<span class="strip">${html}</span>`;
}

function createAnswer(customer) {
  // A pick is right if they defaulted, and leaving them out is right if they paid
  const playerRight = playerPicks.includes(customer) === customer.defaulted;
  const modelRight = getModelPicks().includes(customer) === customer.defaulted;

  return `
    <span class="verdict">${customer.defaulted ? "✕ Defaulted" : "✓ Paid"}
      <small>You: ${playerRight ? "right" : "wrong"}</small>
      <small>Model: ${modelRight ? "right" : "wrong"} (${formatPercent(customer.risk)} risk)</small>
    </span>`;
}

function createCard(customer) {
  const isPicked = playerPicks.includes(customer);
  const redText = isRevealed && customer.defaulted ? "bad" : "";

  return `
    <button class="who ${redText}" data-id="${customer.id}" aria-pressed="${isPicked}" ${isRevealed ? "disabled" : ""}>
      <span class="big">${formatMoney(customer.balance)}</span>owed
      <span class="line"><span>Limit</span><span>${formatMoney(customer.limit)}</span></span>
      <span class="line"><span>Last paid</span><span>${formatMoney(customer.payment)}</span></span>
      ${createStatusStrip(customer.status)}
      ${isRevealed ? createAnswer(customer) : ""}
    </button>`;
}

function showGame() {
  getElement("cards").innerHTML = gameCustomers.map(createCard).join("");

  const picksLeft = PICKS_NEEDED - playerPicks.length;
  const button = getElement("go");
  button.disabled = !isRevealed && picksLeft > 0;

  if (isRevealed) {
    button.textContent = "Deal ten more";
  } else if (picksLeft > 0) {
    button.textContent = `Pick ${picksLeft} more`;
  } else {
    button.textContent = "Reveal";
  }

  if (totals.rounds > 0) {
    const word = totals.rounds === 1 ? "round" : "rounds";
    getElement("tally").textContent =
      `After ${totals.rounds} ${word}: you ${totals.player}, model ${totals.model}`;
  }
}

// ---------- Playing ----------

function clickCard(event) {
  const card = event.target.closest(".who");
  if (!card || isRevealed) return;

  const id = Number(card.dataset.id);
  const customer = customers[id];

  if (playerPicks.includes(customer)) {
    playerPicks = playerPicks.filter((pick) => pick !== customer);
  } else if (playerPicks.length < PICKS_NEEDED) {
    playerPicks.push(customer);
  }

  showGame();
  // The cards were redrawn, so put the keyboard focus back
  document.querySelector(`.who[data-id="${id}"]`).focus();
}

function revealAnswers() {
  const playerScore = countCorrect(playerPicks);
  const modelScore = countCorrect(getModelPicks());

  totals.rounds += 1;
  totals.player += playerScore;
  totals.model += modelScore;
  isRevealed = true;
  showGame();

  let ending = "A draw.";
  if (playerScore > modelScore) ending = "You win.";
  if (playerScore < modelScore) ending = "The model wins.";
  getElement("result").textContent =
    `You found ${playerScore} of 5. The model found ${modelScore}. ${ending}`;
}

// ---------- Start ----------

getElement("cards").onclick = clickCard;
getElement("hard").onchange = startRound;
getElement("go").onclick = () => {
  if (isRevealed) {
    startRound();
  } else {
    revealAnswers();
  }
};

startRound();
