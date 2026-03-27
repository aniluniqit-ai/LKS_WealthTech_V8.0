const mantras = [
  "॥ ॐ श्री गणेशाय नमः ॥",
  "॥ श्री शिवाय नमस्तुभ्यं ॥",
  "॥ जय श्री सांवरीया सेठ जी ॥",
  "॥ लक्ष्मी कुबेर की कृपा ॥",
  "॥ शुभं करोति कल्याणं ॥",
  "॥ शत्रुबुद्धि विनाशाय ॥",
];

function fmt(v) {
  if (v === undefined || v === null || Number.isNaN(Number(v))) return "0.00";
  return Number(v).toFixed(2);
}

async function safeFetchJson(path) {
  try {
    const r = await fetch(path + `?t=${Date.now()}`);
    if (!r.ok) return null;
    return await r.json();
  } catch {
    return null;
  }
}

async function render() {
  document.getElementById("mantraBox").innerHTML = mantras.map(m => `<div>${m}</div>`).join("");

  const live = await safeFetchJson("/data/live_quotes.json");
  const analysis = await safeFetchJson("/data/analysis.json");
  const positions = await safeFetchJson("/data/positions.json");

  const quotes = (live && live.quotes) ? live.quotes : {
    "nse_cm|Nifty 50": 0,
    "nse_cm|Nifty Bank": 0,
    "bse_cm|SENSEX": 0,
    "nse_cm|NIFTY FIN SERVICE": 0,
    "nse_cm|NIFTY MID SELECT": 0,
    "cde_fo|USDINR": 0,
    "nse_com|CRUDEOIL": 0,
    "mcx_fo|CRUDEOIL": 0
  };

  const grid = document.getElementById("instrumentGrid");
  grid.innerHTML = Object.entries(quotes).map(([s, ltp]) => {
    const name = String(s).split("|")[1] || s;
    return `<div class="card"><div class="title">${name}</div><div class="value">${fmt(ltp)}</div><div class="row"><span>Feed</span><span>Kotak Live</span></div><div class="row"><span>Mode</span><span>Paper Execution</span></div></div>`;
  }).join("");

  const robot = analysis?.signal ? `Signal: ${analysis.signal} | Pattern: ${analysis.pattern || "NA"} | AI: ${analysis?.ai_score?.score ?? "NA"}` : "Waiting for live analysis...";
  document.getElementById("robotSummary").textContent = robot;

  const option = document.getElementById("optionFocus");
  option.innerHTML = Object.entries(quotes).map(([s, ltp]) => {
    const aiBias = analysis?.ai_score?.bias || analysis?.signal;
    const bias = (aiBias === "BUY") ? "CALL (CE)" : (aiBias === "SELL" ? "PUT (PE)" : "WAIT");
    const big = (analysis?.trend_strength || 0) > 25 ? "Yes" : "No";
    const name = String(s).split("|")[1] || s;
    return `<tr><td>${name}</td><td>${bias}</td><td>${big}</td></tr>`;
  }).join("");

  const candleRows = document.getElementById("candleRows");
  const ind = analysis?.indicators || {};
  candleRows.innerHTML = `
    <tr><td>${new Date().toLocaleTimeString()}</td><td>${analysis?.symbol || "NA"}</td><td>${analysis?.pattern || "NA"}</td><td>RSI ${fmt(ind.rsi)} | ADX ${fmt(ind.adx)}</td></tr>
    <tr><td>${new Date().toLocaleTimeString()}</td><td>${analysis?.symbol || "NA"}</td><td>MACD</td><td>${fmt(ind.macd)} / ${fmt(ind.macd_signal)}</td></tr>
    <tr><td>${new Date().toLocaleTimeString()}</td><td>${analysis?.symbol || "NA"}</td><td>BOLL</td><td>U:${fmt(ind.bb_upper)} M:${fmt(ind.bb_mid)} L:${fmt(ind.bb_lower)}</td></tr>
  `;

  const act = [
    `Capital: ${fmt(positions?.capital)}`,
    `Equity: ${fmt(positions?.equity)}`,
    `Realized PnL: ${fmt(positions?.realized_pnl)}`,
    `Position Qty: ${positions?.position_qty ?? 0}`,
    `Trend Strength: ${fmt(analysis?.trend_strength)}`,
    `AI Score: ${fmt(analysis?.ai_score?.score)}`,
    `PCR: ${fmt(analysis?.option_chain?.pcr)} | MaxPain: ${fmt(analysis?.option_chain?.max_pain)}`,
  ];
  document.getElementById("activity").textContent = act.join("\n");
}

render();
setInterval(render, 5000);
