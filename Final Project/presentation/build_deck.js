// Builds the final presentation as a story: one idea per slide, details in the speaker notes.
// Structured deck: theme -> layouts -> sections -> slides. Morph transitions are added afterwards
// by add_transitions.py (objects named "!!..." glide between slides).
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const fs = require("fs");
let applyTheme = null;  // optional: writes the theme colors into the deck
for (const m of ["./apply_theme.js", "/mnt/skills/public/pptx/scripts/apply_theme.js"]) {
  try { ({ applyTheme } = require(m)); break; } catch (e) { /* try the next location */ }
}

const D = JSON.parse(fs.readFileSync(__dirname + "/data.json", "utf8"));
const OUT = __dirname + "/final_presentation.pptx";
const NEXT_MONTH = (() => {
  const dt = new Date(D.vix_date);
  return new Date(dt.getFullYear(), dt.getMonth() + 1, 1).toLocaleString("en-US", { month: "long", year: "numeric" });
})();
const THEME = {
  name: "Market Stress", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "2B3645", lt2: "F1F3F6", accent1: "B03A2E", accent2: "2E86C1",
            accent3: "8A97A8", accent4: "D4A23A", accent5: "3C8D6E", accent6: "5B6B7F", hlink: "2E86C1", folHlink: "5B6B7F" },
};
const HEX = THEME.colors;
const pct = (x, d = 1) => `${(100 * x).toFixed(d)}%`;

async function icon(Comp, color = "FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "Predicting Large Monthly S&P 500 Declines";
  pres.author = "Avinash Sriram";
  pres.subject = "ADSP 31011 final presentation";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const W = 13.333, H = 7.5, M = 0.6;

  // ---------------------------------------------------------------- layouts
  pres.defineSlideMaster({
    title: "DARK_TITLE", background: { color: C.text1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: M, y: 2.0, w: 7.6, h: 2.0, fontSize: 44,
      bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "Title" } }],
  });
  pres.defineSlideMaster({
    title: "DARK_CLOSING", background: { color: C.text1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: 8.0, h: 1.0, fontSize: 40,
      bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "Title" } }],
  });
  pres.defineSlideMaster({
    title: "STORY", background: { color: C.background1 }, margin: [0.6, 0.6, 0.7, 0.6],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 1.5, y: 0.38, w: 9.6, h: 0.9, fontSize: 32,
        bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "Title" } },
      { text: { text: "Predicting Large Monthly S&P 500 Declines  ·  Avinash Sriram",
        options: { x: M, y: H - 0.5, w: 7, h: 0.3, fontSize: 10, color: C.accent3, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: H - 0.5, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
  });

  // ---------------------------------------------------------------- helpers
  const shadow = () => ({ type: "outer", color: "1B2430", blur: 8, offset: 2, angle: 90, opacity: 0.12 });
  const card = (s, x, y, w, h, fill = C.background2) => s.addShape(pres.shapes.ROUNDED_RECTANGLE,
    { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { type: "none" }, shadow: shadow() });
  const txt = (s, t, o) => s.addText(t, { margin: 0, isTextBox: true, ...o });
  async function header(s, chapter, Ico) {
    s.addShape(pres.shapes.OVAL, { x: M, y: 0.48, w: 0.7, h: 0.7, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "!!orb" });
    s.addImage({ data: await icon(Ico), x: M + 0.17, y: 0.65, w: 0.36, h: 0.36, objectName: "!!orbicon" });
    txt(s, chapter.toUpperCase(), { x: W - M - 2.4, y: 0.65, w: 2.4, h: 0.4, fontSize: 11, bold: true, color: C.accent6,
      align: "right", charSpacing: 2, objectName: "!!chapter" });
  }
  const chartBase = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
    titleFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelColor: HEX.accent6, valAxisLabelColor: HEX.accent6,
    catAxisLabelFontSize: 13, valAxisLabelFontSize: 12, valGridLine: { color: "E3E7EC", size: 0.75 },
    catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false, showLegend: false };
  let s;

  // ================================================================ 1. title
  pres.addSection({ title: "Opening" });
  s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Opening" });
  s.addText("Predicting Large Monthly S&P 500 Declines", { placeholder: "title" });
  txt(s, "ADSP 31011  ·  Statistical Models for Data Science", { x: M, y: 4.25, w: 7.6, h: 0.45, fontSize: 20, color: C.background2 });
  txt(s, "Avinash Sriram", { x: M, y: 4.8, w: 7.6, h: 0.45, fontSize: 20, bold: true, color: C.accent4 });
  s.addShape(pres.shapes.OVAL, { x: 8.9, y: 1.6, w: 3.7, h: 3.7, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "!!orb" });
  s.addImage({ data: await icon(fa.FaChartLine), x: 10.15, y: 2.85, w: 1.2, h: 1.2, objectName: "!!orbicon" });
  s.addNotes("[0:00 to 0:20] Hi everyone, I'm Avinash. My project is about predicting large monthly declines in the " +
    "S&P 500, and whether the warning signs investors watch actually work.");

  // ================================================================ 2. the chase
  pres.addSection({ title: "The question" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The question" });
  s.addText("Everyone wants to spot the next big drop", { placeholder: "title" });
  await header(s, "The market", fa.FaGlobeAmericas);
  const mLabels = D.market.dates.map((d) => { const [m, y] = d.split(" "); return m === "Jan" && Number(y) % 5 === 0 ? y : ""; });
  s.addChart(pres.charts.LINE, [{ name: "S&P 500 Total Return index", labels: mLabels, values: D.market.level }], {
    ...chartBase, x: M, y: 1.95, w: W - 2 * M, h: 4.1, chartColors: [HEX.dk2], lineSize: 2.25, lineDataSymbol: "none",
    valAxisLogScaleBase: 10, valAxisHidden: true, valGridLine: { style: "none" }, catAxisLabelRotate: 0 });
  txt(s, [{ text: "The S&P 500 since 1990: up over time, but with painful drops along the way  ", options: { color: C.accent6 } },
           { text: "(2000–02, 2008, 2020)", options: { color: C.accent1, italic: true } }],
    { x: M, y: 1.35, w: W - 2 * M, h: 0.5, fontSize: 18 });
  txt(s, "Investors, risk managers, and hedgers all try to spot the warning signs before a big drop hits.",
    { x: M, y: 6.2, w: W - 2 * M, h: 0.5, fontSize: 18, color: C.text2 });
  s.addNotes("[0:20 to 1:10] Over the long run, the stock market goes up. This is the S&P 500 since 1990, including " +
    "dividends. But the path isn't smooth: the dot-com bust, the 2008 financial crisis, COVID in 2020. Every one of those " +
    "drops was expensive for anyone caught off guard. That's why so many people, from individual investors to risk " +
    "managers at big funds, spend so much effort trying to spot the warning signs before a big drop hits.");

  // ================================================================ 3. how rare
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The question" });
  s.addText("Big drops are rare", { placeholder: "title" });
  await header(s, "The market", fa.FaGlobeAmericas);
  const cols = 21, sq = 0.205, gap = 0.03, gx = M + 0.1, gy = 1.55;
  D.waffle.forEach((e, i) => {
    const r = Math.floor(i / cols), c = i % cols;
    s.addShape(pres.shapes.RECTANGLE, { x: gx + c * (sq + gap), y: gy + r * (sq + gap), w: sq, h: sq,
      fill: { color: e ? HEX.accent1 : "D5DBE2" }, line: { type: "none" } });
  });
  txt(s, "39", { x: 6.4, y: 1.75, w: 6.3, h: 1.4, fontSize: 96, bold: true, fontFace: THEME.headFontFace, color: C.accent1 });
  txt(s, "months since 1990 when the S&P 500 fell 5% or more", { x: 6.4, y: 3.2, w: 6.0, h: 0.9, fontSize: 24, color: C.text1 });
  txt(s, "out of 441, or about one month in eleven", { x: 6.4, y: 4.15, w: 6.0, h: 0.5, fontSize: 18, color: C.accent6 });
  txt(s, "Each square is one month, Feb 1990 to Oct 2026", { x: gx, y: gy + 21 * (sq + gap) + 0.08, w: 5.0, h: 0.3,
    fontSize: 11, color: C.accent3 });
  s.addNotes("[1:10 to 2:00] So how often does a big drop actually happen? Each square here is one month since 1990, " +
    "441 in total. The red ones are months when the S&P 500 fell 5% or more. There are 39 of them, about one month in " +
    "eleven. So big drops are rare. But when they come, they hurt: the worst, October 2008, was down almost 17%. And " +
    "you can already see something in the grid: the red squares aren't spread evenly.");

  // ================================================================ 4. the question
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The question" });
  s.addText("The question", { placeholder: "title" });
  await header(s, "The question", fa.FaQuestion);
  card(s, M, 1.6, W - 2 * M, 1.85, C.text1);
  txt(s, "Can the warning signs investors already watch tell us when a 5%+ drop next month is more likely?",
    { x: M + 0.5, y: 1.75, w: W - 2 * M - 1.0, h: 1.55, fontSize: 28, bold: true, fontFace: THEME.headFontFace,
      color: C.background1, valign: "middle" });
  const signs = [["VIX", "expected volatility", fa.FaTachometerAlt], ["Credit spread", "stress in corporate debt", fa.FaFileInvoiceDollar],
                 ["Yield curve", "classic recession signal", fa.FaChartBar], ["Fed rate", "easing or tightening", fa.FaUniversity],
                 ["Market trend", "momentum and drawdowns", fa.FaChartArea]];
  for (let i = 0; i < signs.length; i++) {
    const x = M + i * 2.43;
    s.addShape(pres.shapes.OVAL, { x: x + 0.72, y: 3.95, w: 0.85, h: 0.85, fill: { color: C.accent2 }, line: { type: "none" } });
    s.addImage({ data: await icon(signs[i][2]), x: x + 0.93, y: 4.16, w: 0.43, h: 0.43 });
    txt(s, signs[i][0], { x, y: 4.95, w: 2.3, h: 0.45, fontSize: 18, bold: true, align: "center", color: C.text1 });
    txt(s, signs[i][1], { x, y: 5.4, w: 2.3, h: 0.45, fontSize: 14, align: "center", color: C.accent6 });
  }
  s.addNotes("[2:00 to 2:45] That leads to my question: can the warning signs investors already watch tell us when a " +
    "big drop next month is more likely? I looked at five of them. VIX, the market's fear gauge, measures how much " +
    "volatility traders expect. The credit spread shows stress in corporate borrowing. The yield curve is a classic " +
    "recession signal. Fed rate changes show whether the Fed is easing or tightening. And the market's own trend: how " +
    "far it has run up or fallen.");

  // ================================================================ 5. the data
  pres.addSection({ title: "The data" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The data" });
  s.addText("To answer it, I built 36 years of monthly data", { placeholder: "title" });
  await header(s, "The data", fa.FaDatabase);
  const srcs = [["Yahoo Finance", "S&P 500, with dividends", fa.FaChartLine], ["FRED", "St. Louis Fed: VIX, rates, spreads", fa.FaUniversity]];
  for (let i = 0; i < 2; i++) {
    const y = 1.7 + i * 1.7;
    card(s, M, y, 5.2, 1.4);
    s.addShape(pres.shapes.OVAL, { x: M + 0.35, y: y + 0.35, w: 0.7, h: 0.7, fill: { color: C.accent2 }, line: { type: "none" } });
    s.addImage({ data: await icon(srcs[i][2]), x: M + 0.53, y: y + 0.53, w: 0.34, h: 0.34 });
    txt(s, srcs[i][0], { x: M + 1.3, y: y + 0.25, w: 3.7, h: 0.5, fontSize: 22, bold: true, color: C.text1 });
    txt(s, srcs[i][1], { x: M + 1.3, y: y + 0.75, w: 3.7, h: 0.45, fontSize: 16, color: C.accent6 });
  }
  txt(s, "Free and public, 441 months (1990–2026)", { x: M, y: 5.25, w: 5.2, h: 0.45, fontSize: 16, italic: true, color: C.accent6 });
  card(s, 6.4, 1.7, 6.33, 4.0, C.text1);
  txt(s, "The rule: no peeking at the future", { x: 6.8, y: 1.95, w: 5.6, h: 0.5, fontSize: 20, bold: true,
    fontFace: THEME.headFontFace, color: C.accent4 });
  s.addShape(pres.shapes.OVAL, { x: 7.05, y: 2.8, w: 1.7, h: 1.7, fill: { color: C.accent2 }, line: { type: "none" } });
  txt(s, "End of\nmonth", { x: 7.05, y: 3.2, w: 1.7, h: 0.9, fontSize: 16, bold: true, align: "center", color: C.background1 });
  s.addImage({ data: await icon(fa.FaLongArrowAltRight, HEX.accent4), x: 9.0, y: 3.35, w: 0.9, h: 0.6 });
  s.addShape(pres.shapes.OVAL, { x: 10.15, y: 2.8, w: 1.7, h: 1.7, fill: { color: C.accent1 }, line: { type: "none" } });
  txt(s, "Next\nmonth", { x: 10.15, y: 3.2, w: 1.7, h: 0.9, fontSize: 16, bold: true, align: "center", color: C.background1 });
  txt(s, "measure every warning sign", { x: 6.6, y: 4.65, w: 2.6, h: 0.6, fontSize: 14, align: "center", color: C.background2 });
  txt(s, "did the S&P 500 fall 5% or more?", { x: 9.7, y: 4.65, w: 2.6, h: 0.6, fontSize: 14, align: "center", color: C.background2 });
  s.addNotes("[2:45 to 3:45] To test that, I needed data. Everything is free and public: the S&P 500 from Yahoo Finance, " +
    "using the version that includes dividends, and every warning sign from FRED, the St. Louis Fed's database, pulled " +
    "through its free API. A set of Python scripts turns it into one row per month, 441 months from 1990 to 2026, and a " +
    "GitHub workflow reruns everything automatically, so every number traces back to code. The most important rule: " +
    "every warning sign is measured at the end of a month, and the outcome is what happens the next month. The model " +
    "never gets to peek at the future.");

  // ================================================================ 6. clue 1
  pres.addSection({ title: "The clues" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The clues" });
  s.addText("First clue: big drops cluster in stressful times", { placeholder: "title" });
  await header(s, "The clues", fa.FaSearch);
  const maxIdx = D.blocks.events.indexOf(Math.max(...D.blocks.events));
  s.addChart(pres.charts.BAR, [{ name: "Months followed by a 5%+ drop", labels: D.blocks.labels, values: D.blocks.events }], {
    ...chartBase, x: M, y: 1.45, w: W - 2 * M, h: 4.6, barDir: "col",
    chartColors: D.blocks.events.map((_, i) => (i === maxIdx ? HEX.accent1 : HEX.accent3)),
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: HEX.dk2, dataLabelFontSize: 16,
    valAxisHidden: true, valGridLine: { style: "none" }, barGapWidthPct: 60 });
  txt(s, "Number of big-drop months in each 5-year period", { x: M, y: 6.2, w: W - 2 * M, h: 0.45, fontSize: 16, color: C.accent6 });
  s.addNotes("[3:45 to 4:30] Before building any model, I looked for clues. The first one: big drops cluster. This " +
    "counts the big-drop months in each five-year period. Only one in the early nineties, but eleven during the dot-com " +
    "bust, and more around 2008, 2020, and 2022. They even come back to back: a drop is about three times as likely " +
    "right after another drop. So big drops happen when stress is building, which suggests stress indicators could see " +
    "them coming.");

  // ================================================================ 7. clue 2
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The clues" });
  s.addText("Second clue: VIX rises before big drops", { placeholder: "title" });
  await header(s, "The clues", fa.FaSearch);
  const vm = D.vix_median;
  const vals = [[vm.other, "All other months", HEX.accent3], [vm.before_drop, "Right before a big drop", HEX.accent1]];
  const baseY = 6.0, scale = 0.13;
  for (let i = 0; i < 2; i++) {
    const h = vals[i][0] * scale, x = 2.7 + i * 4.6;
    s.addShape(pres.shapes.RECTANGLE, { x, y: baseY - h, w: 2.6, h, fill: { color: vals[i][2] }, line: { type: "none" } });
    txt(s, vals[i][0].toFixed(0), { x, y: baseY - h - 1.05, w: 2.6, h: 1.0, fontSize: 54, bold: true,
      fontFace: THEME.headFontFace, align: "center", color: vals[i][2] === HEX.accent1 ? C.accent1 : C.accent6 });
    txt(s, vals[i][1], { x: x - 0.4, y: baseY + 0.1, w: 3.4, h: 0.45, fontSize: 16, align: "center", color: C.text2 });
  }
  txt(s, "Median VIX at the end of the month", { x: M, y: 1.35, w: W - 2 * M, h: 0.45, fontSize: 18, color: C.accent6 });
  s.addNotes("[4:30 to 5:15] The second clue is VIX, the fear gauge. In a typical month, VIX sits around 17. Right " +
    "before a big-drop month, it's around 22. The credit spread and the market's drawdown show the same pattern. So the " +
    "warning signs do look different before a drop. The question is whether that difference is strong and reliable " +
    "enough to actually forecast with.");

  // ================================================================ 8. models
  pres.addSection({ title: "The test" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The test" });
  s.addText("So I built models to test the clues", { placeholder: "title" });
  await header(s, "The test", fa.FaFlask);
  const stairs = ["VIX alone", "Macro signals", "Market trend", "All seven together", "Curves, lasso, interactions"];
  for (let i = 0; i < stairs.length; i++) {
    const x = M + 0.2 + i * 2.45, h = 0.8 + i * 0.75;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 6.0 - h, w: 2.25, h, rectRadius: 0.08,
      fill: { color: i === 0 ? HEX.accent1 : HEX.dk2 }, line: { type: "none" } });
    txt(s, stairs[i], { x: x + 0.1, y: 6.0 - h + 0.12, w: 2.05, h: 0.65, fontSize: 15, bold: true, color: C.background1, valign: "top" });
  }
  txt(s, "11 logistic regression models, each one adding complexity", { x: M, y: 1.35, w: W - 2 * M, h: 0.5, fontSize: 18, color: C.accent6 });
  txt(s, "simple", { x: M + 0.2, y: 6.1, w: 2.0, h: 0.4, fontSize: 14, italic: true, color: C.accent6 });
  txt(s, "complex", { x: W - M - 2.2, y: 6.1, w: 2.0, h: 0.4, fontSize: 14, italic: true, color: C.accent6, align: "right" });
  s.addNotes("[5:15 to 6:15] To turn the clues into predictions, I used logistic regression. It's the natural tool for " +
    "a yes-or-no question like did the market fall 5% or more next month, and it gives a probability. I built up step " +
    "by step, from VIX alone, to the macro signals, to the market's trend, to all seven together, and finally more " +
    "flexible versions: curved effects, a lasso that picks variables automatically, and interaction terms, one of which " +
    "came from the instructor's feedback. Eleven models in total. The natural expectation is that more information means " +
    "better predictions.");

  // ================================================================ 9. in-sample
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The test" });
  s.addText("On past data, the complex models looked best", { placeholder: "title" });
  await header(s, "The test", fa.FaFlask);
  const flipChart = (vals, hiIdx) => ({ ...chartBase, x: M, y: 1.95, w: W - 2 * M, h: 4.1, barDir: "bar",
    chartColors: vals.map((_, i) => (i === hiIdx ? HEX.accent1 : HEX.accent3)), showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.00", dataLabelColor: HEX.dk2, dataLabelFontSize: 16, valAxisHidden: true,
    valGridLine: { style: "none" }, valAxisMinVal: 0.5, valAxisMaxVal: 0.85, catAxisLabelFontSize: 16, barGapWidthPct: 45,
    catAxisOrientation: "maxMin", objectName: "!!flipchart" });
  const ins = D.flip.in_sample;
  s.addChart(pres.charts.BAR, [{ name: "Score on past data", labels: D.flip.labels, values: ins }],
    flipChart(ins, ins.indexOf(Math.max(...ins))));
  txt(s, "Accuracy score (AUC) when graded on the same data the models learned from. 0.5 = coin flip.",
    { x: M, y: 1.35, w: W - 2 * M, h: 0.5, fontSize: 18, color: C.accent6 });
  s.addNotes("[6:15 to 7:00] And at first, that's what happened. This score, called AUC, measures how well a model " +
    "ranks risky months above calm ones: 0.5 is a coin flip, 1 is perfect. Graded on the same data they learned from, " +
    "the more complex models score higher, and the most complex one, with an interaction term, scores best at 0.79. VIX " +
    "alone looks like the weakest. But grading a model on the data it learned from is like grading a student on the " +
    "exact questions they studied.");

  // ================================================================ 10. out of sample
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The test" });
  s.addText("But on years they had never seen, simple won", { placeholder: "title" });
  await header(s, "The test", fa.FaFlask);
  const oo = D.flip.out_of_sample;
  s.addChart(pres.charts.BAR, [{ name: "Score on unseen years", labels: D.flip.labels, values: oo }],
    flipChart(oo, oo.indexOf(Math.max(...oo))));
  txt(s, "Same score, but each year predicted by a model trained only on earlier years (2005–2026)",
    { x: M, y: 1.35, w: W - 2 * M, h: 0.5, fontSize: 18, color: C.accent6 });
  s.addNotes("[7:00 to 8:00] So I ran the real test. Every January from 2005 on, I retrained every model using only " +
    "the years before, and had it predict the year ahead, exactly like using it in real life. The ranking flipped. VIX " +
    "alone now scores best, and the most complex model drops to the bottom half. VIX alone also had the best accuracy on " +
    "the predicted probabilities themselves. Why? With only 39 big drops to learn from, the extra variables mostly " +
    "memorized noise from the past instead of learning a real pattern. So the winner is the simplest model: VIX alone.");

  // ================================================================ 11. the answer
  pres.addSection({ title: "The answer" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The answer" });
  s.addText("The answer: VIX alone carries the signal", { placeholder: "title" });
  await header(s, "The answer", fa.FaBullseye);
  s.addChart(pres.charts.BAR, [{ name: "Chance of a 5%+ drop next month", labels: D.probs.vix.map((v) => `VIX ${v}`), values: D.probs.p }], {
    ...chartBase, x: M, y: 1.95, w: 8.2, h: 4.4, barDir: "col", chartColors: [HEX.accent1], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelColor: HEX.dk2, dataLabelFontSize: 18,
    valAxisHidden: true, valGridLine: { style: "none" }, catAxisLabelFontSize: 15, barGapWidthPct: 50 });
  txt(s, "Chance of a 5%+ drop next month", { x: M, y: 1.35, w: 8.2, h: 0.5, fontSize: 18, color: C.accent6 });
  card(s, 9.2, 1.95, 3.53, 4.4, C.text1);
  txt(s, "4.6×", { x: 9.45, y: 2.6, w: 3.0, h: 1.3, fontSize: 72, bold: true, fontFace: THEME.headFontFace, color: C.accent1, align: "center" });
  txt(s, "higher odds for every doubling of VIX", { x: 9.45, y: 4.0, w: 3.0, h: 1.0, fontSize: 18, color: C.background1, align: "center" });
  s.addNotes("[8:00 to 8:50] So here's the answer in plain numbers. Every time VIX doubles, the odds of a big drop the " +
    "next month go up about 4.6 times. When VIX is a calm 15, there's about a 5% chance of a big drop next month. At 20, " +
    "about 9%. At 30, almost 19%. And at 40, which only happens in real crises, about 30%. On years it hadn't seen, the " +
    "20% of months it flagged as riskiest contained 42% of all the drops. Useful, but not a crystal ball.");

  // ================================================================ 12. the twist
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "The answer" });
  s.addText("The twist: VIX predicts size, not direction", { placeholder: "title" });
  await header(s, "The twist", fa.FaExchangeAlt);
  s.addChart(pres.charts.BAR, [
    { name: "Big drop next month", labels: D.groups.labels, values: D.groups.drop },
    { name: "Big rally next month", labels: D.groups.labels, values: D.groups.rally }], {
    ...chartBase, x: M, y: 1.95, w: 8.4, h: 4.45, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2],
    showLegend: true, legendPos: "t", legendFontSize: 15, legendColor: HEX.dk2, valAxisLabelFormatCode: "0%",
    catAxisLabelFontSize: 13, showCatAxisTitle: true, catAxisTitle: "VIX at the end of the month",
    catAxisTitleFontSize: 13, catAxisTitleColor: HEX.accent6 });
  txt(s, "Share of months followed by a 5%+ move", { x: M, y: 1.35, w: 8.4, h: 0.5, fontSize: 18, color: C.accent6 });
  card(s, 9.4, 1.95, 3.33, 4.45);
  txt(s, "After the 45 highest-VIX months", { x: 9.65, y: 2.2, w: 2.85, h: 0.75, fontSize: 16, color: C.accent6, align: "center" });
  txt(s, "19", { x: 9.65, y: 2.95, w: 2.85, h: 0.9, fontSize: 54, bold: true, fontFace: THEME.headFontFace, color: C.accent2, align: "center" });
  txt(s, "big rallies", { x: 9.65, y: 3.8, w: 2.85, h: 0.4, fontSize: 16, color: C.text2, align: "center" });
  txt(s, "9", { x: 9.65, y: 4.4, w: 2.85, h: 0.9, fontSize: 54, bold: true, fontFace: THEME.headFontFace, color: C.accent1, align: "center" });
  txt(s, "big drops", { x: 9.65, y: 5.25, w: 2.85, h: 0.4, fontSize: 16, color: C.text2, align: "center" });
  s.addNotes("[8:50 to 9:50] But here's the twist, and it's the most important finding. Red is how often each VIX level " +
    "was followed by a big drop; blue is how often it was followed by a big rally. As VIX rises, both go up, and rallies go " +
    "up even faster. After the 45 highest-VIX months, there were 19 big rallies and only 9 big drops. Think of spring " +
    "2009 or April 2020: panic peaked, then the market bounced hard. And when the market does make a big move, VIX can't " +
    "tell you which way it will go. So VIX isn't a crash detector. It's a turbulence detector.");

  // ================================================================ 13. live call
  pres.addSection({ title: "Live call" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "Live call" });
  s.addText(`Live call: ${NEXT_MONTH}`, { placeholder: "title" });
  await header(s, "Live call", fa.FaBolt);
  txt(s, `VIX closed at ${D.vix_now.toFixed(1)} on ${D.vix_date}. What does the model say for ${NEXT_MONTH.split(" ")[0]}?`,
    { x: M, y: 1.35, w: W - 2 * M, h: 0.5, fontSize: 18, color: C.accent6 });
  const calls = [[D.drop, "chance of a 5%+ drop", C.accent1], [D.rally, "chance of a 5%+ rally", C.accent2]];
  for (let i = 0; i < 2; i++) {
    const x = M + i * 6.17;
    card(s, x, 2.15, 5.95, 3.9);
    txt(s, pct(calls[i][0].p), { x, y: 2.55, w: 5.95, h: 1.5, fontSize: 80, bold: true, fontFace: THEME.headFontFace,
      color: calls[i][2], align: "center" });
    txt(s, calls[i][1], { x, y: 4.1, w: 5.95, h: 0.5, fontSize: 22, color: C.text1, align: "center" });
    txt(s, `average month: ${pct(calls[i][0].base)}`, { x, y: 4.7, w: 5.95, h: 0.5, fontSize: 18, color: C.accent6, align: "center" });
  }
  txt(s, "Both go up: the model expects a bigger move, not a specific direction.", { x: M, y: 6.25, w: W - 2 * M, h: 0.45,
    fontSize: 17, italic: true, color: C.text2, align: "center" });
  s.addNotes("[9:50 to 10:40] Let's put it to work on something none of us knows yet. On November 30th, VIX closed at " +
    "about 22. Using the final model, the chance of a 5% drop this December is 10.3%, a bit above the 8.8% for an average " +
    "month. But the same VIX level puts the chance of a 5% rally at 18%, up from 15%. Both go up together: exactly the " +
    "turbulence point from the last slide. We'll find out how it played out in a few weeks. [Optional 30-second demo: " +
    "open the GitHub repo and show the Actions tab rerunning the pipeline.]");

  // ================================================================ 14. trust
  pres.addSection({ title: "Final thoughts" });
  s = pres.addSlide({ masterName: "STORY", sectionTitle: "Final thoughts" });
  s.addText("How much should we trust it?", { placeholder: "title" });
  await header(s, "Final thoughts", fa.FaClipboardCheck);
  const trust = [["It holds up", HEX.accent5, fa.FaCheckCircle, ["Same result without 2008 or 2020", "Stable before and after 2008", "Stronger for bigger drops"]],
                 ["Keep in mind", HEX.accent4, fa.FaExclamationCircle, ["Only 39 drops to learn from", "Some of its edge comes from 2008", "VIX reflects fear; it doesn't cause drops"]]];
  for (let i = 0; i < 2; i++) {
    const x = M + i * 6.17;
    card(s, x, 1.9, 5.95, 4.0);
    s.addShape(pres.shapes.OVAL, { x: x + 0.4, y: 2.25, w: 0.8, h: 0.8, fill: { color: trust[i][1] }, line: { type: "none" } });
    s.addImage({ data: await icon(trust[i][2]), x: x + 0.6, y: 2.45, w: 0.4, h: 0.4 });
    txt(s, trust[i][0], { x: x + 1.45, y: 2.25, w: 4.3, h: 0.8, fontSize: 28, bold: true, fontFace: THEME.headFontFace, color: C.text1, valign: "middle" });
    txt(s, trust[i][3].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < 2 } })),
      { x: x + 0.5, y: 3.4, w: 5.15, h: 2.3, fontSize: 22, color: C.text2, paraSpaceAfter: 18, valign: "top" });
  }
  s.addNotes("[10:40 to 11:25] How much should we trust this? The VIX effect holds up well. It's about the same if I " +
    "remove 2008 or 2020, it's stable before and after 2008, and it gets stronger for bigger drops. I also tried the " +
    "instructor's suggestions, like averaging VIX over the last week and capping extreme values, and neither changed the " +
    "answer. But keep three things in mind: there are only 39 drops to learn from, so the estimates are noisy; part of " +
    "the model's edge comes from 2008; and VIX reflects fear in the market, it doesn't cause the drops.");

  // ================================================================ 15. takeaways
  pres.addSection({ title: "Conclusion" });
  s = pres.addSlide({ masterName: "DARK_CLOSING", sectionTitle: "Conclusion" });
  s.addText("Takeaways", { placeholder: "title" });
  const take = [["VIX carries real signal", "a doubling means about 4.6× the odds of a big drop"],
                ["Simpler was better", "complex models fit the past, but failed on the future"],
                ["Volatility, not direction", "use it to size risk and hedges, not to time the market"]];
  for (let i = 0; i < take.length; i++) {
    const y = 1.9 + i * 1.35;
    txt(s, String(i + 1), { x: M, y, w: 0.7, h: 0.9, fontSize: 44, bold: true, fontFace: THEME.headFontFace, color: C.accent1, valign: "top" });
    txt(s, take[i][0], { x: M + 0.9, y: y + 0.02, w: 7.3, h: 0.55, fontSize: 26, bold: true, fontFace: THEME.headFontFace, color: C.background1 });
    txt(s, take[i][1], { x: M + 0.9, y: y + 0.6, w: 7.3, h: 0.45, fontSize: 18, color: C.background2 });
  }
  s.addShape(pres.shapes.OVAL, { x: 9.05, y: 1.75, w: 3.4, h: 3.4, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "!!orb" });
  s.addImage({ data: await icon(fa.FaComments), x: 10.3, y: 2.3, w: 0.9, h: 0.9, objectName: "!!orbicon" });
  txt(s, [{ text: "Thank you", options: { fontSize: 30, bold: true, breakLine: true, fontFace: THEME.headFontFace } },
          { text: "Questions?", options: { fontSize: 18 } }], { x: 9.15, y: 3.3, w: 3.2, h: 1.3, align: "center", valign: "top", color: C.background1 });
  txt(s, [{ text: "Code, data, and report: ", options: { color: C.accent3 } },
          { text: "github.com/avinashsriram1/ADSP-31011-Statistical-Models-for-Data-Science",
            options: { color: C.accent2, hyperlink: { url: "https://github.com/avinashsriram1/ADSP-31011-Statistical-Models-for-Data-Science/tree/main/Final%20Project" } } }],
    { x: M, y: 6.4, w: 12, h: 0.4, fontSize: 14 });
  s.addNotes("[11:25 to 12:00] To wrap up. One: VIX carries real information about next month's risk; a doubling means " +
    "about 4.6 times the odds of a big drop. Two: simpler was better. The complex models fit the past but failed on the " +
    "future. Three: VIX measures turbulence, not direction, so use it to size risk and hedges, not to time the market. " +
    "All the code, data, and the full report are on GitHub. Thank you, I'm happy to take questions.");

  await pres.writeFile({ fileName: OUT });
  if (applyTheme) await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
