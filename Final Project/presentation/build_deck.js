// Builds the final presentation: Predicting Large Monthly S&P 500 Declines
// Structured deck: theme -> layouts -> sections -> slides filled by placeholder.
// Morph transitions are added afterwards by add_transitions.py.
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const fs = require("fs");
// Writes the theme colors into the deck. Optional: without it, PowerPoint shows Office's stock palette.
let applyTheme = null;
for (const m of ["./apply_theme.js", "/mnt/skills/public/pptx/scripts/apply_theme.js"]) {
  try { ({ applyTheme } = require(m)); break; } catch (e) { /* try the next location */ }
}

const D = JSON.parse(fs.readFileSync(__dirname + "/data.json", "utf8"));
const OUT = __dirname + "/final_presentation.pptx";
const NEXT_MONTH = (() => {  // the month the live call is about
  const dt = new Date(D.vix_date);
  return new Date(dt.getFullYear(), dt.getMonth() + 1, 1).toLocaleString("en-US", { month: "long", year: "numeric" });
})();

const THEME = {
  name: "Market Stress",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2430", lt1: "FFFFFF", dk2: "2B3645", lt2: "F1F3F6",
    accent1: "B03A2E", accent2: "2E86C1", accent3: "8A97A8",
    accent4: "D4A23A", accent5: "3C8D6E", accent6: "5B6B7F",
    hlink: "2E86C1", folHlink: "5B6B7F",
  },
};
const HEX = THEME.colors;
const TOTAL = 10;

// ------------------------------------------------------------------ icons
async function icon(Comp, color = "FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(
    React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
  pres.title = "Predicting Large Monthly S&P 500 Declines";
  pres.author = "Avinash Sriram";
  pres.subject = "ADSP 31011 final presentation";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const W = 13.333, H = 7.5, M = 0.6;

  // ---------------------------------------------------------------- layouts
  pres.defineSlideMaster({
    title: "DARK_TITLE",
    background: { color: C.text1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: M, y: 1.75, w: 7.4, h: 2.2,
          fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 },
          text: "Title" } },
      { placeholder: { options: { name: "body", type: "body", x: M, y: 4.1, w: 7.2, h: 1.0,
          fontSize: 20, color: C.background2, valign: "top", align: "left", margin: 0 }, text: "Subtitle" } },
    ],
  });
  pres.defineSlideMaster({
    title: "DARK_CLOSING",
    background: { color: C.text1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: 8.0, h: 1.0,
          fontSize: 44, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "Title" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    margin: [0.6, 0.6, 0.7, 0.6],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 1.5, y: 0.42, w: 9.0, h: 0.8,
          fontSize: 36, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "Title" } },
      { text: { text: "Predicting Large Monthly S&P 500 Declines  ·  Avinash Sriram",
          options: { x: M, y: H - 0.5, w: 7, h: 0.3, fontSize: 10, color: C.accent3, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: H - 0.5, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
  });

  // ---------------------------------------------------------------- helpers
  const shadow = () => ({ type: "outer", color: "1B2430", blur: 8, offset: 2, angle: 90, opacity: 0.12 });
  const card = (s, x, y, w, h, name, fill = C.background2) =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill },
      line: { type: "none" }, shadow: shadow(), objectName: name });
  async function header(s, n, label, Ico) {
    // the orb + section tag persist across slides (same names) so Morph animates them
    s.addShape(pres.shapes.OVAL, { x: M, y: 0.47, w: 0.7, h: 0.7, fill: { color: C.accent1 },
      line: { type: "none" }, objectName: "!!orb" });
    s.addImage({ data: await icon(Ico), x: M + 0.17, y: 0.64, w: 0.36, h: 0.36, objectName: "!!orbicon" });
    s.addText(`${String(n).padStart(2, "0")} / ${TOTAL}  ·  ${label.toUpperCase()}`, {
      x: W - M - 2.6, y: 0.62, w: 2.6, h: 0.4, fontSize: 11, bold: true, color: C.accent6,
      align: "right", charSpacing: 1.5, margin: 0, isTextBox: true, objectName: "!!section" });
  }
  const pct = (x, d = 1) => `${(100 * x).toFixed(d)}%`;
  const axisFont = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", legendFontFace: "+mn-lt",
    catAxisLabelColor: HEX.accent6, valAxisLabelColor: HEX.accent6, catAxisLabelFontSize: 11,
    valAxisLabelFontSize: 11, valGridLine: { color: "E3E7EC", size: 0.75 }, catGridLine: { style: "none" },
    catAxisLineShow: false, valAxisLineShow: false };

  // ================================================================ 1. title
  pres.addSection({ title: "Opening" });
  let s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Opening" });
  s.addText("Predicting Large Monthly S&P 500 Declines", { placeholder: "title" });
  s.addText("Can market-stress indicators tell us when a big drop is coming?", { placeholder: "body" });
  s.addText("Avinash Sriram  ·  ADSP 31011 Statistical Models for Data Science  ·  December 12, 2026", {
    x: M, y: 6.3, w: 9, h: 0.4, fontSize: 14, color: C.accent3, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.OVAL, { x: 8.75, y: 1.45, w: 3.9, h: 3.9, fill: { color: C.accent1 },
    line: { type: "none" }, objectName: "!!orb" });
  s.addImage({ data: await icon(fa.FaChartLine), x: 10.2, y: 2.05, w: 1.0, h: 1.0, objectName: "!!orbicon" });
  s.addText([{ text: "39", options: { fontSize: 60, bold: true, breakLine: true, fontFace: THEME.headFontFace } },
             { text: "months with a 5%+ drop,\nout of 441 since 1990", options: { fontSize: 14 } }], {
    x: 8.95, y: 3.05, w: 3.5, h: 1.9, align: "center", valign: "top", color: C.background1, margin: 0,
    isTextBox: true, objectName: "!!orbtext" });
  s.addNotes("[0:00 to 0:45] Hi everyone, I'm Avinash. My project asks a practical question that anyone who manages money has to think about: can the market-stress indicators that investors watch every day actually tell us when a big monthly drop in the S&P 500 is more likely? I looked at every month since 1990, and the S&P 500 fell 5% or more in 39 of those 441 months. Over the next twelve minutes I'll walk through where the data came from, what I found, what surprised me, and I'll finish with a live call for this month.");

  // ================================================================ 2. background
  pres.addSection({ title: "Background" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Background" });
  s.addText("Big drops are rare, but costly", { placeholder: "title" });
  await header(s, 2, "Background", fa.FaExclamationTriangle);
  const stats = [
    ["8.8%", "of months since 1990 fell 5% or more", fa.FaCalendarAlt],
    ["−16.8%", "October 2008, the worst month in the sample", fa.FaArrowDown],
    ["9 of 39", "drops came right after another drop", fa.FaLayerGroup],
  ];
  for (let i = 0; i < stats.length; i++) {
    const y = 1.65 + i * 1.62;
    card(s, M, y, 5.6, 1.35, `stat${i}`);
    s.addShape(pres.shapes.OVAL, { x: M + 0.3, y: y + 0.38, w: 0.6, h: 0.6, fill: { color: C.text1 }, line: { type: "none" } });
    s.addImage({ data: await icon(stats[i][2]), x: M + 0.45, y: y + 0.53, w: 0.3, h: 0.3 });
    s.addText(stats[i][0], { x: M + 1.15, y: y + 0.15, w: 4.2, h: 0.6, fontSize: 30, bold: true,
      fontFace: THEME.headFontFace, color: C.accent1, margin: 0, isTextBox: true });
    s.addText(stats[i][1], { x: M + 1.15, y: y + 0.75, w: 4.3, h: 0.45, fontSize: 15, color: C.text2, margin: 0, isTextBox: true });
  }
  card(s, 6.75, 1.65, 5.98, 4.59, "question", C.text1);
  s.addText("The question", { x: 7.15, y: 1.95, w: 5.2, h: 0.5, fontSize: 22, bold: true,
    fontFace: THEME.headFontFace, color: C.background1, margin: 0, isTextBox: true });
  s.addText("Do widely watched stress indicators, measured at the end of a month, signal a higher chance " +
    "that the S&P 500 falls 5% or more the next month?", { x: 7.15, y: 2.5, w: 5.2, h: 1.3, fontSize: 16,
    color: C.background2, margin: 0, isTextBox: true });
  s.addText([
    { text: "VIX (expected volatility)", options: { bullet: true, breakLine: true } },
    { text: "Credit spreads and the yield curve", options: { bullet: true, breakLine: true } },
    { text: "Fed rate changes", options: { bullet: true, breakLine: true } },
    { text: "Market momentum and drawdowns", options: { bullet: true } },
  ], { x: 7.15, y: 3.85, w: 5.2, h: 1.5, fontSize: 15, color: C.background1, paraSpaceAfter: 4, valign: "top", margin: 0, isTextBox: true });
  s.addText("Why it matters: hedging, position sizing, and risk limits all depend on knowing when risk is elevated.",
    { x: 7.15, y: 5.4, w: 5.3, h: 0.65, fontSize: 14, italic: true, color: C.accent4, margin: 0, isTextBox: true });
  s.addNotes("[0:45 to 2:00] First, why this matters. Big drops don't happen often. About 9% of months since 1990 fell 5% or more, so in a typical year you'd expect roughly one. But when they happen, they hurt: October 2008 alone was down almost 17%. They also tend to come in runs. Nine of the 39 drops came right after another drop, which matters for the statistics later, because it means months aren't independent. For anyone managing a portfolio, decisions like how much to hedge, how big a position to take, or where to set risk limits all depend on knowing when risk is elevated. So my question is whether the indicators people already watch, like VIX, credit spreads, the yield curve, Fed rate changes, and how the market has been trending, actually carry information about next month's downside risk.");

  // ================================================================ 3. data
  pres.addSection({ title: "Data" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data" });
  s.addText("Where the data comes from", { placeholder: "title" });
  await header(s, 3, "Data", fa.FaDatabase);
  const srcs = [
    ["Yahoo Finance", "S&P 500 Total Return index (dividends reinvested), daily since 1988", fa.FaChartArea],
    ["FRED (St. Louis Fed)", "VIX, 10y−2y yield curve, Baa credit spread, fed funds rate, via the free FRED API", fa.FaUniversity],
  ];
  for (let i = 0; i < 2; i++) {
    const x = M + i * 6.17;
    card(s, x, 1.55, 5.95, 1.45, `src${i}`);
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 1.98, w: 0.6, h: 0.6, fill: { color: C.accent2 }, line: { type: "none" } });
    s.addImage({ data: await icon(srcs[i][2]), x: x + 0.45, y: 2.13, w: 0.3, h: 0.3 });
    s.addText(srcs[i][0], { x: x + 1.15, y: 1.72, w: 4.6, h: 0.45, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true });
    s.addText(srcs[i][1], { x: x + 1.15, y: 2.17, w: 4.6, h: 0.7, fontSize: 14, color: C.text2, margin: 0, isTextBox: true });
  }
  const steps = [["Download", "yfinance + FRED API, raw files saved by date", fa.FaCloudDownloadAlt],
                 ["Build", "441 monthly rows, quality checks", fa.FaTable],
                 ["Analyze", "EDA, 11 models, cross-validation", fa.FaFlask],
                 ["Publish", "GitHub Actions reruns it all", fa.FaGithub]];
  for (let i = 0; i < steps.length; i++) {
    const x = M + i * 3.1;
    s.addShape(pres.shapes.OVAL, { x: x + 0.95, y: 3.35, w: 0.75, h: 0.75, fill: { color: C.text1 }, line: { type: "none" } });
    s.addImage({ data: await icon(steps[i][2]), x: x + 1.13, y: 3.53, w: 0.39, h: 0.39 });
    s.addText(steps[i][0], { x: x, y: 4.18, w: 2.65, h: 0.4, fontSize: 16, bold: true, align: "center", color: C.text1, margin: 0, isTextBox: true });
    s.addText(steps[i][1], { x: x, y: 4.55, w: 2.65, h: 0.6, fontSize: 14, align: "center", color: C.text2, margin: 0, isTextBox: true });
    if (i < steps.length - 1)
      s.addImage({ data: await icon(fa.FaArrowRight, HEX.accent3), x: x + 2.72, y: 3.58, w: 0.3, h: 0.3 });
  }
  card(s, M, 5.45, 12.13, 1.2, "timing", C.text1);
  s.addText([{ text: "End of month t:  ", options: { bold: true, color: C.accent4 } },
             { text: "measure every indicator", options: { color: C.background1 } }],
    { x: M + 0.4, y: 5.6, w: 5.2, h: 0.9, fontSize: 18, valign: "middle", margin: 0, isTextBox: true });
  s.addImage({ data: await icon(fa.FaLongArrowAltRight, HEX.accent4), x: 6.3, y: 5.8, w: 0.6, h: 0.5 });
  s.addText([{ text: "Month t+1:  ", options: { bold: true, color: C.accent4 } },
             { text: "did the S&P 500 fall 5% or more?", options: { color: C.background1 } }],
    { x: 7.2, y: 5.6, w: 5.3, h: 0.9, fontSize: 18, valign: "middle", margin: 0, isTextBox: true });
  s.addNotes("[2:00 to 3:30] All the data is free and public. The S&P 500 comes from Yahoo Finance, and I use the total return version, so dividends are included and it reflects what an investor actually earned. Everything else comes from FRED, the St. Louis Fed's economic database, which I pulled through its free API. I wrote the pipeline as a set of numbered Python scripts: download the raw data and save it with the date, build one row per month with quality checks, run the analysis, and publish. A GitHub Actions workflow reruns everything on GitHub's servers whenever the code changes, so every number in the report matches the code. The most important design choice is timing. Every indicator is measured at the end of month t, and the outcome is what happens in month t+1. So the model only ever uses information you would actually have had at the time. That gives 441 months, from February 1990 to October 2026.");

  // ================================================================ 4. EDA
  pres.addSection({ title: "EDA" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "EDA" });
  s.addText("Drops cluster in stressful times", { placeholder: "title" });
  await header(s, 4, "EDA", fa.FaSearch);
  const maxIdx = D.blocks.events.indexOf(Math.max(...D.blocks.events));
  s.addChart(pres.charts.BAR, [{ name: "Months with a 5%+ drop", labels: D.blocks.labels, values: D.blocks.events }], {
    x: M, y: 1.45, w: 7.4, h: 4.9, barDir: "col", ...axisFont, objectName: "blockChart",
    chartColors: D.blocks.events.map((_, i) => (i === maxIdx ? HEX.accent1 : HEX.accent3)),
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: HEX.dk2, dataLabelFontSize: 12,
    showTitle: true, title: "Months followed by a 5%+ drop, by 5-year block", titleFontSize: 14, titleColor: HEX.dk2,
    showLegend: false, valAxisHidden: true, valGridLine: { style: "none" },
    catAxisLabelFontSize: 11 });
  const callouts = [["22 vs 17", "median VIX right before a drop month vs. all other months", C.accent1],
                    ["23% vs 7%", "chance of a drop right after a drop month vs. otherwise", C.accent1],
                    ["2.0× vs 2.8×", "VIX's odds ratio for big drops vs. big rallies: it flags both", C.accent2]];
  for (let i = 0; i < callouts.length; i++) {
    const y = 1.55 + i * 1.62;
    card(s, 8.35, y, 4.38, 1.4, `call${i}`);
    s.addText(callouts[i][0], { x: 8.65, y: y + 0.13, w: 3.9, h: 0.6, fontSize: 28, bold: true,
      fontFace: THEME.headFontFace, color: callouts[i][2], margin: 0, isTextBox: true });
    s.addText(callouts[i][1], { x: 8.65, y: y + 0.72, w: 3.9, h: 0.6, fontSize: 14, color: C.text2, margin: 0, isTextBox: true });
  }
  s.addNotes("[3:30 to 5:00] Three things stood out in the exploration. First, drops cluster. This chart counts the months followed by a big drop in each five-year block: 11 of the 39 came during the dot-com bust, with more around 2008, 2020, and 2022, and only one in the early nineties. Second, VIX is usually elevated before a drop: the median is about 22 right before a drop month, compared with about 17 otherwise. And drops come in runs: the chance of a drop is 23% right after a drop month, versus 7% otherwise, which is why I use standard errors that allow for correlation over time. The third finding turned out to be the big story: VIX is actually more strongly linked to big rallies than to big drops. I'll come back to that. One more detail: I used the log of VIX, because a jump from 12 to 17 matters much more than one from 50 to 55.");

  // ================================================================ 5. analysis 1
  pres.addSection({ title: "Analysis" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText("Simple beat complex on unseen years", { placeholder: "title" });
  await header(s, 5, "Analysis", fa.FaBalanceScale);
  card(s, M, 1.55, 4.6, 4.85, "method");
  s.addText("How I tested it", { x: M + 0.35, y: 1.8, w: 4.0, h: 0.45, fontSize: 20, bold: true,
    fontFace: THEME.headFontFace, color: C.text1, margin: 0, isTextBox: true });
  s.addText([
    { text: "Logistic regression: chance of a 5%+ drop next month", options: { bullet: true, breakLine: true } },
    { text: "11 models, from VIX alone to all indicators, splines, lasso, and interactions", options: { bullet: true, breakLine: true } },
    { text: "Time-series cross-validation: train on the past, predict the next year, roll forward (2005–2026)", options: { bullet: true, breakLine: true } },
    { text: "Score: Brier skill vs. the historical average (above 0 = better)", options: { bullet: true } },
  ], { x: M + 0.35, y: 2.35, w: 4.0, h: 3.4, fontSize: 15, color: C.text2, paraSpaceAfter: 8, valign: "top", margin: 0, isTextBox: true });
  s.addChart(pres.charts.BAR, [{ name: "Brier skill", labels: D.bss.labels, values: D.bss.values }], {
    x: 5.55, y: 1.45, w: 7.2, h: 4.95, barDir: "bar", ...axisFont, objectName: "bssChart",
    chartColors: D.bss.models.map((m) => (m === "M1" ? HEX.accent1 : HEX.accent3)),
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.000;−0.000;0.000",
    dataLabelColor: HEX.dk2, dataLabelFontSize: 11, showTitle: true,
    catAxisLabelPos: "low", valAxisMinVal: -0.1, valAxisMaxVal: 0.1,
    title: "Out-of-sample Brier skill, 2005–2026 (higher is better)", titleFontSize: 14, titleColor: HEX.dk2,
    showLegend: false, valAxisHidden: true, valGridLine: { style: "none" }, catAxisLabelFontSize: 12 });
  s.addText("The best in-sample model (VIX + macro + interaction) ranked 8th of 9 on unseen years",
    { x: 5.75, y: 6.42, w: 6.9, h: 0.4, fontSize: 13, italic: true, color: C.accent1, margin: 0, isTextBox: true });
  s.addNotes("[5:00 to 6:30] For the modeling, I used logistic regression, since the outcome is a yes or no: did the market fall 5% or more next month. I built up from VIX alone, to macro indicators, to all seven indicators together, plus curved effects, a lasso, and an interaction that came out of the instructor's feedback. Eleven models in total. On the full sample, the bigger models looked better. But the real test is predicting years a model hasn't seen. So every January from 2005 on, I refit every model using only earlier data and had it predict the next year. This chart shows how much better each model's probabilities were than just using the historical average. The ranking flipped: VIX alone came out on top, and the model that fit best in-sample ranked eighth of nine. With only 39 drops, the extra predictors mostly fit noise. So the final model is the simplest one: VIX alone.");

  // ================================================================ 6. analysis 2
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText("The final model: VIX alone", { placeholder: "title" });
  await header(s, 6, "Analysis", fa.FaBullseye);
  card(s, M, 1.55, 4.6, 4.85, "bigstat", C.text1);
  s.addText("4.6×", { x: M + 0.35, y: 1.9, w: 4.0, h: 1.4, fontSize: 72, bold: true,
    fontFace: THEME.headFontFace, color: C.accent1, margin: 0, isTextBox: true });
  s.addText("higher odds of a 5%+ drop next month for every doubling of VIX",
    { x: M + 0.35, y: 3.3, w: 3.9, h: 0.9, fontSize: 17, color: C.background1, margin: 0, isTextBox: true });
  s.addText([
    { text: "95% CI: 2.4× to 8.9×", options: { bullet: true, breakLine: true } },
    { text: "Out-of-sample AUC 0.71", options: { bullet: true, breakLine: true } },
    { text: "Riskiest 20% of months caught 42% of drops", options: { bullet: true } },
  ], { x: M + 0.35, y: 4.35, w: 4.0, h: 1.7, fontSize: 15, color: C.background2, paraSpaceAfter: 6, valign: "top", margin: 0, isTextBox: true });
  s.addChart(pres.charts.BAR, [{ name: "Chance of a 5%+ drop", labels: D.probs.vix.map((v) => `VIX ${v}`), values: D.probs.p }], {
    x: 5.55, y: 1.45, w: 7.2, h: 4.95, barDir: "col", ...axisFont, objectName: "probChart",
    chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%",
    dataLabelColor: HEX.dk2, dataLabelFontSize: 13, showTitle: true,
    title: "Predicted chance of a 5%+ drop next month", titleFontSize: 14, titleColor: HEX.dk2,
    showLegend: false, valAxisHidden: true, valGridLine: { style: "none" }, catAxisLabelFontSize: 13 });
  s.addNotes("[6:30 to 7:45] Here is the final model in plain numbers. Each doubling of VIX goes with about 4.6 times higher odds of a 5% drop the next month, with a confidence interval from about 2.4 to 8.9. In probability terms, which is easier to think about: when VIX is a calm 15, there's about a 5% chance of a big drop the next month. At 20, about 9%. At 30, almost 19%. And at 40, which only happens in real crises, about 30%. On years it hadn't seen, the model ranks risky months above calm ones with an AUC of 0.71, and the 20% of months it flagged as riskiest contained 42% of all the drops. So it's useful, but it's not a crystal ball.");

  // ================================================================ 7. analysis 3
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText("Volatility, not direction", { placeholder: "title" });
  await header(s, 7, "Analysis", fa.FaExchangeAlt);
  s.addChart(pres.charts.BAR, [
    { name: "5%+ drop next month", labels: D.groups.labels, values: D.groups.drop },
    { name: "5%+ rally next month", labels: D.groups.labels, values: D.groups.rally }], {
    x: M, y: 1.45, w: 7.9, h: 4.95, barDir: "col", barGrouping: "clustered", ...axisFont, objectName: "dirChart",
    chartColors: [HEX.accent1, HEX.accent2], showValue: false, showTitle: true,
    title: "Share of months followed by a big drop or a big rally, by VIX level", titleFontSize: 14, titleColor: HEX.dk2,
    showLegend: true, legendPos: "t", legendFontSize: 12, legendColor: HEX.dk2,
    valAxisLabelFormatCode: "0%", showCatAxisTitle: true, catAxisTitle: "VIX at month-end (eight equal-size groups)",
    catAxisTitleFontSize: 11, catAxisTitleColor: HEX.accent6 });
  const vcall = [["19 vs 9", "rallies vs. drops after the 45 highest-VIX months", C.accent2],
                 ["p = 0.46", "given a big move, VIX can't tell which way it will go", C.accent1],
                 ["AUC 0.80", "for predicting a big move in either direction, out of sample", C.text1]];
  for (let i = 0; i < vcall.length; i++) {
    const y = 1.55 + i * 1.62;
    card(s, 8.85, y, 3.88, 1.4, `vcall${i}`);
    s.addText(vcall[i][0], { x: 9.15, y: y + 0.13, w: 3.4, h: 0.6, fontSize: 28, bold: true,
      fontFace: THEME.headFontFace, color: vcall[i][2], margin: 0, isTextBox: true });
    s.addText(vcall[i][1], { x: 9.15, y: y + 0.72, w: 3.45, h: 0.62, fontSize: 14, color: C.text2, margin: 0, isTextBox: true });
  }
  s.addNotes("[7:45 to 9:15] This is the most important finding in the project. The red bars show how often each VIX level was followed by a big drop, and the blue bars show how often it was followed by a big rally. As VIX rises, the chance of a big drop goes up, but the chance of a big rally goes up even faster. After the 45 highest-VIX months, there were 19 big rallies and only 9 big drops. Think of spring 2009 or April 2020: panic peaked, and then the market bounced hard. And if you only look at months that did move 5% or more in either direction, VIX can't tell you which way: the p-value is 0.46. So VIX predicts that a big move is coming, very well in fact, with an out-of-sample AUC of 0.80, but it doesn't predict the direction.");

  // ================================================================ 8. demo
  pres.addSection({ title: "Demo" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Demo" });
  s.addText(`Live call: ${NEXT_MONTH}`, { placeholder: "title" });
  await header(s, 8, "Demo", fa.FaBolt);
  const yearLabels = D.oos.dates.map((d) => {
    const [mon, yr] = d.split(" ");
    return mon === "Jan" && (Number(yr) - 2005) % 3 === 0 ? yr : "";
  });
  s.addChart([
    { type: pres.charts.BAR, data: [{ name: "Month followed by a 5%+ drop", labels: yearLabels,
        values: D.oos.events.map((v) => (v === null ? 0 : v)) }],
      options: { chartColors: [HEX.accent1], barGapWidthPct: 0 } },
    { type: pres.charts.LINE, data: [
        { name: "Model's predicted chance (out of sample)", labels: yearLabels, values: D.oos.m1 },
        { name: "Historical average", labels: yearLabels, values: D.oos.m0 }],
      options: { chartColors: [HEX.dk2, HEX.accent3], lineSize: 1.5, lineDataSymbol: "none" } },
  ], { x: M, y: 1.45, w: 7.9, h: 4.95, ...axisFont, objectName: "oosChart", showTitle: true,
    title: "Each year predicted using only earlier data, 2005–2026", titleFontSize: 14, titleColor: HEX.dk2,
    showLegend: true, legendPos: "t", legendFontSize: 11, legendColor: HEX.dk2,
    valAxisLabelFormatCode: "0%", valAxisMinVal: 0, valAxisMaxVal: 0.65, catAxisLabelRotate: 0,
    catAxisLabelFontSize: 11 });
  card(s, 8.85, 1.55, 3.88, 4.85, "call", C.text1);
  s.addText(`VIX on ${D.vix_date}: ${D.vix_now.toFixed(1)}`, { x: 9.15, y: 1.8, w: 3.4, h: 0.45, fontSize: 16,
    bold: true, color: C.accent4, margin: 0, isTextBox: true });
  s.addText(pct(D.drop.p), { x: 9.15, y: 2.3, w: 3.4, h: 0.9, fontSize: 48, bold: true,
    fontFace: THEME.headFontFace, color: C.accent1, margin: 0, isTextBox: true });
  s.addText(`chance of a 5%+ drop in ${NEXT_MONTH.split(" ")[0]} (average month: ${pct(D.drop.base)})`, { x: 9.15, y: 3.15, w: 3.4,
    h: 0.75, fontSize: 14, color: C.background2, margin: 0, isTextBox: true });
  s.addText(pct(D.rally.p), { x: 9.15, y: 4.05, w: 3.4, h: 0.9, fontSize: 48, bold: true,
    fontFace: THEME.headFontFace, color: C.accent2, margin: 0, isTextBox: true });
  s.addText(`chance of a 5%+ rally (average month: ${pct(D.rally.base)})`, { x: 9.15, y: 4.9, w: 3.4,
    h: 0.75, fontSize: 14, color: C.background2, margin: 0, isTextBox: true });
  s.addText("Both sides rise: a bigger move, not a direction", { x: 9.15, y: 5.7, w: 3.45, h: 0.5,
    fontSize: 13, italic: true, color: C.accent4, margin: 0, isTextBox: true });
  s.addNotes("[9:15 to 10:30] Here's the model in action. The black line is what it would have predicted each month since 2005, using only the data available at the time, and the red bars mark the months that were followed by a drop. You can see the risk spike in 2008, 2011, 2020, and 2022, right where the drops cluster. Now the live call. On November 30th, VIX closed at about 22. The model says there's a 10.3% chance of a 5% drop this December, a bit above the 8.8% for an average month. But the same VIX level also says there's an 18% chance of a 5% rally, up from 15%. Both sides go up, which is exactly the volatility-not-direction point from the last slide. We'll find out in three weeks. [Optional live demo, about 30 seconds: open the GitHub repo, show the Actions tab rerunning the pipeline, then open report/final_report.pdf.]");

  // ================================================================ 9. final thoughts
  pres.addSection({ title: "Final thoughts" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Final thoughts" });
  s.addText("What holds up, and what to watch", { placeholder: "title" });
  await header(s, 9, "Final thoughts", fa.FaClipboardCheck);
  const cols = [
    ["Holds up", HEX.accent5, fa.FaCheckCircle, [
      "Same effect without 2008–09 or 2020",
      "Stable before and after 2008",
      "Stronger for bigger drops: 8.6× at 7%",
      "Log VIX beats raw; month-end beats 5-day average"]],
    ["Watch out for", HEX.accent4, fa.FaExclamationCircle, [
      "Only 39 drops, so estimates are noisy",
      "Out-of-sample skill interval includes zero",
      "Part of the skill comes from 2008–09",
      "Association, not causation: VIX reflects fear, it doesn't cause drops"]],
  ];
  for (let i = 0; i < 2; i++) {
    const x = M + i * 6.17;
    card(s, x, 1.55, 5.95, 4.85, `col${i}`);
    s.addShape(pres.shapes.OVAL, { x: x + 0.35, y: 1.85, w: 0.6, h: 0.6, fill: { color: cols[i][1] }, line: { type: "none" } });
    s.addImage({ data: await icon(cols[i][2]), x: x + 0.5, y: 2.0, w: 0.3, h: 0.3 });
    s.addText(cols[i][0], { x: x + 1.15, y: 1.85, w: 4.5, h: 0.6, fontSize: 22, bold: true,
      fontFace: THEME.headFontFace, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
    s.addText(cols[i][3].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < cols[i][3].length - 1 } })),
      { x: x + 0.45, y: 2.8, w: 5.2, h: 3.4, fontSize: 18, color: C.text2, paraSpaceAfter: 18, valign: "top", margin: 0, isTextBox: true });
  }
  s.addNotes("[10:30 to 11:20] So how much should we trust this? The VIX effect holds up well. It's about the same with 2008 or 2020 removed, it's stable before and after 2008, and it gets stronger for bigger drops: at a 7% threshold the odds ratio is about 8.6. The instructor also suggested trying the average or maximum VIX over the last week of the month and capping outliers, and neither changed the result. But there are real limits. There are only 39 drops, so every estimate is noisy, and the interval for out-of-sample skill includes zero. Part of that skill comes from 2008. And these are associations, not causes: VIX reflects fear in the market, it doesn't cause the drops.");

  // ================================================================ 10. conclusion
  pres.addSection({ title: "Conclusion" });
  s = pres.addSlide({ masterName: "DARK_CLOSING", sectionTitle: "Conclusion" });
  s.addText("Takeaways", { placeholder: "title" });
  const take = [["VIX carries real signal", "about 4.6× higher odds of a big drop per doubling, robust across crises"],
                ["Simpler was better", "richer models won in-sample but lost on unseen years"],
                ["It measures volatility, not direction", "use it to size risk and hedges, not to time the market"]];
  for (let i = 0; i < take.length; i++) {
    const y = 1.85 + i * 1.3;
    s.addText(String(i + 1), { x: M, y: y, w: 0.7, h: 0.9, fontSize: 40, bold: true, fontFace: THEME.headFontFace,
      color: C.accent1, margin: 0, valign: "top", isTextBox: true });
    s.addText(take[i][0], { x: M + 0.85, y: y + 0.02, w: 7.0, h: 0.5, fontSize: 24, bold: true,
      fontFace: THEME.headFontFace, color: C.background1, margin: 0, isTextBox: true });
    s.addText(take[i][1], { x: M + 0.85, y: y + 0.52, w: 7.0, h: 0.45, fontSize: 16, color: C.background2, margin: 0, isTextBox: true });
  }
  s.addShape(pres.shapes.OVAL, { x: 9.05, y: 1.75, w: 3.4, h: 3.4, fill: { color: C.accent1 },
    line: { type: "none" }, objectName: "!!orb" });
  s.addImage({ data: await icon(fa.FaComments), x: 10.3, y: 2.35, w: 0.9, h: 0.9, objectName: "!!orbicon" });
  s.addText([{ text: "Thank you", options: { fontSize: 30, bold: true, breakLine: true, fontFace: THEME.headFontFace } },
             { text: "Questions?", options: { fontSize: 18 } }], {
    x: 9.15, y: 3.3, w: 3.2, h: 1.3, align: "center", valign: "top", color: C.background1, margin: 0,
    isTextBox: true, objectName: "!!orbtext" });
  s.addText([{ text: "Code, data, and report: ", options: { color: C.accent3 } },
             { text: "github.com/avinashsriram1/ADSP-31011-Statistical-Models-for-Data-Science",
               options: { color: C.accent2, hyperlink: { url: "https://github.com/avinashsriram1/ADSP-31011-Statistical-Models-for-Data-Science/tree/main/Final%20Project" } } }],
    { x: M, y: 6.3, w: 12, h: 0.4, fontSize: 14, margin: 0, isTextBox: true });
  s.addNotes("[11:20 to 12:00] To wrap up, three takeaways. One: VIX carries real information about next month's downside risk, about 4.6 times higher odds per doubling, and it holds up across crises. Two: simpler was better. The richer models looked great in-sample but lost on years they hadn't seen. Three: VIX measures volatility, not direction, so it's useful for sizing risk and hedges, but not for timing when to get out of the market. All the code, data, and the full report are on GitHub. Thank you, and I'm happy to take questions.");

  await pres.writeFile({ fileName: OUT });
  if (applyTheme) await applyTheme(OUT, THEME);
  else console.warn("apply_theme.js not found: theme colors not written");
  console.log("wrote", OUT);
})();
