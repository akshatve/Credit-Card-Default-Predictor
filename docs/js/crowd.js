// The "Explore" section: every test customer drawn as a square.

const EVERYONE = 1;
const LATE_OR_NOT = 2;
const SORTED_BY_RISK = 3;
const WHO_TO_CALL = 4;

const COST_PER_CALL = 500;
const SAVED_BY_CALL = 0.1;

const ANIMATION_TIME = 1100; // milliseconds
const LABEL_SPACE = 56; // room under the squares for text
const PAID_COLOR = "#a9bfe6";
const DEFAULT_COLOR = "#e5483b";
const PAID_FADED = "#e6ecf6";
const DEFAULT_FADED = "#f6c5c0";

// ---------- Numbers for the captions ----------

const defaulterCount = countDefaulters(customers);

function countDefaulters(list) {
  return list.filter((customer) => customer.defaulted).length;
}

function defaultRate(list) {
  return countDefaulters(list) / list.length;
}

// Split a list into ten groups that are as equal as possible
function splitIntoTen(list) {
  const groups = [];
  const size = Math.floor(list.length / 10);
  const leftOver = list.length % 10;
  let start = 0;
  for (let i = 0; i < 10; i++) {
    const end = start + size + (i < leftOver ? 1 : 0);
    groups.push(list.slice(start, end));
    start = end;
  }
  return groups;
}

const riskGroups = splitIntoTen([...notLateCustomers].sort((a, b) => b.risk - a.risk));

function showCaptionNumbers() {
  const numbers = {
    all: formatNumber(customers.length),
    bad: formatNumber(defaulterCount),
    badLate: formatNumber(countDefaulters(lateCustomers)),
    badQuiet: formatNumber(countDefaulters(notLateCustomers)),
    top: formatPercent(defaultRate(riskGroups[0])),
    low: formatPercent(defaultRate(riskGroups[9])),
  };
  for (const element of document.querySelectorAll("[data-n]")) {
    element.textContent = numbers[element.dataset.n];
  }
}

// ---------- Who to call ----------

// Best calls first: a high risk and a large balance
const callOrder = [...customers].sort((a, b) => b.risk * b.balance - a.risk * a.balance);

// Running totals, so profitAfter[100] is the profit from the first 100 calls
const profitAfter = [0];
const defaultersAfter = [0];
for (const customer of callOrder) {
  const saved = customer.defaulted ? customer.balance * SAVED_BY_CALL : 0;
  profitAfter.push(profitAfter.at(-1) + saved - COST_PER_CALL);
  defaultersAfter.push(defaultersAfter.at(-1) + (customer.defaulted ? 1 : 0));
}

const modelCallCount = callOrder.filter(
  (customer) => customer.risk * customer.balance * SAVED_BY_CALL > COST_PER_CALL,
).length;

let callCount = 600;

function setCallCount(count) {
  callCount = count;
  const reached = defaultersAfter[count];

  getElement("calls").value = count;
  getElement("callsOut").textContent = formatNumber(count);
  getElement("reached").textContent = `${formatNumber(reached)} of ${formatNumber(defaulterCount)}`;
  getElement("wasted").textContent = formatNumber(count - reached);
  getElement("net").textContent = formatMoney(profitAfter[count]);

  const difference = profitAfter[count] - profitAfter[modelCallCount];
  if (count === modelCallCount) {
    getElement("callNote").textContent =
      "The model's choice: call whenever risk × balance × 10% beats NT$500.";
  } else {
    getElement("callNote").textContent =
      `${formatMoney(Math.abs(difference))} ${difference > 0 ? "more" : "less"} ` +
      `than the model's choice of ${formatNumber(modelCallCount)} calls.`;
  }

  if (currentView === WHO_TO_CALL) {
    colorByCalls();
    if (!isMoving) drawSquares();
  }
}

// ---------- Work out where each square goes ----------

const canvas = getElement("field");
const pen = canvas.getContext("2d");

let canvasWidth = 0;
let canvasHeight = 0;
let currentView = LATE_OR_NOT;
let squareSize = 4;
let labels = [];
let isMoving = false;
let animationStart = 0;

// Each square moves from its start position to its end position
const squares = customers.map((customer) => ({
  customer: customer,
  color: PAID_COLOR,
  x: 0,
  y: 0,
  startX: 0,
  startY: 0,
  endX: 0,
  endY: 0,
}));

function defaultersFirst(list) {
  const defaulters = list.filter((customer) => customer.defaulted);
  const payers = list.filter((customer) => !customer.defaulted);
  return [...defaulters, ...payers];
}

// The spacing that fits this many squares into an area
function getSpacing(width, height, count) {
  return Math.sqrt((width * height) / count) * 0.97;
}

// Fill a block of squares row by row, from the bottom up
function placeInRows(list, left, bottom, columns, spacing) {
  list.forEach((customer, i) => {
    const column = i % columns;
    const row = Math.floor(i / columns);
    squares[customer.id].endX = left + column * spacing;
    squares[customer.id].endY = bottom - (row + 1) * spacing;
  });
}

function addLabel(text, x, line, isSmall = false) {
  const y = canvasHeight - LABEL_SPACE + 4 + (line === 1 ? 24 : 44);
  labels.push({ text, x, y, isSmall });
}

function colorByDefault() {
  for (const square of squares) {
    square.color = square.customer.defaulted ? DEFAULT_COLOR : PAID_COLOR;
  }
}

function colorByCalls() {
  callOrder.forEach((customer, i) => {
    const isCalled = i < callCount;
    if (customer.defaulted) {
      squares[customer.id].color = isCalled ? DEFAULT_COLOR : DEFAULT_FADED;
    } else {
      squares[customer.id].color = isCalled ? PAID_COLOR : PAID_FADED;
    }
  });
}

function arrangeEveryone(width, height, bottom) {
  const spacing = getSpacing(width, height, customers.length);
  squareSize = spacing * 0.8;
  placeInRows(customers, 0, bottom, Math.floor(width / spacing), spacing);
  colorByDefault();
}

function arrangeLateOrNot(width, height, bottom) {
  const gap = width * 0.08;
  const blockWidth = (width - gap) / 2;
  const spacing = Math.min(
    getSpacing(blockWidth, height, notLateCustomers.length),
    blockWidth / 30,
  );
  const columns = Math.floor(blockWidth / spacing);
  const secondBlock = blockWidth + gap;
  squareSize = spacing * 0.8;

  placeInRows(defaultersFirst(lateCustomers), 0, bottom, columns, spacing);
  placeInRows(defaultersFirst(notLateCustomers), secondBlock, bottom, columns, spacing);
  colorByDefault();

  addLabel("Already late", 0, 1);
  addLabel(`${formatNumber(lateCustomers.length)} people`, 0, 2, true);
  addLabel("Not late", secondBlock, 1);
  addLabel(`${formatNumber(notLateCustomers.length)} people`, secondBlock, 2, true);
}

function arrangeByRisk(width, height, bottom) {
  const groupWidth = width / 10;
  const blockWidth = groupWidth * 0.86;
  const spacing = Math.min(getSpacing(blockWidth, height, riskGroups[0].length), blockWidth / 4);
  const columns = Math.max(4, Math.floor(blockWidth / spacing));
  squareSize = spacing * 0.8;

  riskGroups.forEach((group, i) => {
    placeInRows(defaultersFirst(group), i * groupWidth, bottom, columns, spacing);
    addLabel(formatPercent(defaultRate(group)), i * groupWidth, 1);
  });
  addLabel("riskiest", 0, 2, true);
  addLabel("safest", 9 * groupWidth, 2, true);
  colorByDefault();

  // Late customers aren't part of this view, so move them off the top
  lateCustomers.forEach((customer, i) => {
    squares[customer.id].endX = (i / lateCustomers.length) * width;
    squares[customer.id].endY = -20 - (i % 9) * 6;
  });
}

function arrangeByCalls(width, height, bottom) {
  const spacing = getSpacing(width, height, customers.length);
  const rows = Math.floor(height / spacing);
  squareSize = spacing * 0.8;

  // Fill column by column, so the best calls are on the left
  callOrder.forEach((customer, i) => {
    squares[customer.id].endX = Math.floor(i / rows) * spacing;
    squares[customer.id].endY = bottom - ((i % rows) + 1) * spacing;
  });
  colorByCalls();
  addLabel("call first", 0, 1, true);
  addLabel("call last", width - 56, 1, true);
}

function arrangeSquares() {
  const width = canvasWidth;
  const height = canvasHeight - LABEL_SPACE;
  const bottom = height + 4;
  labels = [];

  if (currentView === EVERYONE) arrangeEveryone(width, height, bottom);
  if (currentView === LATE_OR_NOT) arrangeLateOrNot(width, height, bottom);
  if (currentView === SORTED_BY_RISK) arrangeByRisk(width, height, bottom);
  if (currentView === WHO_TO_CALL) arrangeByCalls(width, height, bottom);
}

// ---------- Draw and animate ----------

function drawSquares() {
  pen.clearRect(0, 0, canvasWidth, canvasHeight);

  // Defaulters go on top. Drawing one color at a time is also faster.
  for (const color of [DEFAULT_FADED, PAID_FADED, DEFAULT_COLOR, PAID_COLOR]) {
    pen.fillStyle = color;
    for (const square of squares) {
      if (square.color === color) {
        pen.fillRect(square.x, square.y, squareSize, squareSize);
      }
    }
  }

  if (!isMoving) drawLabels();
}

function drawLabels() {
  const largeSize = canvasWidth < 420 ? 12 : 15;
  for (const label of labels) {
    const weight = label.isSmall ? 500 : 700;
    const size = label.isSmall ? 13 : largeSize;
    pen.fillStyle = label.isSmall ? "#566176" : "#111827";
    pen.font = `${weight} ${size}px system-ui, -apple-system, "Segoe UI", sans-serif`;
    pen.fillText(label.text, label.x, label.y);
  }
}

function moveSquares(now) {
  const time = (now - animationStart) / ANIMATION_TIME;

  squares.forEach((square, i) => {
    const delay = ((i * 7919) % 1000) / 2222; // squares don't all start together
    const progress = Math.min(1, Math.max(0, time * 1.45 - delay));
    const eased = progress * progress * (3 - 2 * progress); // slow start and slow end
    square.x = square.startX + (square.endX - square.startX) * eased;
    square.y = square.startY + (square.endY - square.startY) * eased;
  });

  isMoving = time < 1;
  drawSquares();
  if (isMoving) requestAnimationFrame(moveSquares);
}

function jumpToEnd() {
  for (const square of squares) {
    square.x = square.endX;
    square.y = square.endY;
  }
  isMoving = false;
  drawSquares();
}

function startAnimation() {
  for (const square of squares) {
    square.startX = square.x;
    square.startY = square.y;
  }
  animationStart = performance.now();
  if (!isMoving) {
    isMoving = true;
    requestAnimationFrame(moveSquares);
  }
}

// ---------- Change the view ----------

function showView(view, animate = true) {
  currentView = view;
  arrangeSquares();

  for (const button of document.querySelectorAll("#views button")) {
    button.setAttribute("aria-pressed", Number(button.dataset.scene) === view);
  }
  for (const caption of document.querySelectorAll(".captions p")) {
    caption.classList.toggle("on", Number(caption.dataset.scene) === view);
  }
  getElement("play").classList.toggle("on", view === WHO_TO_CALL);
  canvas.setAttribute("aria-label", document.querySelector(".captions .on").textContent);

  const prefersNoMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (animate && !prefersNoMotion) {
    startAnimation();
  } else {
    jumpToEnd();
  }
}

function resizeCanvas() {
  const { width, height } = canvas.parentElement.getBoundingClientRect();
  if (width === canvasWidth && height === canvasHeight) return;

  canvasWidth = width;
  canvasHeight = height;
  const sharpness = Math.min(2, devicePixelRatio || 1); // for high-resolution screens
  canvas.width = width * sharpness;
  canvas.height = height * sharpness;
  pen.setTransform(sharpness, 0, 0, sharpness, 0, 0);
  showView(currentView, false);
}

// ---------- Start ----------

showCaptionNumbers();

getElement("calls").max = customers.length;
getElement("calls").oninput = (event) => setCallCount(Number(event.target.value));
getElement("modelCalls").onclick = () => setCallCount(modelCallCount);
setCallCount(600);

for (const button of document.querySelectorAll("#views button")) {
  button.onclick = () => showView(Number(button.dataset.scene));
}

new ResizeObserver(resizeCanvas).observe(canvas.parentElement);
resizeCanvas();
