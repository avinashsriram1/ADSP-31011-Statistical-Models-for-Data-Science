// Final presentation: a story in 16 slides, one idea each.
// Structured deck: theme -> layouts -> sections -> slides. pptxgenjs cannot write transitions or
// click animations, so this script also writes motion.json, which add_motion.py turns into
// Morph transitions and entrance animations.
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const fs = require("fs");
let applyTheme = null;
for (const m of ["./apply_theme.js", "/mnt/skills/public/pptx/scripts/apply_theme.js"]) {
  try { ({ applyTheme } = require(m)); break; } catch (e) { /* try the next location */ }
}

const D = JSON.parse(fs.readFileSync(__dirname + "/data.json", "utf8"));
const OUT = __dirname + "/final_presentation.pptx";
const NEXT_MONTH = (() => {
  const dt = new Date(D.vix_date);
  return new Date(dt.getFullYear(), dt.getMonth() + 1, 1).toLocaleString("en-US", { month: "long", year: "numeric" });
})();

// Financial palette: navy + ivory base, gold highlights, crimson = drops, emerald = rallies,
// teal and violet for variety.
const THEME = {
  name: "Market Signals", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "0B1F3A", lt1: "FFFFFF", dk2: "1E3A5F", lt2: "F6F3EC", accent1: "C0392B", accent2: "1E8E5A",
            accent3: "C9A227", accent4: "2A7F9E", accent5: "6C5B9E", accent6: "7A8699", hlink: "2A7F9E", folHlink: "6C5B9E" },
};
const X = THEME.colors;
const TINT = { rose: "F2C9C3", mint: "CFE7D9", cardIvory: "FBF9F4", cardGray: "F1F3F6", line: "DCE1E8", gold2: "E9D9A0" };
const pct = (x, d = 1) => `${(100 * x).toFixed(d)}%`;
const MOTION = {};  // slide number -> list of steps
const anim = (n, steps) => { MOTION[n] = steps; };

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
  const W = 13.333, H = 7.5, M = 0.6, PANEL = 4.7;
  const footer = (dark) => ({ text: { text: "Predicting Large Monthly S&P 500 Declines  ·  Avinash Sriram",
    options: { x: dark ? PANEL + 0.4 : M, y: H - 0.48, w: 7, h: 0.3, fontSize: 10, color: C.accent6, margin: 0 } } });
  const slideNum = { x: W - M - 0.6, y: H - 0.48, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" };

  // ---------------------------------------------------------------- layouts
  pres.defineSlideMaster({ title: "TITLE", background: { color: C.text1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: M, y: 2.0, w: 7.6, h: 2.0, fontSize: 44,
      bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "Title" } }] });
  pres.defineSlideMaster({ title: "LIGHT", background: { color: C.background1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 1.55, y: 0.38, w: 9.4, h: 0.9, fontSize: 32,
      bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "Title" } }, footer(false)],
    slideNumber: slideNum });
  pres.defineSlideMaster({ title: "IVORY", background: { color: C.background2 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 1.55, y: 0.38, w: 9.4, h: 0.9, fontSize: 32,
      bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "Title" } }, footer(false)],
    slideNumber: slideNum });
  pres.defineSlideMaster({ title: "SPLIT", background: { color: C.background1 },
    objects: [{ rect: { x: 0, y: 0, w: PANEL, h: H, fill: { color: X.dk1 } } },
              { placeholder: { options: { name: "title", type: "title", x: M, y: 1.35, w: PANEL - 1.0, h: 2.4, fontSize: 30,
                bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "Title" } }, footer(true)],
    slideNumber: slideNum });
  pres.defineSlideMaster({ title: "FOCUS", background: { color: C.text1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 1.4, y: 2.9, w: W - 2.8, h: 2.6, fontSize: 40,
      bold: true, color: C.background1, valign: "top", align: "center", margin: 0 }, text: "Title" } }] });
  pres.defineSlideMaster({ title: "CLOSING", background: { color: C.text1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: 8.0, h: 1.0, fontSize: 40,
      bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "Title" } }] });

  // ---------------------------------------------------------------- helpers
  const shadow = () => ({ type: "outer", color: "0B1F3A", blur: 8, offset: 2, angle: 90, opacity: 0.12 });
  const card = (s, x, y, w, h, fill = TINT.cardGray, name) => s.addShape(pres.shapes.ROUNDED_RECTANGLE,
    { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { type: "none" }, shadow: shadow(), objectName: name });
  const txt = (s, t, o) => s.addText(t, { margin: 0, isTextBox: true, ...o });
  const disc = async (s, x, y, d, color, Ico, iconColor = "FFFFFF", name) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color }, line: { type: "none" }, objectName: name ? name + "_c" : undefined });
    const k = d * 0.5;
    s.addImage({ data: await icon(Ico, iconColor), x: x + (d - k) / 2, y: y + (d - k) / 2, w: k, h: k, objectName: name ? name + "_i" : undefined });
  };
  // the gold orb and chapter tag persist across slides (same names), so Morph glides them around
  async function orb(s, Ico, x, y, d = 0.72, scale = 0.5, dy = 0) {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: X.accent3 }, line: { type: "none" }, objectName: "!!orb" });
    const k = d * scale;
    s.addImage({ data: await icon(Ico, X.dk1), x: x + (d - k) / 2, y: y + (d - k) / 2 + dy, w: k, h: k, objectName: "!!orbicon" });
  }
  const chapter = (s, t, o) => txt(s, t.toUpperCase(), { fontSize: 11, bold: true, charSpacing: 2, objectName: "!!chapter", ...o });
  const lightHeader = async (s, label, Ico) => { await orb(s, Ico, M, 0.47);
    chapter(s, label, { x: W - M - 3.0, y: 0.65, w: 3.0, h: 0.4, color: C.accent6, align: "right" }); };
  const splitHeader = async (s, label, Ico) => { await orb(s, Ico, M, 6.05, 0.8);
    chapter(s, label, { x: M, y: 0.75, w: PANEL - 1.0, h: 0.4, color: C.accent3 }); };
  const sub = (s, t, o = {}) => txt(s, t, { x: M, y: 1.32, w: W - 2 * M, h: 0.45, fontSize: 17, color: C.accent6, ...o });
  const chartBase = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
    titleFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelColor: X.accent6, valAxisLabelColor: X.accent6,
    catAxisLabelFontSize: 13, valAxisLabelFontSize: 12, valGridLine: { color: "E3E7EC", size: 0.75 },
    catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false, showLegend: false };
  let s;
  const notes = (t) => s.addNotes(t);

  // ================================================================ 1. title
  pres.addSection({ title: "Opening" });
  s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Opening" });
  s.addText("Predicting Large Monthly S&P 500 Declines", { placeholder: "title" });
  txt(s, "ADSP 31011  ·  Statistical Models for Data Science", { x: M, y: 4.25, w: 7.6, h: 0.45, fontSize: 20, color: C.background2 });
  txt(s, "Avinash Sriram", { x: M, y: 4.8, w: 7.6, h: 0.45, fontSize: 20, bold: true, color: C.accent3 });
  await orb(s, fa.FaChartLine, 8.9, 1.6, 3.7);
  notes("[0:00 to 0:15] Hi everyone, I'm Avinash. My project is about predicting large monthly declines in the " +
    "S&P 500, and whether the warning signs investors watch actually work.");

  // ================================================================ 2. the chase
  pres.addSection({ title: "The question" });
  s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "The question" });
  s.addText("Everyone wants to spot the next big drop", { placeholder: "title" });
  await lightHeader(s, "The market", fa.FaGlobeAmericas);
  sub(s, "What $10,000 invested in the S&P 500 in 1990 grew to (dividends reinvested)");
  const g0 = D.market.level[0];
  const growth = D.market.level.map((v) => Math.round(10000 * v / g0));
  // every month carries its year as the label; PowerPoint shows every 60th one (one per 5 years),
  // so each label gets five years of width instead of wrapping digit by digit
  const gLabels = D.market.dates.map((d) => d.split(" ")[1]);
  s.addChart(pres.charts.AREA, [{ name: "Value of $10,000", labels: gLabels, values: growth }], {
    ...chartBase, x: M - 0.1, y: 1.85, w: 8.35, h: 4.5, chartColors: [X.dk2], chartColorsOpacity: 85,
    catAxisLabelFrequency: 60, catAxisLabelRotate: 0, catAxisLabelFontSize: 13, valAxisLabelFormatCode: "$#,##0",
    valAxisMaxVal: 500000, valAxisMajorUnit: 100000, objectName: "growth" });
  txt(s, `$${Math.round(growth[growth.length - 1] / 1000)}K`, { x: 7.0, y: 1.95, w: 1.3, h: 0.45, fontSize: 18, bold: true,
    color: C.accent3, align: "right", objectName: "growthEnd" });
  const crisisY = [1.85, 3.38, 4.91];
  for (let i = 0; i < 3; i++) {
    const c = D.crises[i], y = crisisY[i], nm = `crisis${i}`;
    card(s, 9.05, y, 3.68, 1.35, TINT.cardIvory, nm);
    txt(s, c.name, { x: 9.3, y: y + 0.16, w: 2.2, h: 0.4, fontSize: 16, bold: true, color: C.text1, objectName: nm + "_t" });
    txt(s, `${c.peak} to ${c.trough}`, { x: 9.3, y: y + 0.6, w: 2.2, h: 0.35, fontSize: 13, color: C.accent6, objectName: nm + "_d" });
    txt(s, `−${Math.round(-100 * c.drop)}%`, { x: 11.2, y: y + 0.2, w: 1.35, h: 0.75, fontSize: 32, bold: true,
      fontFace: THEME.headFontFace, color: C.accent1, align: "right", objectName: nm + "_n" });
    txt(s, c.months > 1 ? `peak to bottom in ${c.months} months` : "peak to bottom in 1 month",
      { x: 9.3, y: y + 0.95, w: 3.3, h: 0.3, fontSize: 12, italic: true, color: C.accent6, objectName: nm + "_m" });
  }
  txt(s, "Each crash wiped out years of gains, so investors, risk managers, and hedgers all try to spot the warning signs early.",
    { x: M, y: 6.42, w: W - 2 * M, h: 0.45, fontSize: 16, color: C.text2, objectName: "bottomline" });
  anim(2, [
    { trigger: "auto", items: [{ name: "growth", effect: "wipeL", dur: 1600 }, { name: "growthEnd", effect: "fade", dur: 500, delay: 1500 }] },
    ...[0, 1, 2].map((i) => ({ trigger: "click", items: ["", "_t", "_d", "_n", "_m"].map((k) => ({ name: `crisis${i}${k}`, effect: "fade", dur: 500 })) })),
    { trigger: "click", items: [{ name: "bottomline", effect: "fade", dur: 500 }] },
  ]);
  notes("[0:15 to 1:05] Over the long run, the stock market goes up. If you had put $10,000 into the S&P 500 in 1990 " +
    `and reinvested the dividends, it would be worth about $${Math.round(growth[growth.length - 1] / 1000)},000 today.` +
    " [click] But the path isn't smooth. The dot-com " +
    "bust took almost half of it away over two years. [click] The financial crisis took 55% in about a year and a half. " +
    "[click] And COVID took a third in just one month. [click] Each of those crashes wiped out years of gains, which is " +
    "why so many people, from individual investors to risk managers at big funds, try to spot the warning signs early.");

  // ================================================================ 3. heatmap
  s = pres.addSlide({ masterName: "IVORY", sectionTitle: "The question" });
  s.addText("Big drops are rare, but they bunch together", { placeholder: "title" });
  await lightHeader(s, "The market", fa.FaGlobeAmericas);
  sub(s, "Every month's S&P 500 return since March 1990: one column per year, one row per month");
  const years = [...new Set(D.heat.map((h) => h.y))];
  const gx = M + 0.5, gy = 1.95, cw = (W - 2 * M - 0.55) / years.length, ch = 0.255, pad = 0.025;
  const mon = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];
  mon.forEach((m, i) => txt(s, m, { x: M + 0.1, y: gy + i * ch, w: 0.3, h: ch, fontSize: 10, color: C.accent6, valign: "middle" }));
  const col = (r) => (r < 0 ? "EBD9D5" : "D9E8DF");  // big moves are revealed by click
  D.heat.forEach((h) => {
    const cx = gx + years.indexOf(h.y) * cw, cy = gy + (h.m - 1) * ch;
    s.addShape(pres.shapes.RECTANGLE, { x: cx + pad, y: cy + pad, w: cw - 2 * pad, h: ch - 2 * pad, fill: { color: col(h.r) }, line: { type: "none" } });
  });
  const cell = (h) => ({ x: gx + years.indexOf(h.y) * cw + pad, y: gy + (h.m - 1) * ch + pad, w: cw - 2 * pad, h: ch - 2 * pad });
  const drops = [], rallies = [];
  D.heat.forEach((h) => {
    if (h.r > -0.05 && h.r < 0.05) return;
    const big = h.r <= -0.05, nm = big ? `drop${drops.length}` : `rally${rallies.length}`;
    (big ? drops : rallies).push(nm);
    s.addShape(pres.shapes.RECTANGLE, { ...cell(h), fill: { color: big ? X.accent1 : X.accent2 }, line: { type: "none" }, objectName: nm });
  });
  const worstCell = D.heat.find((h) => h.r === Math.min(...D.heat.map((q) => q.r)));
  s.addShape(pres.shapes.RECTANGLE, { ...cell(worstCell), fill: { color: X.accent3 }, line: { color: X.dk1, width: 1.25 }, objectName: "worst" });
  const runCells = D.heat.filter((h) => h.y === 2008 && h.m >= 9 && h.m <= 11);
  const r0 = cell(runCells[0]);
  s.addShape(pres.shapes.RECTANGLE, { x: r0.x - 0.045, y: r0.y - 0.045, w: r0.w + 0.09, h: 3 * ch - 2 * pad + 0.09,
    fill: { color: "FFFFFF", transparency: 100 }, line: { color: X.dk1, width: 2.25 }, objectName: "run" });
  years.forEach((y, i) => { if (y % 5 === 0) txt(s, String(y), { x: gx + i * cw - 0.3, y: gy + 12 * ch + 0.04, w: cw + 0.6, h: 0.3,
    fontSize: 11, color: C.accent6, align: "center" }); });
  const legend = [[X.accent1, "fell 5% or more"], ["EBD9D5", "fell less than 5%"], ["D9E8DF", "rose less than 5%"], [X.accent2, "rose 5% or more"]];
  legend.forEach(([c, t], i) => {
    const lx = gx + i * 2.4;
    s.addShape(pres.shapes.RECTANGLE, { x: lx, y: 5.5, w: 0.22, h: 0.22, fill: { color: c }, line: { type: "none" }, objectName: `leg${i}_s` });
    txt(s, t, { x: lx + 0.32, y: 5.45, w: 2.0, h: 0.32, fontSize: 12, color: C.text2, objectName: `leg${i}_t` });
  });
  const hs = D.heat_stats;
  const stats = [[`${hs.n_drop}`, "drops of 5%+, about 1 month in 11", C.accent1],
                 [`${hs.n_rally}`, "rallies of 5%+, almost twice as many", C.accent2],
                 [`−${(100 * -hs.worst.r).toFixed(1)}%`, `worst month: ${hs.worst.month}`, C.accent3],
                 [`${hs.longest_run} in a row`, "longest run of big drops (2008)", C.text1]];
  stats.forEach(([n, t, c], i) => {
    const sx = M + i * 3.07, nm = `hstat${i}`;
    card(s, sx, 5.95, 2.9, 0.98, X.lt1, nm);
    txt(s, n, { x: sx + 0.2, y: 6.0, w: 2.6, h: 0.5, fontSize: 24, bold: true, fontFace: THEME.headFontFace, color: c, objectName: nm + "_n" });
    txt(s, t, { x: sx + 0.2, y: 6.5, w: 2.65, h: 0.35, fontSize: 12, color: C.accent6, objectName: nm + "_t" });
  });
  const statIn = (i, delay = 400) => ["", "_n", "_t"].map((sfx) => ({ name: `hstat${i}${sfx}`, effect: "fade", dur: 500, delay }));
  const legIn = (i) => ["_s", "_t"].map((sfx) => ({ name: `leg${i}${sfx}`, effect: "fade", dur: 500 }));
  anim(3, [
    { trigger: "click", items: [...drops.map((n) => ({ name: n, effect: "fade", dur: 700 })), ...legIn(0), ...statIn(0)] },
    { trigger: "click", items: [...rallies.map((n) => ({ name: n, effect: "fade", dur: 700 })), ...legIn(3), ...statIn(1)] },
    { trigger: "click", items: [{ name: "worst", effect: "fade", dur: 600 }, ...statIn(2, 300)] },
    { trigger: "click", items: [{ name: "run", effect: "fade", dur: 600 }, ...statIn(3, 300)] },
  ]);
  notes("[1:05 to 1:55] So how often does a big drop actually happen? Here is every month since 1990: each column is a " +
    "year, each row a month, green when the market rose and pink when it fell. [click] These red squares are the months " +
    "when it fell 5% or more: 39 of them, about one month in eleven. And notice they aren't scattered randomly; they bunch " +
    "up, around 2001 and 2002, 2008, and 2022. [click] Here's something people often miss: big rallies are actually more " +
    "common than big drops, 66 of them. [click] The worst month was October 2008, down almost 17%. [click] And it came in " +
    "the middle of three big drops in a row, September through November 2008.");

  // ================================================================ 4. the question (focus)
  s = pres.addSlide({ masterName: "FOCUS", sectionTitle: "The question" });
  s.addText([{ text: "Can the warning signs investors already watch tell us when a " },
             { text: "5%+ drop next month", options: { color: C.accent3 } }, { text: " is more likely?" }], { placeholder: "title" });
  await orb(s, fa.FaQuestion, W / 2 - 0.5, 1.15, 1.0);
  chapter(s, "The question", { x: W / 2 - 2, y: 2.3, w: 4, h: 0.4, color: C.accent3, align: "center" });
  notes("[1:55 to 2:20] That brings me to my question. Can the warning signs investors already watch tell us when a big " +
    "drop next month is more likely? Not predict the exact return, which is mostly noise, but tell us when the risk of a " +
    "5% drop is elevated.");

  // ================================================================ 5. the data (split)
  pres.addSection({ title: "The data" });
  s = pres.addSlide({ masterName: "SPLIT", sectionTitle: "The data" });
  s.addText("I used 36 years of monthly data", { placeholder: "title" });
  await splitHeader(s, "The data", fa.FaDatabase);
  txt(s, "Free and public  ·  441 months  ·  1990 to 2026", { x: M, y: 4.0, w: PANEL - 1.0, h: 0.8, fontSize: 16, color: C.background2 });
  const srcs = [["Yahoo Finance", "S&P 500 with dividends reinvested", fa.FaChartLine], ["FRED", "St. Louis Fed: VIX, interest rates, credit spreads", fa.FaUniversity]];
  for (let i = 0; i < 2; i++) {
    const x = PANEL + 0.5 + i * 4.15, nm = `src${i}`;
    card(s, x, 0.75, 3.95, 2.05, TINT.cardGray, nm);
    await disc(s, x + 0.3, 1.0, 0.7, X.accent4, srcs[i][2], "FFFFFF", nm);
    txt(s, srcs[i][0], { x: x + 0.3, y: 1.85, w: 3.4, h: 0.45, fontSize: 20, bold: true, color: C.text1, objectName: nm + "_t" });
    txt(s, srcs[i][1], { x: x + 0.3, y: 2.25, w: 3.5, h: 0.45, fontSize: 14, color: C.accent6, objectName: nm + "_d" });
  }
  card(s, PANEL + 0.5, 3.2, 8.1, 3.35, TINT.cardIvory, "rule");
  txt(s, "The rule: no peeking at the future", { x: PANEL + 0.85, y: 3.4, w: 7.4, h: 0.5, fontSize: 20, bold: true,
    fontFace: THEME.headFontFace, color: C.text1, objectName: "rule_t" });
  s.addShape(pres.shapes.OVAL, { x: PANEL + 1.4, y: 4.05, w: 1.55, h: 1.55, fill: { color: X.accent4 }, line: { type: "none" }, objectName: "rule_a" });
  txt(s, "End of\nthis month", { x: PANEL + 1.4, y: 4.45, w: 1.55, h: 0.8, fontSize: 14, bold: true, align: "center", color: C.background1, objectName: "rule_at" });
  s.addImage({ data: await icon(fa.FaLongArrowAltRight, X.accent3), x: PANEL + 3.65, y: 4.55, w: 0.9, h: 0.55, objectName: "rule_arrow" });
  s.addShape(pres.shapes.OVAL, { x: PANEL + 5.25, y: 4.05, w: 1.55, h: 1.55, fill: { color: X.accent1 }, line: { type: "none" }, objectName: "rule_b" });
  txt(s, "Next\nmonth", { x: PANEL + 5.25, y: 4.45, w: 1.55, h: 0.8, fontSize: 14, bold: true, align: "center", color: C.background1, objectName: "rule_bt" });
  txt(s, "measure every warning sign", { x: PANEL + 0.9, y: 5.7, w: 2.6, h: 0.5, fontSize: 13, align: "center", color: C.text2, objectName: "rule_ac" });
  txt(s, "did the S&P 500 fall 5% or more?", { x: PANEL + 4.75, y: 5.7, w: 2.6, h: 0.5, fontSize: 13, align: "center", color: C.text2, objectName: "rule_bc" });
  const srcItems = (i) => ["", "_c", "_i", "_t", "_d"].map((x2) => ({ name: `src${i}${x2}`, effect: "fade", dur: 500 }));
  anim(5, [
    { trigger: "click", items: [...srcItems(0), ...srcItems(1).map((o) => ({ ...o, delay: 300 }))] },
    { trigger: "click", items: [{ name: "rule", effect: "fade", dur: 400 }, { name: "rule_t", effect: "fade", dur: 400 },
      { name: "rule_a", effect: "fade", dur: 400, delay: 200 }, { name: "rule_at", effect: "fade", dur: 400, delay: 200 },
      { name: "rule_ac", effect: "fade", dur: 400, delay: 200 }, { name: "rule_arrow", effect: "wipeL", dur: 500, delay: 650 },
      { name: "rule_b", effect: "fade", dur: 400, delay: 1100 }, { name: "rule_bt", effect: "fade", dur: 400, delay: 1100 },
      { name: "rule_bc", effect: "fade", dur: 400, delay: 1100 }] },
  ]);
  notes("[2:20 to 3:10] To test that, I needed data. [click] Everything is free and public: the S&P 500 from Yahoo " +
    "Finance, using the version with dividends reinvested, and every warning sign from FRED, the St. Louis Fed's database, " +
    "pulled through its free API. Python scripts turn it into one row per month, 441 months from 1990 to 2026, and a " +
    "GitHub workflow reruns everything automatically. [click] The most important rule: every warning sign is measured at " +
    "the end of a month, and the outcome is what happens the next month. The model never gets to peek at the future.");

  // ================================================================ 6. the indicators
  s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "The data" });
  s.addText("The warning signs I tested", { placeholder: "title" });
  await lightHeader(s, "The indicators", fa.FaListUl);
  sub(s, "Five warning signs, measured as seven variables at the end of every month");
  const ind = [
    ["VIX", X.accent4, fa.FaTachometerAlt, "The market's \"fear gauge\": how much turbulence traders expect over the next 30 days",
     "Fear tends to spike before and during sell-offs", "VIX level (log) and its 1-month change"],
    ["Credit spread", X.accent5, fa.FaFileInvoiceDollar, "Extra interest risky companies pay to borrow, compared with the U.S. government",
     "Widens when lenders start to worry about defaults", "Baa corporate yield minus 10-year Treasury"],
    ["Yield curve", "B8860B", fa.FaChartBar, "Long-term minus short-term Treasury interest rates",
     "An inverted curve has come before most U.S. recessions", "10-year minus 2-year Treasury yield"],
    ["Fed rate", X.dk2, fa.FaUniversity, "The Federal Reserve's policy interest rate",
     "The Fed often cuts rates when it sees trouble coming", "Change in the fed funds rate over the month"],
    ["Market trend", "4A6FA5", fa.FaChartArea, "How the stock market itself has been doing",
     "Weak momentum and deep losses signal a market already under stress", "12-month return; distance below 1-year high"],
  ];
  const iw = 2.32, ig = 0.1;
  for (let i = 0; i < ind.length; i++) {
    const [name, c, Ico, what, why, model] = ind[i], x = M + i * (iw + ig), nm = `ind${i}`;
    card(s, x, 1.95, iw, 4.85, TINT.cardGray, nm);
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.95, w: iw, h: 0.12, fill: { color: c }, line: { type: "none" }, objectName: nm + "_bar" });
    await disc(s, x + 0.25, 2.3, 0.75, c, Ico, "FFFFFF", nm);
    txt(s, name, { x: x + 0.25, y: 3.15, w: iw - 0.4, h: 0.45, fontSize: 19, bold: true, fontFace: THEME.headFontFace, color: C.text1, objectName: nm + "_n" });
    txt(s, what, { x: x + 0.25, y: 3.6, w: iw - 0.45, h: 1.15, fontSize: 13, color: C.text2, valign: "top", objectName: nm + "_w" });
    txt(s, [{ text: "Why it might warn: ", options: { bold: true, color: c } }, { text: why, options: { color: C.text2 } }],
      { x: x + 0.25, y: 4.8, w: iw - 0.45, h: 1.05, fontSize: 12.5, valign: "top", objectName: nm + "_y" });
    txt(s, model, { x: x + 0.25, y: 5.95, w: iw - 0.45, h: 0.7, fontSize: 11.5, italic: true, color: C.accent6, valign: "top", objectName: nm + "_m" });
  }
  anim(6, [0, 1, 2, 3, 4].map((i) => ({ trigger: "click",
    items: ["", "_bar", "_c", "_i", "_n", "_w", "_y", "_m"].map((x2) => ({ name: `ind${i}${x2}`, effect: x2 === "" || x2 === "_bar" ? "wipeU" : "fade", dur: 500 })) })));
  notes("[3:10 to 4:20] These are the five warning signs. [click] First, VIX, the market's fear gauge. It measures how " +
    "much turbulence options traders expect over the next month, and fear tends to spike around sell-offs. I use its " +
    "level and how much it moved during the month. [click] Second, the credit spread: the extra interest risky companies " +
    "pay to borrow compared with the government. It widens when lenders get nervous. [click] Third, the yield curve: " +
    "long-term minus short-term interest rates. When it inverts, a recession has often followed. [click] Fourth, the Fed's " +
    "policy rate. The Fed tends to cut when it sees trouble coming, so I track how much it changed. [click] And fifth, the " +
    "market's own trend: its return over the past year and how far it sits below its one-year high. That's seven " +
    "variables in total.");

  // ================================================================ 7. EDA: clustering (split)
  pres.addSection({ title: "Exploring the data" });
  s = pres.addSlide({ masterName: "SPLIT", sectionTitle: "Exploring the data" });
  s.addText("EDA: Are big drops spread evenly over time?", { placeholder: "title" });
  await splitHeader(s, "Exploring the data", fa.FaSearch);
  txt(s, "Before fitting any model, I explored the data to decide how to model it.", { x: M, y: 3.85, w: PANEL - 1.0, h: 1.0,
    fontSize: 16, color: C.background2 });
  const evs = D.blocks.events, mx = Math.max(...evs);
  s.addChart(pres.charts.BAR, [{ name: "Big-drop months", labels: D.blocks.labels, values: evs }], {
    ...chartBase, x: PANEL + 0.4, y: 0.55, w: 8.25, h: 3.55, barDir: "col",
    chartColors: evs.map((v) => (v === mx ? X.accent1 : "E3A59D")), showValue: true, dataLabelPosition: "outEnd",
    dataLabelColor: X.dk2, dataLabelFontSize: 15, valAxisHidden: true, valGridLine: { style: "none" }, barGapWidthPct: 55,
    showTitle: true, title: "Big-drop months in each 5-year period", titleFontSize: 14, titleColor: X.dk2, catAxisLabelFontSize: 12,
    objectName: "edaChart" });
  const eda1 = [["What I checked", "Do drops happen at random, or in bunches?", X.accent4],
                ["What I saw", `11 of the 39 came in 2000–04, and a drop is 3× as likely right after another drop (${pct(D.eda.p_after, 0)} vs ${pct(D.eda.p_else, 0)})`, X.accent1],
                ["So for modeling", "Months aren't independent, so I used standard errors that allow for it (HAC)", X.accent3]];
  eda1.forEach(([h, t, c], i) => {
    const x = PANEL + 0.5 + i * 2.75, nm = `eda1_${i}`;
    card(s, x, 4.35, 2.6, 2.4, TINT.cardIvory, nm);
    s.addShape(pres.shapes.RECTANGLE, { x, y: 4.35, w: 0.1, h: 2.4, fill: { color: c }, line: { type: "none" }, objectName: nm + "_bar" });
    txt(s, h, { x: x + 0.3, y: 4.5, w: 2.2, h: 0.4, fontSize: 15, bold: true, color: C.text1, objectName: nm + "_h" });
    txt(s, t, { x: x + 0.3, y: 4.95, w: 2.15, h: 1.7, fontSize: 13.5, color: C.text2, valign: "top", objectName: nm + "_t" });
  });
  anim(7, [{ trigger: "click", items: [{ name: "edaChart", effect: "wipeU", dur: 900 },
                                      ...["", "_bar", "_h", "_t"].map((x2) => ({ name: "eda1_0" + x2, effect: "fade", dur: 400, delay: 700 }))] },
           ...[1, 2].map((i) => ({ trigger: "click", items: ["", "_bar", "_h", "_t"].map((x2) => ({ name: `eda1_${i}${x2}`, effect: "fade", dur: 500 })) }))]);
  notes("[4:20 to 5:05] Before fitting any model, I explored the data, to decide how to model it. [click] The first " +
    "thing I checked: do big drops happen at random, or in bunches? [click] Clearly in bunches. Eleven of the 39 came " +
    "during the dot-com bust, and a drop is about three times as likely right after another drop. [click] That matters " +
    "for the statistics: it means months aren't independent, so I used standard errors that allow for that correlation, " +
    "called HAC standard errors. Otherwise the model would look more certain than it really is.");

  // ================================================================ 8. EDA: do signs differ (ivory)
  s = pres.addSlide({ masterName: "IVORY", sectionTitle: "Exploring the data" });
  s.addText("EDA: Do warning signs change before a drop?", { placeholder: "title" });
  await lightHeader(s, "EDA", fa.FaSearch);
  sub(s, "Median value at the end of the month: right before a big-drop month vs. all other months");
  const e = D.eda;
  const rows = [["VIX", e.vix.other, e.vix.before, 10, 30, (v) => v.toFixed(0), "Higher before drops"],
                ["Credit spread", e.credit.other, e.credit.before, 1.5, 3.5, (v) => v.toFixed(2) + " pp", "Higher before drops"],
                ["Below 1-year high", -e.dd.other, -e.dd.before, 0, 0.15, (v) => pct(v), "Deeper before drops"],
                ["12-month return", e.mom12.other, e.mom12.before, 0, 0.2, (v) => pct(v), "Weaker before drops"],
                ["Yield curve", e.slope.other, e.slope.before, 0, 2, (v) => v.toFixed(2) + " pp", "Little difference"]];
  const tx0 = 3.1, tw = 5.0;
  txt(s, "● all other months", { x: tx0, y: 1.85, w: 2.2, h: 0.3, fontSize: 12, color: C.accent6 });
  txt(s, [{ text: "● ", options: { color: C.accent1 } }, { text: "right before a big drop", options: { color: C.accent6 } }],
    { x: tx0 + 2.3, y: 1.85, w: 2.6, h: 0.3, fontSize: 12 });
  rows.forEach(([lab, o, b, lo, hi, f, verdict], i) => {
    const y = 2.35 + i * 0.83, nm = `row${i}`, px = (v) => tx0 + ((v - lo) / (hi - lo)) * tw;
    txt(s, lab, { x: M, y: y - 0.05, w: 2.4, h: 0.5, fontSize: 17, bold: true, color: C.text1, valign: "middle", objectName: nm + "_l" });
    s.addShape(pres.shapes.LINE, { x: tx0, y: y + 0.2, w: tw, h: 0, line: { color: TINT.line, width: 2 }, objectName: nm + "_track" });
    s.addShape(pres.shapes.LINE, { x: Math.min(px(o), px(b)), y: y + 0.2, w: Math.abs(px(b) - px(o)), h: 0,
      line: { color: verdict.startsWith("Little") ? X.accent6 : X.accent1, width: 3.5 }, objectName: nm + "_seg" });
    s.addShape(pres.shapes.OVAL, { x: px(o) - 0.12, y: y + 0.08, w: 0.24, h: 0.24, fill: { color: X.accent6 }, line: { type: "none" }, objectName: nm + "_o" });
    s.addShape(pres.shapes.OVAL, { x: px(b) - 0.12, y: y + 0.08, w: 0.24, h: 0.24, fill: { color: X.accent1 }, line: { type: "none" }, objectName: nm + "_b" });
    const left = o < b;
    txt(s, f(o), { x: (left ? px(o) - 1.15 : px(o) + 0.18), y: y + 0.03, w: 1.0, h: 0.35, fontSize: 13, color: C.accent6,
      align: left ? "right" : "left", objectName: nm + "_ov" });
    txt(s, f(b), { x: (left ? px(b) + 0.18 : px(b) - 1.15), y: y + 0.03, w: 1.0, h: 0.35, fontSize: 13, bold: true, color: C.accent1,
      align: left ? "left" : "right", objectName: nm + "_bv" });
    txt(s, verdict, { x: tx0 + tw + 0.25, y: y + 0.02, w: 1.6, h: 0.4, fontSize: 13, italic: true,
      color: verdict.startsWith("Little") ? C.accent6 : C.accent1, objectName: nm + "_v" });
  });
  card(s, 9.95, 1.85, 2.78, 4.95, X.dk1, "edaPanel");
  txt(s, "What the EDA told me to do", { x: 10.2, y: 2.05, w: 2.35, h: 0.75, fontSize: 16, bold: true, fontFace: THEME.headFontFace,
    color: C.accent3, objectName: "edaPanel_h" });
  txt(s, [
    { text: "Use log VIX: ", options: { bold: true, color: C.background1 } },
    { text: "a few crisis months near 60 would otherwise dominate", options: { color: C.background2, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Keep VIX, drop realized volatility: ", options: { bold: true, color: C.background1 } },
    { text: `they move together (r = ${e.corr_vix_rv.toFixed(2)})`, options: { color: C.background2, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Expect little from the yield curve: ", options: { bold: true, color: C.background1 } },
    { text: "it works over years, not a month", options: { color: C.background2 } },
  ], { x: 10.2, y: 2.85, w: 2.35, h: 3.8, fontSize: 13, valign: "top", objectName: "edaPanel_t" });
  const rowItems = (i) => ["_l", "_track", "_seg", "_o", "_b", "_ov", "_bv", "_v"].map((x2) =>
    ({ name: `row${i}${x2}`, effect: x2 === "_seg" ? "wipeL" : "fade", dur: 450, delay: ["_b", "_bv", "_v", "_seg"].includes(x2) ? 350 : 0 }));
  anim(8, [...[0, 1, 2, 3, 4].map((i) => ({ trigger: "click", items: rowItems(i) })),
           { trigger: "click", items: ["edaPanel", "edaPanel_h", "edaPanel_t"].map((n) => ({ name: n, effect: "fade", dur: 500 })) }]);
  notes("[5:05 to 5:55] Next I checked whether the warning signs actually look different right before a drop. Grey is a " +
    "typical month, red is right before a big drop. [click] VIX: about 17 normally, 22 before a drop. [click] The credit " +
    "spread is wider. [click] The market is already further below its one-year high, about 10% versus 2%. [click] And its " +
    "12-month return is weaker. [click] The yield curve barely moves, which makes sense, because it signals recessions years " +
    "ahead, not next month. [click] The exploration also told me how to set up the models: use the log of VIX, because a " +
    "few crisis months near 60 would otherwise dominate; keep VIX but drop realized volatility, since the two move " +
    "together; and expect little from the yield curve.");

  // ================================================================ 9. the models (light)
  pres.addSection({ title: "The models" });
  s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "The models" });
  s.addText("Then I built 11 models, step by step", { placeholder: "title" });
  await lightHeader(s, "The models", fa.FaFlask);
  sub(s, "Each one is a logistic regression: it estimates the chance of a 5%+ drop next month");
  const stages = [
    ["1", "Start simple", X.accent6, [["M0  Baseline", "No warning signs: the historical rate, 8.8% every month"],
                                       ["M1  VIX alone", "Just the fear gauge"]]],
    ["2", "Test each family", X.accent4, [["M2  Macro", "Yield curve, credit spread, Fed rate change"],
                                         ["M3  Market behavior", "VIX, its change, 12-month return, distance below high"],
                                         ["M4  All seven", "Every variable in one model"]]],
    ["3", "Fit more flexibly", X.accent5, [["M5  Curved VIX", "Lets VIX's effect bend instead of a straight line"],
                                          ["M6  Lasso", "Automatically drops the weakest variables"],
                                          ["M7  Firth", "Corrects the bias that comes with rare events"]]],
    ["4", "Combine the best ideas", X.accent3, [["M8  VIX + macro", "The two strongest families together"],
                                               ["M9  + VIX × drawdown", "Is high VIX riskier near a market high? (instructor idea)"],
                                               ["M10  + size of VIX move", "Do big VIX swings either way matter?"]]],
  ];
  const sw = 2.95, sg = 0.1;
  const steps9 = [];
  stages.forEach(([num, head, c, models], i) => {
    const x = M + i * (sw + sg), nm = `st${i}`;
    card(s, x, 1.95, sw, 4.85, TINT.cardGray, nm);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.95, w: sw, h: 0.75, rectRadius: 0.1, fill: { color: c }, line: { type: "none" }, objectName: nm + "_hb" });
    txt(s, [{ text: `${num}  `, options: { bold: true, fontSize: 22, fontFace: THEME.headFontFace } }, { text: head, options: { bold: true, fontSize: 16 } }],
      { x: x + 0.2, y: 1.97, w: sw - 0.3, h: 0.7, color: C.background1, valign: "middle", objectName: nm + "_h" });
    models.forEach(([mname, desc], j) => {
      const y = 2.95 + j * 1.27, mn = `${nm}_m${j}`;
      txt(s, mname, { x: x + 0.2, y, w: sw - 0.35, h: 0.4, fontSize: 15, bold: true, color: C.text1, objectName: mn + "_n" });
      txt(s, desc, { x: x + 0.2, y: y + 0.4, w: sw - 0.35, h: 0.75, fontSize: 13, color: C.text2, valign: "top", objectName: mn + "_d" });
      const base = [{ name: mn + "_n", effect: "fade", dur: 400 }, { name: mn + "_d", effect: "fade", dur: 400, delay: 150 }];
      steps9.push({ trigger: "click", items: j === 0 ? [{ name: nm, effect: "fade", dur: 400 }, { name: nm + "_hb", effect: "wipeL", dur: 500 },
        { name: nm + "_h", effect: "fade", dur: 400 }, ...base.map((o) => ({ ...o, delay: (o.delay || 0) + 350 }))] : base });
    });
  });
  anim(9, steps9);
  notes("[5:55 to 7:05] With that groundwork, I built the models, all logistic regressions, which turn the warning signs " +
    "into a probability of a big drop next month. I went step by step. [click] First, a baseline with no warning signs at " +
    "all: it just predicts the historical rate, 8.8%, every month. Every other model has to beat it. [click] Then VIX alone. " +
    "[click] Next, each family on its own: the macro signals, meaning the yield curve, credit spread, and Fed rate. [click] " +
    "The market's own behavior. [click] And all seven variables together. [click] Then more flexible fits: letting VIX's " +
    "effect curve, [click] a lasso, which automatically drops the weakest variables, [click] and Firth regression, which " +
    "corrects a bias you get with rare events. [click] Finally, combinations: VIX plus macro, [click] adding a VIX-times-" +
    "drawdown interaction, which came from the instructor's feedback, [click] and the size of the VIX move in either direction.");

  // ================================================================ 10. in-sample (ivory)
  pres.addSection({ title: "The results" });
  s = pres.addSlide({ masterName: "IVORY", sectionTitle: "The results" });
  s.addText("In-sample, the complex models looked best", { placeholder: "title" });
  await lightHeader(s, "The results", fa.FaChartBar);
  sub(s, "In-sample: each model graded on the same 441 months it learned from");
  const flip = (vals, x, w) => ({ ...chartBase, x, y: 2.0, w, h: 3.6, barDir: "bar", objectName: "!!flipchart",
    chartColors: vals.map((v) => (v === Math.max(...vals) ? X.accent3 : "AEB8C6")), showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.00", dataLabelColor: X.dk2, dataLabelFontSize: 15, valAxisHidden: true,
    valGridLine: { style: "none" }, valAxisMinVal: 0.5, valAxisMaxVal: 0.85, catAxisLabelFontSize: 14, barGapWidthPct: 45,
    catAxisOrientation: "maxMin", showTitle: true, title: "Score (AUC): 0.5 = coin flip, 1 = perfect", titleFontSize: 13, titleColor: X.dk2 });
  const insv = D.flip.in_sample;
  s.addChart(pres.charts.BAR, [{ name: "In-sample AUC", labels: D.flip.labels, values: insv }], flip(insv, M, 7.2));
  txt(s, "AUC = the chance a model ranks a drop month above a calm month", { x: M, y: 5.75, w: 7.2, h: 0.4, fontSize: 13,
    italic: true, color: C.accent6, objectName: "aucNote" });
  const find10 = [["Macro signals all mattered", "Yield curve, credit spread, and Fed rate were each significant; a wider credit spread roughly doubled the odds", X.accent4],
                  ["Best fit: the most complex", "VIX + macro + the VIX × drawdown interaction scored highest (0.79) and had the best AIC", X.accent3],
                  ["All seven: none stood out", "Together, no single sign was significant: they overlap, all reacting to the same stress", X.accent5]];
  find10.forEach(([h, t, c], i) => {
    const y = 1.95 + i * 1.62, nm = `f10_${i}`;
    card(s, 8.15, y, 4.58, 1.45, X.lt1, nm);
    s.addShape(pres.shapes.RECTANGLE, { x: 8.15, y, w: 0.1, h: 1.45, fill: { color: c }, line: { type: "none" }, objectName: nm + "_bar" });
    txt(s, h, { x: 8.45, y: y + 0.13, w: 4.1, h: 0.4, fontSize: 15.5, bold: true, color: C.text1, objectName: nm + "_h" });
    txt(s, t, { x: 8.45, y: y + 0.52, w: 4.15, h: 0.85, fontSize: 13, color: C.text2, valign: "top", objectName: nm + "_t" });
  });
  anim(10, [{ trigger: "click", items: [{ name: "!!flipchart", effect: "wipeL", dur: 1000 }, { name: "aucNote", effect: "fade", dur: 400, delay: 800 }] },
            ...[0, 1, 2].map((i) => ({ trigger: "click", items: ["", "_bar", "_h", "_t"].map((x2) => ({ name: `f10_${i}${x2}`, effect: "fade", dur: 500 })) }))]);
  notes("[7:05 to 7:45] First I fit every model on all 441 months. [click] This score, AUC, is the chance a model ranks a " +
    "drop month above a calm month: 0.5 is a coin flip. Graded this way, the complex models win. [click] The macro signals " +
    "all mattered; a wider credit spread roughly doubled the odds. [click] The best fit was the most complex model, with " +
    "the interaction term. [click] But putting all seven together, no single sign stood out, because they overlap: they're " +
    "all reacting to the same stress.");

  // ================================================================ 11. overfitting (light)
  s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "The results" });
  s.addText("On unseen years, the complex models overfit", { placeholder: "title" });
  await lightHeader(s, "The results", fa.FaChartBar);
  sub(s, "The real test: retrain each January using only earlier years, then predict the year ahead");
  const wins = [["1990–2004", "2005"], ["1990–2005", "2006"], ["1990–2006", "2007"], ["…", "…"], ["1990–2025", "2026"]];
  txt(s, "How the test works", { x: M, y: 1.95, w: 4.6, h: 0.4, fontSize: 15, bold: true, color: C.text1, objectName: "win_h" });
  wins.forEach(([tr, te], i) => {
    const y = 2.45 + i * 0.52, nm = `win${i}`, trw = i === 3 ? 2.5 : 2.1 + i * 0.25 + (i === 4 ? 0.6 : 0);
    if (i === 3) { txt(s, "⋮", { x: M + 1.0, y, w: 1.0, h: 0.4, fontSize: 18, color: C.accent6, align: "center", objectName: nm + "_a" });
      txt(s, " ", { x: M, y, w: 0.1, h: 0.1, objectName: nm + "_b" }); return; }
    s.addShape(pres.shapes.RECTANGLE, { x: M, y, w: trw, h: 0.36, fill: { color: X.accent4 }, line: { type: "none" }, objectName: nm + "_a" });
    txt(s, `train ${tr}`, { x: M + 0.1, y, w: trw, h: 0.36, fontSize: 11.5, color: C.background1, valign: "middle", objectName: nm + "_at" });
    s.addShape(pres.shapes.RECTANGLE, { x: M + trw + 0.05, y, w: 0.85, h: 0.36, fill: { color: X.accent3 }, line: { type: "none" }, objectName: nm + "_b" });
    txt(s, te, { x: M + trw + 0.05, y, w: 0.85, h: 0.36, fontSize: 11.5, bold: true, color: C.text1, align: "center", valign: "middle", objectName: nm + "_bt" });
  });
  const oov = D.flip.out_of_sample;
  s.addChart(pres.charts.BAR, [{ name: "Out-of-sample AUC", labels: D.flip.labels, values: oov }], { ...flip(oov, 5.75, 6.98), h: 3.1 });
  const os = D.oos_sum;
  card(s, M, 5.3, W - 2 * M, 1.5, X.dk1, "ofit");
  txt(s, "Why it flipped: overfitting", { x: M + 0.35, y: 5.42, w: 4.0, h: 0.4, fontSize: 17, bold: true, fontFace: THEME.headFontFace,
    color: C.accent3, objectName: "ofit_h" });
  txt(s, `The first training window had only ${os.first_train_events} big drops. With so few, the extra variables memorized the past ` +
    "instead of learning a pattern, like memorizing last year's exam answers.", { x: M + 0.35, y: 5.82, w: 6.9, h: 0.9, fontSize: 13.5,
    color: C.background2, valign: "top", objectName: "ofit_t" });
  txt(s, [{ text: "Accuracy of the probabilities (Brier skill vs. the historical rate)", options: { breakLine: true, fontSize: 11.5, color: C.background2 } },
          { text: `VIX alone  +${os.bss.M1.toFixed(3)}`, options: { bold: true, color: C.accent3, fontSize: 16, breakLine: true } },
          { text: `Most complex  ${os.bss.M9 < 0 ? "−" : "+"}${Math.abs(os.bss.M9).toFixed(3)}`, options: { color: C.background1, fontSize: 16 } }],
    { x: 8.35, y: 5.45, w: 4.25, h: 1.3, valign: "top", objectName: "ofit_s" });
  const winItems = [0, 1, 2, 3, 4].flatMap((i) => ["_a", "_at", "_b", "_bt"].map((x2) => ({ name: `win${i}${x2}`, effect: x2.startsWith("_a") ? "wipeL" : "fade", dur: 400, delay: i * 300 + (x2.startsWith("_b") ? 200 : 0) })));
  // the chart has no entrance effect: Morph carries it over from slide 10 and the bars rearrange
  anim(11, [{ trigger: "click", items: [{ name: "win_h", effect: "fade", dur: 300 }, ...winItems] },
            { trigger: "click", items: ["ofit", "ofit_h", "ofit_t", "ofit_s"].map((n, j) => ({ name: n, effect: "fade", dur: 500, delay: j === 3 ? 500 : 0 })) }]);
  notes("[7:45 to 8:45] But that's grading a student on the exact questions they studied. On years the models had never " +
    "seen, the ranking flips: VIX alone now scores best, and the in-sample winner drops to the bottom half. [click] Here's " +
    "how the test works. Every January from 2005 on, I retrained every model using only the years before, then had it " +
    "predict the year ahead, exactly like using it in real life: 262 months, 24 big drops. [click] That's overfitting. The first " +
    "training window had only 15 big drops, so the extra variables memorized the past instead of learning a real pattern. " +
    "On the accuracy of the probabilities themselves, VIX alone beats the historical rate, and the most complex model does " +
    "worse than just guessing the average. So the final model is the simplest: VIX alone.");

  // ================================================================ 12. the answer (split)
  pres.addSection({ title: "The answer" });
  s = pres.addSlide({ masterName: "SPLIT", sectionTitle: "The answer" });
  s.addText("The answer: VIX alone carries the signal", { placeholder: "title" });
  await splitHeader(s, "The answer", fa.FaBullseye);
  txt(s, "4.6×", { x: M, y: 3.55, w: PANEL - 1.0, h: 1.2, fontSize: 66, bold: true, fontFace: THEME.headFontFace, color: C.accent3 });
  txt(s, "higher odds of a 5%+ drop every time VIX doubles", { x: M, y: 4.75, w: PANEL - 1.1, h: 0.9, fontSize: 17, color: C.background2 });
  s.addChart(pres.charts.BAR, [{ name: "Chance of a 5%+ drop next month", labels: D.probs.vix.map((v) => `VIX ${v}`), values: D.probs.p }], {
    ...chartBase, x: PANEL + 0.4, y: 0.55, w: 8.25, h: 3.85, barDir: "col", chartColors: [X.accent1], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelColor: X.dk2, dataLabelFontSize: 17, valAxisHidden: true,
    valGridLine: { style: "none" }, catAxisLabelFontSize: 14, barGapWidthPct: 50, showTitle: true,
    title: "Chance of a 5%+ drop next month, by VIX at month-end", titleFontSize: 14, titleColor: X.dk2, objectName: "probChart" });
  const P = Object.fromEntries(D.probs.vix.map((v, i) => [v, D.probs.p[i]]));
  txt(s, "What \"doubling\" means", { x: PANEL + 0.5, y: 4.6, w: 5, h: 0.4, fontSize: 16, bold: true, color: C.text1, objectName: "dbl_h" });
  [[15, 30], [20, 40]].forEach(([a, b], i) => {
    const x = PANEL + 0.5 + i * 4.1, nm = `dbl${i}`;
    card(s, x, 5.05, 3.9, 1.35, TINT.cardIvory, nm);
    txt(s, [{ text: `VIX ${a} → ${b}`, options: { bold: true, color: C.text1, breakLine: true, fontSize: 17 } },
            { text: `${pct(P[a])} → ${pct(P[b])} chance of a big drop`, options: { color: C.accent1, fontSize: 14 } }],
      { x: x + 0.25, y: 5.15, w: 3.5, h: 1.15, valign: "middle", objectName: nm + "_t" });
  });
  txt(s, "Same 4.6× jump in the odds, wherever VIX starts", { x: PANEL + 0.5, y: 6.5, w: 8, h: 0.35, fontSize: 13, italic: true,
    color: C.accent6, objectName: "dbl_note" });
  anim(12, [{ trigger: "click", items: [{ name: "probChart", effect: "wipeU", dur: 1000 }] },
            { trigger: "click", items: [{ name: "dbl_h", effect: "fade", dur: 400 }, { name: "dbl0", effect: "fade", dur: 500 }, { name: "dbl0_t", effect: "fade", dur: 500 }] },
            { trigger: "click", items: [{ name: "dbl1", effect: "fade", dur: 500 }, { name: "dbl1_t", effect: "fade", dur: 500 }, { name: "dbl_note", effect: "fade", dur: 500, delay: 400 }] }]);
  notes("[8:45 to 9:30] So here's the answer. Every time VIX doubles, the odds of a big drop next month go up about 4.6 " +
    "times. [click] In plain probabilities: at a calm VIX of 15, about a 5% chance. At 20, about 9%. At 30, almost 19%. At " +
    "40, about 30%. [click] What does doubling mean? Going from 15 to 30 takes the chance from about 5% to 19%. [click] " +
    "And going from 20 to 40 takes it from about 9% to 30%. It's the same multiplication of the odds wherever VIX starts, " +
    "which is why I modeled VIX on a log scale.");

  // ================================================================ 13. the twist (light)
  s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "The answer" });
  s.addText("The twist: VIX predicts size, not direction", { placeholder: "title" });
  await lightHeader(s, "The twist", fa.FaExchangeAlt);
  sub(s, "Share of months followed by a 5%+ move, by VIX at the end of the month");
  s.addChart(pres.charts.BAR, [
    { name: "Big drop next month", labels: D.groups.labels, values: D.groups.drop },
    { name: "Big rally next month", labels: D.groups.labels, values: D.groups.rally }], {
    ...chartBase, x: M, y: 1.9, w: 8.4, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: [X.accent1, X.accent2],
    showLegend: true, legendPos: "t", legendFontSize: 14, legendColor: X.dk2, valAxisLabelFormatCode: "0%",
    catAxisLabelFontSize: 13, showCatAxisTitle: true, catAxisTitle: "VIX at the end of the month (eight equal groups)",
    catAxisTitleFontSize: 12, catAxisTitleColor: X.accent6, objectName: "dirChart" });
  card(s, 9.35, 1.9, 3.38, 3.25, TINT.cardGray, "tw");
  txt(s, "After the 45 highest-VIX months", { x: 9.55, y: 2.05, w: 3.0, h: 0.5, fontSize: 14, color: C.accent6, align: "center", objectName: "tw_h" });
  txt(s, [{ text: "19", options: { color: C.accent2, bold: true, fontSize: 48, fontFace: THEME.headFontFace } }, { text: "  rallies", options: { color: C.text2, fontSize: 16 } }],
    { x: 9.55, y: 2.55, w: 3.0, h: 1.05, align: "center", objectName: "tw_r" });
  txt(s, [{ text: "9", options: { color: C.accent1, bold: true, fontSize: 48, fontFace: THEME.headFontFace } }, { text: "  drops", options: { color: C.text2, fontSize: 16 } }],
    { x: 9.55, y: 3.65, w: 3.0, h: 1.05, align: "center", objectName: "tw_d" });
  card(s, 9.35, 5.3, 3.38, 1.2, X.dk1, "tw2");
  txt(s, "Given a big move, VIX can't tell which way it will go (p = 0.46)", { x: 9.55, y: 5.38, w: 3.0, h: 1.05, fontSize: 13.5,
    color: C.background1, valign: "middle", objectName: "tw2_t" });
  anim(13, [{ trigger: "click", items: [{ name: "dirChart", effect: "wipeU", dur: 1000 }] },
            { trigger: "click", items: ["tw", "tw_h", "tw_r"].map((n) => ({ name: n, effect: "fade", dur: 500 })).concat([{ name: "tw_d", effect: "fade", dur: 500, delay: 500 }]) },
            { trigger: "click", items: ["tw2", "tw2_t"].map((n) => ({ name: n, effect: "fade", dur: 500 })) }]);
  notes("[9:30 to 10:20] But here's the twist, and it's the most important finding. [click] Red is how often each VIX level " +
    "was followed by a big drop; green is how often it was followed by a big rally. As VIX rises, both go up, and rallies go " +
    "up even faster. [click] After the 45 highest-VIX months, there were 19 big rallies and only 9 big drops. Think of " +
    "spring 2009 or April 2020: panic peaked, then the market bounced hard. [click] And when the market does make a big move, " +
    "VIX can't tell you which way it will go. So VIX isn't a crash detector. It's a turbulence detector.");

  // ================================================================ 14. live call (ivory)
  pres.addSection({ title: "Live call" });
  s = pres.addSlide({ masterName: "IVORY", sectionTitle: "Live call" });
  s.addText(`Live call: ${NEXT_MONTH}`, { placeholder: "title" });
  await lightHeader(s, "Live call", fa.FaBolt);
  sub(s, `VIX closed at ${D.vix_now.toFixed(1)} on ${D.vix_date}. What does the model say for ${NEXT_MONTH.split(" ")[0]}?`);
  [[D.drop, "chance of a 5%+ drop", C.accent1], [D.rally, "chance of a 5%+ rally", C.accent2]].forEach(([v, lab, c], i) => {
    const x = M + i * 6.17, nm = `live${i}`;
    card(s, x, 2.05, 5.95, 3.9, X.lt1, nm);
    txt(s, pct(v.p), { x, y: 2.45, w: 5.95, h: 1.5, fontSize: 80, bold: true, fontFace: THEME.headFontFace, color: c, align: "center", objectName: nm + "_n" });
    txt(s, lab, { x, y: 4.0, w: 5.95, h: 0.5, fontSize: 22, color: C.text1, align: "center", objectName: nm + "_l" });
    txt(s, `average month: ${pct(v.base)}`, { x, y: 4.6, w: 5.95, h: 0.5, fontSize: 18, color: C.accent6, align: "center", objectName: nm + "_b" });
  });
  txt(s, "Both go up: the model expects a bigger move, not a specific direction.", { x: M, y: 6.2, w: W - 2 * M, h: 0.45,
    fontSize: 17, italic: true, color: C.text2, align: "center", objectName: "liveNote" });
  anim(14, [0, 1].map((i) => ({ trigger: "click", items: ["", "_n", "_l", "_b"].map((x2) => ({ name: `live${i}${x2}`, effect: "fade", dur: 500 })) }))
    .concat([{ trigger: "click", items: [{ name: "liveNote", effect: "fade", dur: 500 }] }]));
  notes("[10:20 to 11:00] Let's put it to work on something none of us knows yet. On November 30th, VIX closed at about 22. " +
    "[click] The model says there's a 10.3% chance of a 5% drop this December, a bit above the 8.8% for an average month. " +
    "[click] But the same VIX level puts the chance of a 5% rally at 18%, up from 15%. [click] Both go up together: exactly " +
    "the turbulence point. We'll find out how it played out in a few weeks.");

  // ================================================================ 15. trust (light)
  pres.addSection({ title: "Final thoughts" });
  s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "Final thoughts" });
  s.addText("How much should we trust it?", { placeholder: "title" });
  await lightHeader(s, "Final thoughts", fa.FaClipboardCheck);
  const trust = [["It holds up", X.accent2, fa.FaCheckCircle, ["Same result without 2008 or 2020", "Stable before and after 2008", "Stronger for bigger drops"]],
                 ["Keep in mind", X.accent3, fa.FaExclamationCircle, ["Only 39 drops to learn from", "Some of its edge comes from 2008", "VIX reflects fear; it doesn't cause drops"]]];
  for (let i = 0; i < 2; i++) {
    const x = M + i * 6.17, nm = `tr${i}`;
    card(s, x, 1.7, 5.95, 4.6, TINT.cardGray, nm);
    await disc(s, x + 0.4, 2.05, 0.8, trust[i][1], trust[i][2], "FFFFFF", nm);
    txt(s, trust[i][0], { x: x + 1.45, y: 2.05, w: 4.3, h: 0.8, fontSize: 28, bold: true, fontFace: THEME.headFontFace, color: C.text1, valign: "middle", objectName: nm + "_h" });
    txt(s, trust[i][3].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < 2 } })),
      { x: x + 0.5, y: 3.25, w: 5.15, h: 2.8, fontSize: 22, color: C.text2, paraSpaceAfter: 20, valign: "top", objectName: nm + "_b" });
  }
  anim(15, [0, 1].map((i) => ({ trigger: "click", items: ["", "_c", "_i", "_h", "_b"].map((x2) => ({ name: `tr${i}${x2}`, effect: "fade", dur: 500 })) })));
  notes("[11:00 to 11:35] How much should we trust this? [click] The VIX effect holds up: it's about the same if I remove " +
    "2008 or 2020, it's stable before and after 2008, and it gets stronger for bigger drops. The instructor's suggestions, " +
    "like averaging VIX over the last week or capping extreme values, didn't change the answer either. [click] But keep in " +
    "mind: only 39 drops to learn from, so the estimates are noisy; part of the edge comes from 2008; and VIX reflects fear, " +
    "it doesn't cause the drops.");

  // ================================================================ 16. takeaways
  pres.addSection({ title: "Conclusion" });
  s = pres.addSlide({ masterName: "CLOSING", sectionTitle: "Conclusion" });
  s.addText("Takeaways", { placeholder: "title" });
  const take = [["VIX carries real signal", "a doubling means about 4.6× the odds of a big drop"],
                ["Simpler was better", "complex models fit the past, but failed on the future"],
                ["Volatility, not direction", "use it to size risk and hedges, not to time the market"]];
  take.forEach(([h, t], i) => {
    const y = 1.9 + i * 1.35, nm = `tk${i}`;
    txt(s, String(i + 1), { x: M, y, w: 0.7, h: 0.9, fontSize: 44, bold: true, fontFace: THEME.headFontFace, color: C.accent3, valign: "top", objectName: nm + "_n" });
    txt(s, h, { x: M + 0.9, y: y + 0.02, w: 7.3, h: 0.55, fontSize: 26, bold: true, fontFace: THEME.headFontFace, color: C.background1, objectName: nm + "_h" });
    txt(s, t, { x: M + 0.9, y: y + 0.6, w: 7.3, h: 0.45, fontSize: 18, color: C.background2, objectName: nm + "_t" });
  });
  await orb(s, fa.FaComments, 9.05, 1.75, 3.4, 0.24, -0.85);
  txt(s, [{ text: "Thank you", options: { fontSize: 30, bold: true, breakLine: true, fontFace: THEME.headFontFace } },
          { text: "Questions?", options: { fontSize: 18 } }], { x: 9.15, y: 3.55, w: 3.2, h: 1.3, align: "center", valign: "top", color: C.text1 });
  txt(s, [{ text: "Code, data, and report: ", options: { color: C.accent6 } },
          { text: "github.com/avinashsriram1/ADSP-31011-Statistical-Models-for-Data-Science",
            options: { color: C.accent3, hyperlink: { url: "https://github.com/avinashsriram1/ADSP-31011-Statistical-Models-for-Data-Science/tree/main/Final%20Project" } } }],
    { x: M, y: 6.4, w: 12, h: 0.4, fontSize: 14 });
  anim(16, [0, 1, 2].map((i) => ({ trigger: "click", items: ["_n", "_h", "_t"].map((x2) => ({ name: `tk${i}${x2}`, effect: "fade", dur: 500 })) })));
  notes("[11:35 to 12:00] To wrap up. [click] One: VIX carries real information about next month's risk; a doubling means " +
    "about 4.6 times the odds of a big drop. [click] Two: simpler was better; the complex models fit the past but failed on " +
    "the future. [click] Three: VIX measures turbulence, not direction, so use it to size risk and hedges, not to time the " +
    "market. All the code, data, and the full report are on GitHub. Thank you, I'm happy to take questions.");

  await pres.writeFile({ fileName: OUT });
  if (applyTheme) await applyTheme(OUT, THEME);
  fs.writeFileSync(__dirname + "/motion.json", JSON.stringify(MOTION, null, 1));
  console.log("wrote", OUT, "and motion.json");
})();
