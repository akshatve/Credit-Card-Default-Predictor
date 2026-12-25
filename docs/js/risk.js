// Calculates the risk for the "Predict" section, using the model in data/model.js.
// Also used by website_data/check_website.mjs, which compares it with Python.

// Find the value of a step curve at a given input
function getCurveValue(curve, input) {
  const number = Math.fround(input); // XGBoost uses 32-bit numbers
  let step = 0;
  while (step < curve.cuts.length && number >= Math.fround(curve.cuts[step])) {
    step++;
  }
  return curve.values[step];
}

// Add up the effect of every input, then turn the total into a probability
function calculateRisk(model, inputs) {
  const effects = {};
  let total = model.intercept;

  for (const name in model.curves) {
    effects[name] = getCurveValue(model.curves[name], inputs[name]);
    total += effects[name];
  }

  const risk = 1 / (1 + Math.exp(-total));
  return { risk, effects };
}

// Turn the customer on the page into the inputs the model expects.
// lateMonths is five true/false values: August, July, June, May, April.
function getModelInputs(customer) {
  const lastLate = customer.lateMonths.indexOf(true);

  return {
    limit: customer.limit,
    balance: customer.balance,
    payment: customer.payment,
    latest: customer.latest,
    usage: customer.balance / customer.limit,
    earlier_late: customer.lateMonths.filter((late) => late).length,
    since_late: lastLate === -1 ? 6 : lastLate + 1,
  };
}
