// The "Predict" section: change a customer and see their risk.

const MONTH_NAMES = ["August", "July", "June", "May", "April"];
const STATUS_NAMES = ["Paid in full", "Paid part", "1 month late", "2+ months late"];

const EXAMPLES = {
  "Steady payer": {
    limit: 240000,
    balance: 40000,
    payment: 5000,
    latest: 1,
    lateMonths: [false, false, false, false, false],
  },
  "Looks fine, but…": {
    limit: 50000,
    balance: 30000,
    payment: 1500,
    latest: 1,
    lateMonths: [false, true, true, false, true],
  },
  "Already late": {
    limit: 50000,
    balance: 46000,
    payment: 0,
    latest: 3,
    lateMonths: [true, true, false, false, false],
  },
};

// Model inputs that are shown together as one reason
const REASONS = {
  "This month's status": ["latest"],
  "Earlier late payments": ["earlier_late", "since_late"],
  "Credit limit": ["limit"],
  "Balance and usage": ["balance", "usage"],
  "Latest payment": ["payment"],
};

const RISK_COLORS = {
  low: { card: "#1f4fb8", gauge: "#2563eb" },
  raised: { card: "#96580a", gauge: "#e08a00" },
  high: { card: "#ad2f28", gauge: "#e5483b" },
};

const INPUT_IDS = ["limit", "balance", "payment", "latest", "cost", "saved"];

// The customer currently on the page
let customer = {};
let callCost = 500;
let percentSaved = 10;

function chooseExample(name) {
  const example = EXAMPLES[name];
  customer = { ...example, lateMonths: [...example.lateMonths] };
}

function matchesExample(example) {
  return (
    customer.limit === example.limit &&
    customer.balance === example.balance &&
    customer.payment === example.payment &&
    customer.latest === example.latest &&
    customer.lateMonths.every((late, i) => late === example.lateMonths[i])
  );
}

// ---------- Create the buttons ----------

function createExampleButtons() {
  for (const name in EXAMPLES) {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => {
      chooseExample(name);
      updatePrediction();
    };
    getElement("presets").append(button);
  }
}

function createMonthButtons() {
  // Go backwards so the oldest month is on the left
  for (let i = 4; i >= 0; i--) {
    const button = document.createElement("button");
    button.dataset.month = i;
    button.setAttribute("aria-label", MONTH_NAMES[i] + " late");
    button.innerHTML = `<b>${MONTH_NAMES[i].slice(0, 3)}</b><span></span>`;
    button.onclick = () => {
      customer.lateMonths[i] = !customer.lateMonths[i];
      updatePrediction();
    };
    getElement("months").append(button);
  }
}

function readInputs() {
  customer.limit = Number(getElement("limit").value);
  customer.balance = Number(getElement("balance").value);
  customer.payment = Number(getElement("payment").value);
  customer.latest = Number(getElement("latest").value);
  callCost = Number(getElement("cost").value);
  percentSaved = Number(getElement("saved").value);
  updatePrediction();
}

// ---------- Update the page ----------

function showInputs() {
  // The balance can't be higher than the limit
  customer.balance = Math.min(customer.balance, customer.limit);
  getElement("balance").max = customer.limit;

  getElement("limit").value = customer.limit;
  getElement("balance").value = customer.balance;
  getElement("payment").value = customer.payment;
  getElement("latest").value = customer.latest;
  getElement("cost").value = callCost;
  getElement("saved").value = percentSaved;

  getElement("limitOut").textContent = formatMoney(customer.limit);
  getElement("balanceOut").textContent = formatMoney(customer.balance);
  getElement("paymentOut").textContent = formatMoney(customer.payment);
  getElement("costOut").textContent = formatMoney(callCost);
  getElement("savedOut").textContent = percentSaved + "%";

  for (const button of getElement("months").children) {
    const late = customer.lateMonths[button.dataset.month];
    button.setAttribute("aria-pressed", late);
    button.querySelector("span").textContent = late ? "Late" : "OK";
  }

  for (const button of getElement("presets").children) {
    button.setAttribute("aria-pressed", matchesExample(EXAMPLES[button.textContent]));
  }
}

function showCard() {
  getElement("cardBalance").textContent = formatMoney(customer.balance);
  getElement("cardLimit").textContent = formatMoney(customer.limit);
  getElement("cardStatus").textContent = STATUS_NAMES[customer.latest];
}

function getRiskLevel(risk) {
  if (risk < MODEL.average) return "low";
  if (risk < 0.5) return "raised";
  return "high";
}

function showRisk(risk) {
  getElement("risk").textContent = formatPercent(risk);
  getElement("mini").textContent = formatPercent(risk);

  const colors = RISK_COLORS[getRiskLevel(risk)];
  getElement("plastic").style.setProperty("--card", colors.card);
  getElement("arc").style.setProperty("--level", colors.gauge);
  getElement("arc").style.strokeDasharray = `${risk * 100} 200`;

  // MODEL.percentiles has 101 values, from the safest customer to the riskiest
  const saferValues = MODEL.percentiles.filter((value) => value < risk).length;
  const rank = Math.min(99, Math.max(0, saferValues - 1));
  getElement("rank").textContent =
    `Riskier than about ${rank}% of customers. ` +
    `The mark shows the average, ${formatPercent(MODEL.average)}.`;
}

function createReasonBar(name, effect) {
  const raisesRisk = effect > 0;
  const width = Math.min(50, Math.abs(effect) * 25);

  let description = raisesRisk ? "raises risk" : "lowers risk";
  if (Math.abs(effect) < 0.02) description = "about average";

  return `
    <span>${name}</span>
    <div class="track" role="img" aria-label="${description}">
      <div class="bar ${raisesRisk ? "raises" : "lowers"}" style="width: ${width}%"></div>
    </div>`;
}

function showReasons(effects) {
  let html = "";
  for (const name in REASONS) {
    let total = 0;
    for (const input of REASONS[name]) {
      total += effects[input];
    }
    html += createReasonBar(name, total);
  }
  getElement("why").innerHTML = html;
}

function showDecision(risk) {
  const expectedSaving = (risk * customer.balance * percentSaved) / 100;
  const worthCalling = expectedSaving > callCost;

  getElement("stamp").textContent = worthCalling ? "✓ Worth calling them" : "✕ Not worth a call";
  getElement("maths").textContent =
    `A call is expected to save ${(risk * 100).toFixed(1)}% × ${formatMoney(customer.balance)} × ` +
    `${percentSaved}% = ${formatMoney(expectedSaving)}, and costs ${formatMoney(callCost)}.`;
}

function updatePrediction() {
  showInputs();
  const { risk, effects } = calculateRisk(MODEL, getModelInputs(customer));
  showCard();
  showRisk(risk);
  showReasons(effects);
  showDecision(risk);
}

// ---------- Start ----------

createExampleButtons();
createMonthButtons();
for (const id of INPUT_IDS) {
  getElement(id).oninput = readInputs;
}

// Turn the average mark to the right place on the gauge
getElement("tick").setAttribute("transform", `rotate(${MODEL.average * 180 - 90} 110 110)`);

chooseExample("Looks fine, but…");
updatePrediction();
