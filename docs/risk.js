// Scoring shared by the page and demo/check.mjs. No dependencies.
function curveValue(curve, x) {
  const v = Math.fround(x); // XGBoost compares 32-bit floats
  let i = 0;
  while (i < curve.cuts.length && v >= Math.fround(curve.cuts[i])) i++;
  return curve.values[i];
}

function score(model, features) {
  const parts = {};
  let logit = model.intercept;
  for (const [name, curve] of Object.entries(model.curves)) {
    parts[name] = curveValue(curve, features[name]);
    logit += parts[name];
  }
  return { risk: 1 / (1 + Math.exp(-logit)), parts };
}

// months: late flags for Aug, Jul, Jun, May, Apr (newest first)
function toFeatures({ limit, balance, payment, latest, months }) {
  const last = months.indexOf(true);
  return {
    limit, balance, payment, latest,
    usage: balance / limit,
    earlier_late: months.filter(Boolean).length,
    since_late: last === -1 ? 6 : last + 1,
  };
}
