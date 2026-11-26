// Builds presentation/02_case_study.pptx — full case-study deck following docs/SLIDE_PLAN.md.
// Parts: A data foundations (Codex, docs/DATA_FOUNDATIONS.md), B exploration (docs/EDA.md),
// C econometric model (14_store3_grocery.py; wording follows Codex's review in LOG.md).
// Run from the repository root:  PPTX_SKILL=<pptx skill dir> node presentation/build_02_case_study.js
// Figures are read from figures/; every number is from the docs or figures/model/store3_GROCERY_I_output.txt.
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const ROOT = path.resolve(process.env.FAV_ROOT || ".");
const RATIO = require(path.join(ROOT, "presentation", "figure_ratios.json"));   // width/height per figure

const THEME = {
  name: "Store sales case study", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1F2A1F", lt1: "FFFFFF", dk2: "2C5F2D", lt2: "EEF3E8", accent1: "2C5F2D", accent2: "97BC62",
            accent3: "B85042", accent4: "50808E", accent5: "D9A441", accent6: "6B6B6B", hlink: "2C5F2D", folHlink: "50808E" },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Store sales: from raw data to a 28-day forecast";
pres.author = "Vivek Bhargava";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "DARK", background: { color: H.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 38, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.6, fontSize: 18, color: C.background2, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: H.lt1 }, margin: [0.4, 0.6, 0.5, 0.6],
  slideNumber: { x: 12.5, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.25, w: 12.1, h: 0.85, fontSize: 24, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
  ],
});

let section = "";
const sec = (t) => { pres.addSection({ title: t }); section = t; };
const content = () => pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
const bulletRuns = (items, size) => items.map((t, i) => {
  const [head, ...rest] = t.split("|");
  const runs = rest.length ? [{ text: head, options: { bold: true, color: C.text2 } }, { text: rest.join("|") }] : [{ text: head }];
  return runs.map((r, j) => ({ text: r.text, options: Object.assign({ bullet: j === 0, breakLine: j === runs.length - 1 && i < items.length - 1, fontSize: size }, r.options || {}) }));
}).flat();
const addBullets = (s, items, o) => s.addText(bulletRuns(items, (o && o.fontSize) || 15),
  Object.assign({ isTextBox: true, color: C.text1, paraSpaceAfter: 6, valign: "top" }, o));
const takeaway = (s, t) => s.addText(t, { isTextBox: true, x: 0.6, y: 6.55, w: 12.1, h: 0.45, fontSize: 15, italic: true, bold: true, color: C.text2, margin: 0 });
const src = (s, t) => s.addText(t, { isTextBox: true, x: 0.6, y: 7.05, w: 11.5, h: 0.3, fontSize: 9, color: "6B6B6B", margin: 0 });
const hdr = { bold: true, color: C.background1, fill: { color: H.dk2 }, fontSize: 12 };
const cell = (t, o) => ({ text: String(t), options: Object.assign({ fontSize: 12, color: C.text1 }, o) });
const table = (s, rows, o) => s.addTable(rows, Object.assign({ border: { type: "solid", pt: 0.5, color: "C8D3C0" }, fill: { color: H.lt1 }, valign: "middle", margin: 0.05 }, o));

// Figure slide: wide figures on top with bullets below; narrower ones left with bullets right.
function fig(title, img, bullets, take, notes, source) {
  const s = content();
  s.addText(title, { placeholder: "title" });
  const r = RATIO[img];
  const file = path.join(ROOT, "figures", img);
  if (r >= 2.6) {
    let w = 12.1, h = w / r;
    if (h > 3.55) { h = 3.55; w = h * r; }
    s.addImage({ path: file, x: 0.6 + (12.1 - w) / 2, y: 1.15, w, h, altText: title });
    addBullets(s, bullets, { x: 0.6, y: 1.25 + h, w: 12.1, h: 6.45 - (1.25 + h), fontSize: 14 });
  } else {
    let w = 7.6, h = w / r;
    if (h > 5.2) { h = 5.2; w = h * r; }
    s.addImage({ path: file, x: 0.6, y: 1.2, w, h, altText: title });
    addBullets(s, bullets, { x: 0.9 + w, y: 1.2, w: 12.1 - w - 0.3, h: 5.2, fontSize: 14 });
  }
  if (take) takeaway(s, take);
  src(s, source || ("Figure: figures/" + img));
  s.addNotes(notes);
  return s;
}

// ============================================================== OPENING
sec("Opening");
let s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
s.addText("Store sales: from raw data to a 28-day forecast", { placeholder: "title" });
s.addText("Freshflow demand-forecasting case study · Vivek Bhargava", { placeholder: "body" });
s.addNotes("Three parts: what the data records, what it shows, and a basic econometric model with a 28-day forecast for one store and product family. The emphasis is on reasoning and on what each number means.");

s = content(); s.addText("The task, and what exactly we forecast", { placeholder: "title" });
addBullets(s, ["Brief: |explore the data, forecast demand for the next 4 weeks (28 days), judge forecast quality in business terms",
  "Data: |an Ecuadorian grocery chain — 54 stores × 33 product families, daily, 2013-01-01 to 2017-08-15"], { x: 0.6, y: 1.2, w: 12.1, h: 1.1 });
table(s, [[cell("Target", hdr), cell("Size", hdr), cell("Used for", hdr), cell("Limit", hdr)],
  [cell("Store 3, GROCERY I"), cell("1 store × family series"), cell("Econometric model and 28-day forecast"), cell("One series only")],
  [cell("All 1,782 store × family series"), cell("Data audit and exploration"), cell("Understanding zeros, calendar, events"), cell("Chain totals mix demand and recording changes")],
  [cell("Kaggle test rows"), cell("16 days × 54 × 33 = 28,512 rows"), cell("Context only"), cell("Different horizon (16 days) and metric")]],
  { x: 0.6, y: 2.5, w: 12.1, colW: [2.9, 3.0, 3.4, 2.8] });
takeaway(s, "We forecast a real store × family series; the 28-day business exercise is kept separate from Kaggle's 16-day test.");
s.addNotes("Kaggle's test file needs one prediction per date × store × family: 16 days × 54 stores × 33 families = 28,512 rows. The Freshflow brief asks for a 4-week forecast and an assessment of its quality, which is what we evaluate. We model one real store × family series (Store 3, GROCERY I) and use all series to understand the data.");

s = content(); s.addText("Roadmap", { placeholder: "title" });
[["A", "What the data records", "one row, zeros, missing dates, holidays, promotions"],
 ["B", "What the data shows", "trend, families, stores, week, month start, December, earthquake"],
 ["C", "Econometric model", "logs, ADF/KPSS, calendar regression, AR errors, residual checks"],
 ["D", "Forecast and limits", "28-day check against a naive benchmark, 90-day behaviour, next steps"]].forEach(([k, a, b], i) => {
  const y = 1.4 + i * 1.25;
  s.addShape(pres.shapes.OVAL, { x: 0.8, y, w: 0.8, h: 0.8, fill: { color: H.dk2 }, line: { color: H.dk2 }, objectName: "step " + k });
  s.addText(k, { isTextBox: true, x: 0.8, y, w: 0.8, h: 0.8, fontSize: 22, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0 });
  s.addText([{ text: a, options: { bold: true, fontSize: 20, color: C.text2, breakLine: true } }, { text: b, options: { fontSize: 15, color: C.text1 } }],
    { isTextBox: true, x: 1.9, y: y - 0.1, w: 10.5, h: 1.0, valign: "middle" });
});
s.addNotes("Part A follows Codex's data-foundations guide (docs/DATA_FOUNDATIONS.md), Part B the exploration (docs/EDA.md), Parts C and D the model script 14_store3_grocery.py.");

// ============================================================== PART A
sec("A · What the data records");
s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
s.addText("A · What the data actually records", { placeholder: "title" });
s.addText("Before forecasting: what one number means, and which changes come from how the data is recorded", { placeholder: "body" });
s.addNotes("Source: docs/DATA_FOUNDATIONS.md, figures from 16_codex_data_foundations.py.");

s = content(); s.addText("One row = one store, one product family, one date", { placeholder: "title" });
const box = (x, y, w, hh, head, body, fill) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: hh, fill: { color: fill || H.lt2 }, line: { color: fill || H.lt2 }, rectRadius: 0.08, objectName: "box " + head });
  s.addText([{ text: head, options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } }, { text: body, options: { fontSize: 13, color: C.text1 } }],
    { isTextBox: true, x: x + 0.12, y: y + 0.08, w: w - 0.24, h: hh - 0.16, valign: "top" });
};
box(0.6, 1.3, 3.8, 1.5, "2 Jan 2013 · Store 1", "33 rows that day — one per product family");
box(4.8, 1.3, 3.8, 1.5, "BREAD/BAKERY: 470.652", "recorded sales quantity (not money); decimals = sold by weight; 0 items on promotion");
box(9.0, 1.3, 3.7, 1.5, "transactions.csv: 2,111", "receipts for the whole store-day — not per family, not unique customers");
addBullets(s, ["Sales |is a recorded quantity. Families use different units (pieces, kg), so summing across families gives timing, not revenue",
  "Joining files keeps the grain: |transactions are copied onto all 33 family rows of a store-day and must be counted once",
  "Known in advance: |calendar, weekdays, holidays", "Not known at forecast time: |future transactions, future oil prices"], { x: 0.6, y: 3.2, w: 12.1, h: 3.0 });
takeaway(s, "Know what one number measures before modelling it.");
src(s, "Source: docs/DATA_FOUNDATIONS.md; raw train.csv and transactions.csv");
s.addNotes("WORKED EXAMPLE: on 2013-01-02 Store 1 recorded BREAD/BAKERY sales of 470.652 with 0 items on promotion; transactions.csv records 2,111 transactions for the whole store that day.\n\nUNITS: sales is a recorded quantity; Kaggle does not state units. Decimals arise for goods sold by weight. It is not revenue.\n\nJOINS: store details by store; transactions by date + store; oil by date; holidays by date + location. After the join, the 2,111 appears on all 33 family rows — sum it once per store-day.\n\nFORECAST INPUTS: future transactions are not in the test file and future oil prices were not known at the forecast date, so they help explain the past but are not forecast regressors.");

fig("Decimals are normal: some goods are sold by weight", "data_foundations/fig_codex_fractional_sales.png",
  ["Shows: |share of rows with a non-integer sales quantity, by family",
   "15.4% |of all rows are non-integer, concentrated in MEATS and POULTRY, also BREAD/BAKERY",
   "Meaning: |a decimal is a normal feature of the field, not an error to round away",
   "Caution: |families use different units — do not add them as one volume"],
  "Treat sales as a quantity in the family's own unit.", "Non-integer quantities concentrate in weighed goods (meat, poultry, deli, produce): 15.4% of all train rows. The chart counts rows; it does not claim a common unit. Source: 16_codex_data_foundations.py.");

fig("No row, a store-wide zero and a family zero are three different things", "data_foundations/fig_audit_cell1_dates.png",
  ["25 December 2013–16: |no rows at all — a missing date, not a zero",
   "1 January: |rows exist, but only 1–2 of 54 stores record sales — recorded zeros",
   "Every other observed date |has all 54 × 33 = 1,782 rows",
   "Modelling: |both 25 Dec and 1 Jan treated as days on which demand was not observed"],
  "A missing date has no rows; a zero is a value in a row that exists.", "The chart shows the daily row count around Christmas: 1,782 on normal days, none on 25 December. On 1 January rows exist but almost every store records nothing. Neither tells us the store was closed; the file only shows recorded sales.");

fig("A first recorded sale is not a verified opening date", "data_foundations/fig_zero_late_store.png",
  ["Store 52: |all families zero on 19 April 2017, 31 families with sales on 20 April",
   "Eight stores |first record sales after the start of 2013",
   "Meaning: |before its first sale a store's zeros are not weak demand",
   "Caution: |the file shows recorded sales, not openings or closures"],
  "Zeros before a store's first sale say nothing about demand.", "Store 52 is the clearest late starter. We call 20 April 2017 its first positive recorded sale; the data cannot confirm a physical opening date.");

fig("How you count zeros changes the answer", "data_foundations/fig_audit_cell3_denominator.png",
  ["All days after first sale: |only 25 of 1,782 series have no zeros",
   "Only days the store traded: |678 series have no zeros",
   "Why: |store-wide zero days such as 1 January put a zero into every family",
   "Lesson: |define the denominator before quoting a zero share"],
  "Same data, different denominator — 25 vs 678 clean series.", "Column 1 counts each series' zero share over all days after the store's first positive sale; column 2 only over store-days with positive total sales. A series zero only on the five 1 January dates is about 0.3% zero in the first count and 0% in the second. Sources: 01_data_audit.py cells 2–3; 16_codex_data_foundations.py.");

fig("Some zero patterns cover a whole product family", "data_foundations/fig_eda_family_coverage.png",
  ["Question: |on days a store sold anything, did it sell this family?",
   "BREAD/BAKERY: |positive throughout",
   "HOME CARE: |no positive store-days in 2013, widely sold later",
   "Meaning: |early HOME CARE zeros are not 'no demand' — the family was not yet being sold or recorded"],
  "Whole-family zeros are a recording or assortment pattern, not daily demand.", "The file does not say whether the change was in assortment, availability or recording. Several non-food families (CELEBRATION, HOME CARE, MAGAZINES, PET SUPPLIES) are zero in every store throughout 2013.");

fig("A store can go quiet for months and then resume", "data_foundations/fig_zero_store_pause.png",
  ["Store 18: |no positive sales in any family from 15 Aug to 2 Dec 2016",
   "Rows are present |throughout (grey); sales return afterwards (colour)",
   "Meaning: |a store-wide zero spell, not 110 days of weak demand per family",
   "Caution: |not proof of a physical closure"],
  "Store-wide zero spells must be treated as unobserved demand.", "Five more chosen examples follow — they illustrate patterns, they do not measure how common each pattern is. Each figure counts days with any positive sale, so units are not mixed.");

fig("A family can appear late and disappear for whole months", "data_foundations/fig_zero_home_care.png",
  ["Store 1, HOME CARE: |first positive sale 2 January 2014",
   "2014: |whole months with no HOME CARE sales while the store sells other things",
   "Nationwide: |the same zero months occur across the family",
   "Meaning: |broader than one store's customers — a recording or assortment pattern"],
  null, "We can see the recording pattern; the data cannot tell us its cause.");

fig("Never sold at one store, sold at another — 53 such histories", "data_foundations/fig_codex_never_positive.png",
  ["Store 9: |BOOKS never positive in the whole training period; Store 1 does sell BOOKS",
   "53 store × family histories |never record a positive sale",
   "Concentrated in |BOOKS (28), BABY CARE (12), LADIESWEAR (10), LAWN AND GARDEN (3)",
   "Forecast: |0 for these, after checking them"],
  "All-zero histories need a rule, not a model.", "Figures fig_zero_never_books.png (Store 1 vs Store 9) and fig_codex_never_positive.png. BOOKS at Store 1 first sells on 13 October 2016 and is then intermittent (fig_zero_sparse_books.png); Store 6 stops recording SCHOOL AND OFFICE SUPPLIES after 12 January 2017 while still selling other families (fig_zero_stopped_school.png).");

fig("Holidays must match the right place and the right day", "data_foundations/fig_codex_holiday_scope.png",
  ["National |holidays apply to all 54 stores; a Riobamba local holiday to 1 store",
   "Moved holidays: |the holiday marked transferred from 10 Aug 2017 is observed on 11 Aug — count it once",
   "Overlaps: |21 Apr 2016 has a local Riobamba holiday and a national earthquake event",
   "A holiday label |is calendar context, not proof that a store closed"],
  "Calendar records are joined by date and location.", "Rule: national → all stores, regional → stores in that state, local → stores in that city. Rows with transferred=True are dropped; the 'Transfer' row marks the day off.");

fig("Promotion counts need a coverage check", "data_foundations/fig_eda_promotion_coverage.png",
  ["2013: |no row reports any item on promotion",
   "Later: |positive counts become common (10% of rows in 2014, 45% in 2017)",
   "Meaning: |a zero in 2013 is not proof that no promotion happened",
   "Forecasting: |future promotions usable only if the schedule is known at the forecast date"],
  "Promotions are informative history, not a safe forecast input.", "onpromotion counts promoted items for a store-family-day. Recording appears to start in 2014.");

// ============================================================== PART B
sec("B · What the data shows");
s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
s.addText("B · What the data shows", { placeholder: "title" });
s.addText("Fourteen basic views; each number explained", { placeholder: "body" });
s.addNotes("Source: docs/EDA.md, figures from 03_eda.py. Ratios like 1.30 mean 30% above a normal day.");

fig("The chain total is not a demand series", "eda/01_total_sales.png",
  ["Mean daily total: |386,822 (2013) → 792,962 (2016) — roughly doubles",
   "Step jumps |in early 2014 and mid-2015: families start being recorded, 8 stores join",
   "1 January |almost zero every year; December peaks",
   "Consequence: |model one store × family series, not the chain total"],
  "Growth in the total mixes demand with changes in what is recorded.", "Total = sum over all stores and families (mixed units): good for timing and shape, not revenue. The 28-day mean jumps in steps that coincide with families appearing (Part A) and stores joining.");

fig("A few families and stores carry most of the volume", "eda/02_family_share.png",
  ["Last 12 months: |GROCERY I 29.6%, BEVERAGES 22.2%, PRODUCE 15.0%",
   "Top 3 = 66.9%, |top 10 = 93.1%; 14 families below 0.1% each",
   "Stores: |type A average 30,686/day, type C 8,299; largest store 9.9× the smallest",
   "Meaning: |a volume-weighted error (WAPE) is decided by the staples"],
  "Concentration decides which errors matter.", "Shares add quantities of different units, so read them as rough weights. Store size by type is in the appendix (03_store_size.png).");

fig("Sales are strongly skewed — logs make them symmetric", "eda/04_distribution.png",
  ["Positive daily sales: |median 78.5 vs mean 520.7",
   "Skewness |6.2 in levels, −0.03 in logs",
   "Meaning: |a few very large store × family series pull the mean up",
   "Changes are proportional |('+30% on Sundays'), so models use log sales"],
  "On the log scale, sales behave like a symmetric variable.", "Mean far above median = right skew. Taking logs turns multiplicative effects into additive ones and stabilises the spread (Part C).");

fig("Zeros fall from half the rows to a sixth", "eda/05_zero_heatmap.png",
  ["Zero share: |50.5% (2013), 37.2%, 29.3%, 18.4%, 15.1% (2017)",
   "Concentrated |in non-food families and early years",
   ">95% zero in 2013, <20% in 2016: |MAGAZINES, CELEBRATION, HOME CARE, HOME AND KITCHEN I/II, PLAYERS AND ELECTRONICS",
   "Food staples |are almost never zero"],
  "Zeros mostly record what was not yet tracked.", "A family zero in every store for a whole year was most likely not recorded yet. The data cannot separate non-recording, stock-outs and no demand.");

fig("The number of selling stores changes over time", "eda/06_stores_selling.png",
  ["46 → 54 stores |recording sales; 8 first sell after Jan 2013",
   "Store 52 |starts only in April 2017",
   "1 January: |only 1–2 stores record sales",
   "Dips: |stores with runs of zero-sales days"],
  "Hold the store set fixed before reading growth.", "Store numbers with late first sales: 36 (May 2013), 53 (May 2014), 20, 29, 21, 42, 22 (2015), 52 (April 2017).");

fig("The week is the strongest and most regular pattern", "eda/07_weekday.png",
  ["Measured as: |day ÷ mean of the 28 days around it (four of each weekday)",
   "Median: |Sun 1.30, Sat 1.17, Mon 0.94, Wed 0.91, Fri 0.90, Tue 0.86, Thu 0.76",
   "Meaning: |a Sunday sells 30% more than an average day around it, a Thursday 24% less",
   "Model: |weekday dummies"],
  "Capture the week first; everything else is smaller.", "Last two years. The 28-day window contains exactly four of each weekday, so it favours no day and moves with the trend. Narrow boxes = a regular pattern.");

fig("Sales peak at the start of the month — not on payday", "eda/08_day_of_month.png",
  ["Weekday-adjusted: |day 1 = 1.23, then 1.18, 1.15, 1.10, 1.05 (day 5)",
   "Payday 15th: |0.97; days 20–28: 0.96 on average",
   "Public-sector salaries |are paid on the 15th and the last day of the month",
   "Reading: |spending follows the money with a lag — an association, not a proven mechanism"],
  "The day after the money arrives matters, the payday itself does not.", "Each day's ratio is divided by its weekday average first, so a month starting on a Sunday does not look like a month-start effect. Red bars mark the 15th and 31st.");

fig("December peak; holidays vary a lot", "eda/09_month.png",
  ["December: |1.33 × an average day (2014–2016)",
   "Rest of the year |fairly flat; February lowest (0.83)",
   "National days off: |median 1.09 of nearby same weekdays, range 0.76–1.68",
   "Model: |month dummies, holiday and 21–24 December dummies"],
  "December is the annual effect; holidays are heterogeneous.", "Only three full years enter the month estimate. Holiday effects range from a fall of 24% to a rise of 68% depending on the holiday.");

fig("The 2016 earthquake nearly doubled sales for six days", "eda/10_earthquake.png",
  ["Earthquake: |Saturday 16 April 2016, evening",
   "Sales vs same weekday in 4 prior weeks: |1.26 (17 Apr), 1.91 (18 Apr), 1.76, 1.52, 1.66, 1.20 (22 Apr)",
   "Back to normal |by 24 April (1.03)",
   "Model: |one dummy for 17–22 April 2016 keeps this one-off out of the other estimates"],
  "A one-off shock gets its own dummy.", "The holiday file flags a 31-day window; a dummy over 31 days would average six surge days with 25 normal ones.");

const s3 = content(); s3.addText("Context variables explain the past but cannot drive the forecast", { placeholder: "title" });
s3.addImage({ path: path.join(ROOT, "figures", "eda/12_oil.png"), x: 0.6, y: 1.2, w: 6.4, h: 6.4 / RATIO["eda/12_oil.png"], altText: "oil" });
s3.addImage({ path: path.join(ROOT, "figures", "eda/13_transactions.png"), x: 0.6, y: 3.45, w: 3.4, h: 3.4 / RATIO["eda/13_transactions.png"], altText: "transactions" });
addBullets(s3, ["Oil: |98.0 USD (2013) → 43.2 USD (2016) while sales rose",
  "Monthly correlation −0.79 in levels |but 0.03 in month-to-month changes: spurious correlation between two trending series",
  "Transactions vs sales: |correlation 0.84 per store-day — but unknown for the future",
  "Promotions: |rows with a promotion sell more (GROCERY I 4,736 vs 604) — but stores promote where they expect demand: association, not effect"],
  { x: 7.3, y: 1.2, w: 5.4, h: 5.2, fontSize: 14 });
takeaway(s3, "Only inputs known at the forecast date belong in the forecast.");
src(s3, "Figures: figures/eda/12_oil.png, 13_transactions.png (11_promotions.png in docs/EDA.md)");
s3.addNotes("Oil halved in late 2014 while sales kept rising; the strong negative correlation in levels exists only because one series trends down and the other up — changes are unrelated. Transactions and future oil prices are unknown at the forecast date. Promotions: recorded only from 2014; association, not a causal promotion effect.");

// ============================================================== PART C
sec("C · Econometric model");
s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
s.addText("C · A basic econometric model for one series", { placeholder: "title" });
s.addText("Store 3, GROCERY I: logs → integration order → calendar regression → AR errors → residual checks", { placeholder: "body" });
s.addNotes("Source: 14_store3_grocery.py; all numbers from figures/model/store3_GROCERY_I_output.txt. Wording follows Codex's review: the model is a teaching baseline, d = 0 is a working assumption, coefficients are conditional associations, and the test window is a retrospective check.");

fig("The series: Store 3, GROCERY I", "eda/14_store3_grocery.png",
  ["Quito, store type D; |1,688 days, only gaps 25 Dec (4) and 1 Jan (5)",
   "Mean daily sales: |6,364 (2013) → 7,216 → 8,005 → 8,628 → 8,825 (2017, Jan–Aug)",
   "Growth slows |from +13% to about +2–4% a year",
   "Weekday: |Thursday 6,047 vs Sunday 10,207; December highest"],
  "A clean real series: no outliers, only holiday gaps.", "Train: 2013-01-02 to 2017-07-18 (1,659 days, 8 missing). Test window: the last 28 days, 2017-07-19 to 2017-08-15.");

fig("Why logs: in units the swings grow with the level", "model/store3_GROCERY_I_1_level_vs_log.png",
  ["SD of daily sales: |1,658 (2013) → 2,421 (2016)",
   "SD of log sales: |0.246 → 0.250 — constant",
   "Rolling mean vs rolling SD: |correlation 0.74 in levels, 0.18 in logs",
   "So: |constant error variance in logs, and effects read as %"],
  "Logs fix the variance; differencing would not.", "ARMA and regression assume the error has the same variance every day. In levels the spread is about 26% of the mean every year, so it grows with the store. A log difference is roughly a % change, which makes the spread constant. Differencing alone would leave the growing spread (SD of daily change 1,647 in 2013 vs 2,226 in 2016).");

s = content(); s.addText("The model in one equation", { placeholder: "title" });
s.addText([
  { text: "y_t = log(sales_t) = μ_t + x_t", options: { bold: true, fontSize: 20, color: C.text2, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "μ_t = c + b·t + Σ g_k·Weekday_k,t + Σ d_m·Month_m,t + θ1·Payday_t + θ2·AfterPayday_t + θ3·Holiday_t + θ4·PreXmas_t + θ5·Quake_t", options: { fontSize: 15, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "x_t = φ1·x_{t−1} + φ2·x_{t−2} + φ3·x_{t−3} + e_t,   e_t ~ white noise (0, σ²)", options: { fontSize: 15 } },
], { isTextBox: true, x: 0.6, y: 1.25, w: 12.1, h: 2.0, valign: "top", fontFace: "Cambria" });
table(s, [[cell("Part", hdr), cell("Meaning", hdr), cell("Parameters", hdr)],
  [cell("μ_t calendar"), cell("what a normal day of this kind sells: trend, weekday (base Monday), month (base January), salary days, holidays, Christmas run-up, earthquake"), cell("24")],
  [cell("x_t surprise"), cell("how far today is above or below its calendar value; yesterday's surprise carries over"), cell("3 (φ) + σ²")],
  [cell("Reading"), cell("exp(coefficient) − 1 = % effect of a dummy, holding the others fixed"), cell("")]],
  { x: 0.6, y: 3.45, w: 12.1, colW: [2.0, 8.6, 1.5] });
takeaway(s, "Calendar first, then model what is left: a regression with autoregressive errors.");
s.addNotes("This is a regression with AR errors (SARIMAX with exogenous regressors). The equivalent textbook form puts lags of y directly into the regression; the dynamics are the same, but then each dummy coefficient is only the day-one effect (total effect = coefficient / (1 − φ)). Lagged weekday dummies are not needed: yesterday's weekday is a relabelling of today's. Missing days (25 Dec, 1 Jan) are handled by the Kalman filter.");

s = content(); s.addText("Order of integration: ADF and KPSS disagree", { placeholder: "title" });
table(s, [[cell("Test", hdr), cell("Null hypothesis", hdr), cell("Statistic", hdr), cell("5% critical value", hdr), cell("Result", hdr)],
  [cell("ADF (constant + trend, 37 lags)"), cell("unit root: shocks are permanent"), cell("−5.51"), cell("−3.41"), cell("reject → no unit root", { bold: true })],
  [cell("KPSS (constant + trend)"), cell("stationary around a straight-line trend"), cell("0.158 (p 0.04)"), cell("0.146"), cell("reject at 5%, not at 1%", { bold: true })]],
  { x: 0.6, y: 1.3, w: 12.1, colW: [3.0, 3.4, 1.8, 1.8, 2.1] });
addBullets(s, ["Together: |the series reverts to a trend, but one straight line for 2013–2017 is imperfect — growth slows",
  "Robust: |same result whichever way the 9 missing days are filled",
  "Decision: |work with d = 0 (log levels with trend) as an assumption, and watch the trend in the forecast"], { x: 0.6, y: 3.2, w: 12.1, h: 2.8 });
takeaway(s, "No unit root, but a straight-line trend is a working assumption, not a fact.");
s.addNotes("ADF regresses Δy_t on y_{t−1}, constant, trend and lagged Δy_t; a statistic below the critical value rejects the unit root. KPSS reverses the hypotheses. Read together: ADF rejects & KPSS does not → trend-stationary; ADF does not & KPSS rejects → unit root; both reject (our case) → no unit root, but the trend specification is imperfect. Weekday means removed before testing; missing days interpolated for the tests only. ADF on the first difference: −8.29.");

s = content(); s.addText("What each calendar effect is worth", { placeholder: "title" });
const eff = [["Sunday vs Monday", "+39.7%", "36.4 – 43.0", "0.000"], ["Saturday vs Monday", "+28.9%", "26.1 – 31.7", "0.000"], ["Thursday vs Monday", "−17.4%", "−18.7 – −16.0", "0.000"],
  ["December vs January", "+23.5%", "14.0 – 33.8", "0.000"], ["Payday (15th, last day)", "+0.9%", "−1.6 – 3.5", "0.48"], ["1–3 days after payday", "+12.5%", "10.4 – 14.7", "0.000"],
  ["Holiday (day off)", "+10.3%", "5.6 – 15.1", "0.000"], ["21–24 December", "+37.1%", "25.5 – 49.8", "0.000"], ["Earthquake 17–22 Apr 2016", "+97.7%", "79.8 – 117.4", "0.000"], ["Trend", "+10.1% / year", "9.2 – 10.9", "0.000"]];
table(s, [[cell("Effect", hdr), cell("% effect", hdr), cell("95% CI (HAC)", hdr), cell("p-value", hdr)], ...eff.map((r) => r.map((v, j) => cell(v, j === 1 ? { bold: true } : {})))],
  { x: 0.6, y: 1.2, w: 7.4, colW: [3.0, 1.6, 1.8, 1.0] });
addBullets(s, ["OLS |of log sales on the calendar, HAC (Newey–West) standard errors; R² = 0.79",
  "Salary timing: |no effect on the payday itself, +12.5% in the three days after",
  "Caution: |after-payday pools days 1–3 and 16–18, so it does not prove a salary mechanism",
  "Earthquake |rests on 6 dates — a rough estimate",
  "All effects |are conditional associations"], { x: 8.3, y: 1.2, w: 4.4, h: 5.2, fontSize: 14 });
takeaway(s, "The week, the days after payday, December and events carry the calendar.");
s.addNotes("Effect = exp(coefficient) − 1. HAC standard errors correct for autocorrelated residuals (Durbin–Watson 1.2). Other months are not significantly different from January. Full table: appendix.");

fig("The calendar fits most of the movement; the residual still has memory", "model/store3_GROCERY_I_4_fit_residuals.png",
  ["Top: |log sales and the calendar fit μ_t (red line: earthquake)",
   "Bottom: |the residual x_t — what the calendar does not explain",
   "Durbin–Watson 1.2: |positive autocorrelation in x_t → model it with AR terms"],
  null, "The residual x_t = y_t − μ_t is the input to the lag-order choice on the next slide.");

fig("ACF/PACF and BIC choose three AR lags", "model/store3_GROCERY_I_5_residual_acf_pacf.png",
  ["PACF: |0.41 (lag 1), 0.00, 0.11, then inside the band → AR pattern",
   "ACF: |decays gradually (0.41, 0.17, 0.17, 0.12, …)",
   "Information criteria (p = 0…21): |BIC → p = 3, AIC → p = 4; we take BIC (stricter penalty)",
   "Lag 7: |PACF 0.02 — the weekday dummies already absorb the week, no seasonal AR term"],
  "AR(3) on the surprises: chosen by BIC, confirmed by the PACF.", "AR(p): PACF cuts off after lag p, ACF decays. MA(q): the reverse. AIC = ln σ² + 2k/n, BIC = ln σ² + ln(n)·k/n with n = 1,522; BIC is consistent, AIC tends to more lags. AIC/BIC table in the appendix.");

s = content(); s.addText("The joint model: a surprise fades within a few days", { placeholder: "title" });
table(s, [[cell("Coefficient", hdr), cell("Estimate", hdr), cell("Std. error", hdr), cell("p-value", hdr)],
  [cell("φ1 (yesterday)"), cell("0.423", { bold: true }), cell("0.020"), cell("0.000")], [cell("φ2"), cell("−0.035"), cell("0.025"), cell("0.162")],
  [cell("φ3"), cell("0.117", { bold: true }), cell("0.025"), cell("0.000")], [cell("σ² (error variance)"), cell("0.0127"), cell(""), cell("")]],
  { x: 0.6, y: 1.3, w: 6.5, colW: [2.6, 1.3, 1.3, 1.3] });
addBullets(s, ["Estimated jointly |with the calendar by maximum likelihood (SARIMAX); missing days via the Kalman filter",
  "About 42% |of today's surprise carries into tomorrow",
  "Sum of φ = 0.51: |far from 1, so shocks die out — consistent with no unit root",
  "Calendar effects |stay close to the OLS values"], { x: 7.4, y: 1.3, w: 5.3, h: 4.8, fontSize: 14 });
takeaway(s, "Short-run memory, no permanent shocks.");
s.addNotes("SARIMAX(3,0,0) with 24 calendar regressors, train 2013-01-02 to 2017-07-18. Example: holiday effect in the joint model 0.136 (log points), after-payday 0.099, earthquake 0.607.");

fig("Residual checks: variance fixed, tails fat, a little memory left", "model/store3_GROCERY_I_7_residual_diagnostics.png",
  ["Ljung–Box p: |0.37 (lag 7), 0.003 (14), 0.004 (28) — some week-to-week dependence left",
   "Jarque–Bera p ≈ 0, |kurtosis 5.6: fat tails — extreme low days more often than normal",
   "Heteroskedasticity H = 1.06, |p 0.46: constant variance — logs worked",
   "Consequence: |normal prediction intervals will be too narrow"],
  "Adequate for the mean, too optimistic about uncertainty.", "Four panels: standardised residuals over time (red: earthquake), histogram vs normal, Q-Q plot (left tail below the line), correlogram.");

// ============================================================== PART D
sec("D · Forecast and limits");
s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
s.addText("D · 28-day forecast and its limits", { placeholder: "title" });
s.addText("An honest comparison with a naive benchmark", { placeholder: "body" });
s.addNotes("The test window 2017-07-19 to 2017-08-15 had already been looked at with an earlier model, so it is a retrospective check, not a clean test.");

fig("28-day check: the model does not beat seasonal naive", "model/store3_GROCERY_I_8_test_forecast.png",
  ["Model: |WAPE 14.0%, bias +11.9% (over-forecasts)",
   "Seasonal naive (last week repeated): |WAPE 11.2%, bias +1.9%",
   "80% interval |covers 19 of 28 days (68%) — too narrow (fat tails)",
   "Over-forecast is largest on weekends |(about +24% Sat, +23% Sun); trend extrapolation is a plausible part, not a proven sole cause"],
  "An honest baseline that loses — and tells us what to fix.", "WAPE = Σ|forecast − actual| / Σ actual; bias = Σ(forecast − actual) / Σ actual. Test mean 7,883/day vs model 8,818 and last 28 train days 8,487. Retrospective check on an already-seen window.");

fig("Long horizon: the forecast returns to its calendar path", "model/store3_GROCERY_I_9_forecast_90d.png",
  ["d = 0: |a surprise decays like φ^h, so after about a week the forecast sits on the calendar path μ_t",
   "80% band ratio: |1.34 (day 1) → 1.38 (day 7) → 1.38 (day 28) → 1.38 (day 90) — stops widening",
   "With d = 1 |the band would keep widening, roughly with √h",
   "Risk: |the path carries the straight-line trend forever — a consequence of the assumed specification"],
  "Mean reversion — to a moving mean that keeps growing.", "Refit on all data to 2017-08-15, forecast 2017-08-16 to 2017-11-13. Red dashed line = exp(μ_t).");

s = content(); s.addText("What we would change next", { placeholder: "title" });
[["Trend", "Replace the single straight line: shorter estimation window, a slope change, or d = 1 as an alternative"],
 ["Selection", "Choose between them on a validation window strictly before 19 July 2017, then report the test once"],
 ["Uncertainty", "Calibrate intervals for fat tails (empirical residual quantiles or a t-distribution)"],
 ["Calendar", "Split the pooled after-payday dummy into month-start and mid-month; test holidays individually"]].forEach(([a, b], i) => {
  const y = 1.35 + i * 1.25;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 12.1, h: 1.05, fill: { color: H.lt2 }, line: { color: H.lt2 }, rectRadius: 0.08, objectName: "next " + a });
  s.addText([{ text: a + "  ", options: { bold: true, color: C.text2, fontSize: 17 } }, { text: b, options: { fontSize: 15, color: C.text1 } }],
    { isTextBox: true, x: 0.8, y, w: 11.7, h: 1.05, valign: "middle" });
});
s.addNotes("These follow directly from the evidence: KPSS rejection and the over-forecast point at the trend; Jarque–Bera and 68% coverage point at the intervals; the day-of-month profile points at splitting the salary dummy.");

// ============================================================== CLOSING
sec("Closing");
s = content(); s.addText("What we learned", { placeholder: "title" });
addBullets(s, ["Data: |chain totals mix demand with recording changes and store entries — forecast store × family series",
  "Zeros: |classify them (not recorded, store inactive, never sold) before treating any as zero demand",
  "Calendar: |the week dominates (Sunday +40%), spending rises after payday (+12.5%), December +24%, the earthquake doubled sales for six days",
  "Econometrics: |logs stabilise the variance; no unit root, but the straight-line trend is the weak point",
  "Forecast: |the textbook baseline loses to seasonal naive (14.0% vs 11.2% WAPE) — the trend and interval calibration are the next steps"],
  { x: 0.6, y: 1.3, w: 12.1, h: 5.0, fontSize: 16 });
s.addNotes("One sentence per part of the deck.");

s = content(); s.addText("What the forecast error means for the business", { placeholder: "title" });
addBullets(s, ["WAPE 14%: |on average the forecast misses by 14% of the volume sold",
  "Positive bias (+12%): |over-ordering → waste of perishables, tied-up working capital",
  "Negative bias: |stock-outs → lost sales and unhappy customers",
  "Intervals too narrow: |safety stock set from them would be too low",
  "Errors on staples dominate: |GROCERY I, BEVERAGES and PRODUCE are two thirds of volume"],
  { x: 0.6, y: 1.3, w: 12.1, h: 5.0, fontSize: 16 });
s.addNotes("Costs are not estimated here; the asymmetry between waste and stock-outs would set the target quantile in practice.");

s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
s.addText("Questions", { placeholder: "title" });
s.addText("Code, figures and explanations: see README.md in the repository", { placeholder: "body" });

// ============================================================== APPENDIX
sec("Appendix");
s = content(); s.addText("Appendix A: files and row keys", { placeholder: "title" });
table(s, [[cell("File", hdr), cell("One row is", hdr), cell("Key", hdr), cell("Measures", hdr), cell("Rows", hdr)],
  ...[["train.csv", "store × family × day", "date, store_nbr, family", "sales (recorded quantity), onpromotion", "3,000,888"],
    ["test.csv", "store × family × day", "date, store_nbr, family", "onpromotion only; 2017-08-16 to 08-31", "28,512"],
    ["stores.csv", "store", "store_nbr", "city, state, type A–E, cluster", "54"],
    ["transactions.csv", "store × day", "date, store_nbr", "receipts in the whole store", "83,488"],
    ["oil.csv", "trading day", "date", "WTI crude price, USD", "1,218"],
    ["holidays_events.csv", "event × place", "date, locale_name", "type, locale, transferred", "350"]].map((r) => r.map((v) => cell(v)))],
  { x: 0.6, y: 1.3, w: 12.1, colW: [2.3, 2.1, 2.4, 4.2, 1.1] });

s = content(); s.addText("Appendix B: zero patterns and preprocessing", { placeholder: "title" });
table(s, [[cell("Zero pattern (first match)", hdr), cell("Rows", hdr), cell("% of train", hdr)],
  ...[["family zero in every trading store", "332,503", "11.1"], ["family zero while store trades", "283,671", "9.5"], ["before store's first sale", "222,057", "7.4"],
    ["series never sells", "81,066", "2.7"], ["store-wide zero day", "19,833", "0.7"], ["positive sales", "2,061,758", "68.7"]].map((r) => r.map((v) => cell(v)))],
  { x: 0.6, y: 1.3, w: 6.2, colW: [3.6, 1.4, 1.2] });
addBullets(s, ["Panel complete |except 25 Dec; 1,782 rows per observed day",
  "Holidays |by location; transferred dates dropped",
  "Oil |carried forward, history only",
  "Transactions |counted once per store-day",
  "Gross error rule: |> 50× the series' local median (one value: Store 39 MEATS, 2016-10-07)",
  "25 Dec and 1 Jan |= demand not observed"], { x: 7.1, y: 1.3, w: 5.6, h: 5.0, fontSize: 13 });

s = content(); s.addText("Appendix C: lag order by AIC and BIC (p = 0…21, n = 1,522)", { placeholder: "title" });
const ic = [[0, -4.2713, -4.2713], [1, -4.4198, -4.4163], [2, -4.4185, -4.4115], [3, -4.4292, -4.4187], [4, -4.4295, -4.4155], [5, -4.4282, -4.4107], [6, -4.4270, -4.4060], [7, -4.4261, -4.4016], [8, -4.4249, -4.3969], [14, -4.4267, -4.3777], [21, -4.4223, -4.3487]];
table(s, [[cell("p", hdr), cell("AIC", hdr), cell("BIC", hdr)], ...ic.map(([p, a, b]) => [cell(p), cell(a.toFixed(4), p === 4 ? { bold: true } : {}), cell(b.toFixed(4), p === 3 ? { bold: true } : {})])],
  { x: 0.6, y: 1.3, w: 5.0, colW: [1.0, 2.0, 2.0] });
addBullets(s, ["Lower is better; |bold = minimum",
  "Choice: |AIC → p = 4, BIC → p = 3",
  "BIC penalty |ln(1,522) = 7.3 per parameter vs 2 for AIC",
  "Full table |in figures/model/store3_GROCERY_I_output.txt"], { x: 6.0, y: 1.3, w: 6.7, h: 4.0 });

fig("Appendix D: store size by type", "eda/03_store_size.png",
  ["Type A: |9 stores, 30,686/day on average", "Type D: |18 stores, 15,096/day", "Type C: |15 stores, 8,299/day", "Largest / smallest store: |9.9×"],
  null, "Mean daily sales per store over the last 12 months, coloured by store type.");

(async () => {
  const out = path.join(ROOT, "presentation", "02_case_study.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("written", out);
})();
