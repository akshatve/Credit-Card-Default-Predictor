// Things used by more than one section of the page.

function getElement(id) {
  return document.getElementById(id);
}

function formatNumber(value) {
  return Math.round(value).toLocaleString("en-US");
}

function formatMoney(value) {
  const sign = value < 0 ? "−" : "";
  return sign + "NT$" + formatNumber(Math.abs(value));
}

function formatPercent(value) {
  return Math.round(value * 100) + "%";
}

// The locked test customers from data/customers.js, as a list of objects.
// status has one digit per month, September first:
// 0 = paid in full, 1 = paid part, 2 = one month late, 3 = two months late, ...
const customers = CUSTOMERS.risk.map((risk, i) => ({
  id: i,
  risk: risk,
  limit: CUSTOMERS.limit[i],
  balance: CUSTOMERS.balance[i],
  payment: CUSTOMERS.payment[i],
  status: [...CUSTOMERS.status[i]].map(Number),
  defaulted: CUSTOMERS.defaulted[i] === "1",
}));

function isLateNow(customer) {
  return customer.status[0] >= 2;
}

const lateCustomers = customers.filter((customer) => isLateNow(customer));
const notLateCustomers = customers.filter((customer) => !isLateNow(customer));
