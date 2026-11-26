// Builds presentation/01_data_eda.pptx — Part 1 (EDA) of the store sales case study.
// Figures come from 12_figures_eda.py; every number below is printed by 12_figures_eda.py
// or recorded in LOG.md (01_data_audit cells 1-5, 08_eda_unit_root, 09_calendar_regression).
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const THEME = {
  name: "Store sales EDA",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2A1F", lt1: "FFFFFF", dk2: "2C5F2D", lt2: "EEF3E8",
    accent1: "2C5F2D", accent2: "97BC62", accent3: "B85042", accent4: "50808E",
    accent5: "D9A441", accent6: "6B6B6B", hlink: "2C5F2D", folHlink: "50808E",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "Store sales — Part 1: the data";
pres.author = "Vivek Bhargava";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.3, w: 11.7, h: 1.5, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.2, fontSize: 18, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
  ],
});

const T = (slide, text) => slide.addText(text, { placeholder: "title" });
const body = (slide, items, o) =>
  slide.addText(
    items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    Object.assign({ isTextBox: true, fontSize: 16, color: C.text1, paraSpaceAfter: 8, valign: "top" }, o)
  );
const takeaway = (slide, text, o) =>
  slide.addText(text, Object.assign({ isTextBox: true, x: 0.6, y: 6.3, w: 12.1, h: 0.6, fontSize: 16, italic: true, color: C.text2, margin: 0 }, o));
const hdr = { bold: true, color: C.background1, fill: { color: HEX.dk2 }, fontSize: 13 };
const cell = (t, o) => ({ text: String(t), options: Object.assign({ fontSize: 13, color: C.text1 }, o) });
const table = (slide, rows, o) =>
  slide.addTable(rows, Object.assign({ border: { type: "solid", pt: 0.5, color: "C8D3C0" }, fill: { color: HEX.lt1 }, valign: "middle", margin: 0.06 }, o));

// ---------------------------------------------------------------- Scope
pres.addSection({ title: "Scope" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Scope" });
s.addText("Store sales: understanding the data", { placeholder: "title" });
s.addText("Part 1 of 2 · Exploratory analysis · Freshflow demand-forecasting case study", { placeholder: "body" });
s.addNotes("Part 1 explains what the data is, row by row, before any test or model. Part 2 (separate deck) covers the econometrics and the 28-day forecast.\n\nScripts: 01_data_audit.py, 02_build_panel.py, 08_eda_unit_root.py; figures and small tables from 12_figures_eda.py.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Scope" });
T(s, "Three different targets — and what each is for");
body(s, [
  "Brief: explore the data, forecast demand for the next 4 weeks (28 days), and judge forecast quality in business terms",
  "Kaggle's own test is a different exercise: 16 days, one prediction per store × family row",
], { x: 0.6, y: 1.35, w: 12.1, h: 1.1 });
table(s, [
  [cell("Target", hdr), cell("Size", hdr), cell("Used for", hdr), cell("Limit", hdr)],
  [cell("Kaggle test rows"), cell("16 days × 54 stores × 33 families = 28,512 rows"), cell("Submission format; context only"), cell("Not our main evaluation")],
  [cell("GROCERY I and MEATS, 40 fixed stores"), cell("2 aggregate daily series"), cell("Learning the data's structure; showing the econometric method"), cell("Not a Kaggle target; 40-store subset, not the chain")],
  [cell("Store 3, GROCERY I"), cell("1 store × family series"), cell("28-day evaluation on a real row-level target"), cell("One series only")],
], { x: 0.6, y: 2.65, w: 12.1, colW: [3.0, 3.4, 3.4, 2.3] });
takeaway(s, "The aggregates teach and test the method; a real store–family series carries the forecast evaluation.");
s.addNotes(
  "WHAT THIS SLIDE SAYS: we are careful about what exactly is being forecast.\n\n" +
  "Kaggle test.csv has 28,512 rows = 16 dates (2017-08-16 to 2017-08-31) × 54 stores × 33 product families. A Kaggle submission needs one number per row.\n\n" +
  "The Freshflow brief asks for a 4-week (28-day) forecast and an assessment of its quality. That is the business exercise and the main evaluation here.\n\n" +
  "Our GROCERY I and MEATS series are sums over a fixed set of 40 stores. They are cleaner than single store-family series and make trend, seasonality and unit-root questions visible. But they are a different target: you cannot submit them to Kaggle, and because the 40 stores are chosen for stable history they do not describe the whole chain.\n\n" +
  "Store 3 GROCERY I is an actual store × family series. It carries the 28-day evaluation on a real target (Part 2).\n\n" +
  "CANNOT INFER: aggregate accuracy does not tell us how well we forecast each of the 1,782 store-family series.");

// ---------------------------------------------------------------- The data
pres.addSection({ title: "The data" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "The data" });
T(s, "Seven files, each with its own row key");
table(s, [
  [cell("File", hdr), cell("One row is", hdr), cell("Key", hdr), cell("What the numbers measure", hdr), cell("Rows", hdr)],
  [cell("train.csv"), cell("store × family × day"), cell("date, store_nbr, family"), cell("sales: recorded sales quantity · onpromotion: items in the family on promotion"), cell("3,000,888")],
  [cell("test.csv"), cell("store × family × day"), cell("date, store_nbr, family"), cell("onpromotion only (no sales); 2017-08-16 to 08-31"), cell("28,512")],
  [cell("stores.csv"), cell("store"), cell("store_nbr"), cell("city, state, type (A–E), cluster"), cell("54")],
  [cell("transactions.csv"), cell("store × day"), cell("date, store_nbr"), cell("count of transactions in the whole store that day"), cell("83,488")],
  [cell("oil.csv"), cell("oil trading day"), cell("date"), cell("WTI crude price (USD); no weekends"), cell("1,218")],
  [cell("holidays_events.csv"), cell("event × place"), cell("date, locale_name"), cell("type, national/regional/local, transferred flag"), cell("350")],
  [cell("sample_submission.csv"), cell("test row"), cell("id"), cell("format of a Kaggle submission"), cell("28,512")],
], { x: 0.6, y: 1.4, w: 12.1, colW: [2.3, 2.0, 2.3, 4.5, 1.0] });
takeaway(s, "Different files live at different grains — joining them changes what a row means.");
s.addNotes(
  "WHAT THIS SLIDE SAYS: before any analysis, know what one row of each file is.\n\n" +
  "train.csv: one row per date × store × product family; 54 stores × 33 families = 1,782 series, from 2013-01-01 to 2017-08-15. 'sales' is the recorded sales quantity for that family in that store on that day. Kaggle does not state the unit; it is not money (no prices are given). 'onpromotion' is the number of items in that family that were on promotion.\n\n" +
  "transactions.csv is per store and day — not per family. holidays_events.csv describes dates and places; it is metadata, not a record of what happened in a store. oil.csv has prices on trading days only.\n\n" +
  "Source: 01_data_audit.py Cell 1; row counts from the raw files.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "The data" });
T(s, "Reading one store-day: Store 1 on 2 January 2013");
const stat = (x, num, label, unit) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.45, w: 2.85, h: 1.75, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, rectRadius: 0.1, objectName: "stat card " + label });
  s.addText(num, { isTextBox: true, x, y: 1.55, w: 2.85, h: 0.85, fontSize: 34, bold: true, color: C.text2, align: "center", fontFace: THEME.headFontFace });
  s.addText([{ text: label, options: { bold: true, breakLine: true } }, { text: unit }], { isTextBox: true, x, y: 2.4, w: 2.85, h: 0.75, fontSize: 13, color: C.text1, align: "center" });
};
stat(0.6, "2,652.000", "GROCERY I", "train.csv · sales");
stat(3.7, "369.101", "MEATS", "train.csv · sales");
stat(6.8, "470.652", "BREAD/BAKERY", "train.csv · sales");
stat(9.9, "2,111", "Transactions", "transactions.csv · whole store");
body(s, [
  "Sales is a recorded quantity, not money. 15.4% of all rows have decimals — mostly MEATS, POULTRY, DELI, PRODUCE: goods sold by weight",
  "Transactions are counted for the whole store-day, not per family, and not necessarily unique customers",
  "After joining, the same 2,111 appears on all 33 family rows of that store-day — count it once per store-day",
  "13 of the store's 33 families sold nothing that day. Summing families gives a mixed-unit total: useful to spot store-wide zero days, not as revenue",
], { x: 0.6, y: 3.5, w: 12.1, h: 2.7, fontSize: 15 });
s.addNotes(
  "WORKED EXAMPLE (raw files, 12_figures_eda.py Cell 2):\n" +
  "train.csv, date 2013-01-02, store_nbr 1: GROCERY I sales = 2,652.000; MEATS = 369.101; BREAD/BAKERY = 470.652; onpromotion = 0 for all three. 13 of the 33 family rows that day are 0.\n" +
  "transactions.csv, same date and store: transactions = 2,111.\n\n" +
  "UNITS: sales is a recorded quantity. Kaggle does not specify units; 15.4% of train rows are non-integer and they concentrate in MEATS, POULTRY, DELI and PRODUCE, consistent with weighed goods (e.g. kg). So 369.101 MEATS is not 369 items and not money.\n\n" +
  "TRANSACTIONS: one number per store-day. It is not attributable to a family and need not equal the number of customers. When transactions are joined onto train (date × store × family), the 2,111 is copied to all 33 rows; summing it over rows would count it 33 times.\n\n" +
  "STORE TOTAL: in 02_build_panel.py we sum all family sales per store-day only to detect days on which a store recorded nothing at all. Because it adds kilograms of meat to units of groceries, it is not a revenue or volume measure.\n\n" +
  "CANNOT INFER: basket size per customer, or which family a transaction belonged to.");

// ---------------------------------------------------------------- Zeros & gaps
pres.addSection({ title: "Zeros and gaps" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Zeros and gaps" });
T(s, "The calendar is complete — except 25 December");
s.addImage({ path: "fig_eda_stores_selling.png", x: 0.6, y: 1.35, w: 8.1, h: 2.92, altText: "Daily count of stores with positive sales, 2013 to 2017" });
body(s, [
  "1,684 of 1,688 calendar days are present",
  "Every present day has exactly 1,782 rows: the panel is balanced",
  "25 Dec (2013–16): no rows at all — a missing date",
  "1 Jan: rows exist, but only 1–2 of 54 stores record sales — zeros, not missing",
], { x: 9.0, y: 1.35, w: 3.7, h: 4.6, fontSize: 15 });
takeaway(s, "A missing date has no rows; a zero is a value in a row that exists. They need different treatment.", { y: 4.6, w: 8.1, h: 0.9 });
s.addNotes(
  "WHAT THIS SLIDE SAYS: gaps and zeros are different things.\n\n" +
  "From 2013-01-01 to 2017-08-15 there are 1,688 calendar days; 1,684 appear in train.csv. The 4 absent dates are 25 December 2013, 2014, 2015 and 2016: no row exists for any store or family. Every date that is present has exactly 1,782 rows (54 × 33) and no duplicate keys. (01_data_audit.py Cell 1.)\n\n" +
  "1 January is different: its rows exist, but in each year only 1 or 2 of the 54 stores record any sales. So the data shows 1 January as zeros. (12_figures_eda.py Cell 4.)\n\n" +
  "THE CHART: for each day, how many of the 54 stores have positive total sales. It rises in steps as later stores start selling, drops to near zero every 1 January, and shows a few stores with long runs of zero days.\n\n" +
  "CANNOT INFER: that stores were closed. The data shows absence of recorded sales; the holiday file does not say stores closed. In the modelling, both 25 Dec and 1 Jan are treated as days on which demand was not observed.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Zeros and gaps" });
T(s, "31% of rows are zero — for at least five different reasons");
s.addChart(pres.charts.BAR, [{
  name: "share of all train rows (%)",
  labels: ["family zero in every trading store", "family zero, store trading", "before store's first sale", "series never sells", "store-wide zero day"],
  values: [11.1, 9.5, 7.4, 2.7, 0.7],
}], {
  x: 0.6, y: 1.35, w: 7.4, h: 4.7, barDir: "bar", catAxisOrientation: "maxMin",
  chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"",
  dataLabelFontSize: 12, dataLabelColor: HEX.dk1, catAxisLabelFontSize: 12, catAxisLabelColor: HEX.dk1,
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
  showTitle: true, title: "Zero rows by pattern, % of 3,000,888 train rows", titleFontSize: 13, titleColor: HEX.dk1,
  catAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
});
body(s, [
  "Family zero in every trading store: a whole family has no sales anywhere that day — mostly non-food families before mid-2015",
  "Family zero, store trading: the store sells other things, this family nothing",
  "Before first sale: the store has not recorded any sale yet (8 stores start late)",
  "Never sells: 53 store–family series are zero throughout",
  "Store-wide zero: the store records nothing on a day after it started",
], { x: 8.3, y: 1.35, w: 4.4, h: 4.8, fontSize: 14 });
takeaway(s, "These are observable patterns, not verified causes: closure, stock-out and no demand all look the same.");
s.addNotes(
  "WHAT THIS SLIDE SAYS: a zero can mean many things, so we classify zeros by what is observable.\n\n" +
  "Of 3,000,888 train rows, 68.7% have positive sales and 31.3% are zero. Each zero row is put in the first matching category (12_figures_eda.py Cell 3):\n" +
  "1. Before the store's first positive sale: 222,057 rows (7.4%). Eight stores first record sales after January 2013 (store 52 only in April 2017).\n" +
  "2. Store-wide zero day after the first sale: 19,833 rows (0.7%) — mostly 1 January, plus six stores with long runs of zero days.\n" +
  "3. Series never sells: 81,066 rows (2.7%) — 53 store-family series, e.g. BOOKS in 28 stores, BABY CARE in 12.\n" +
  "4. Family zero in every trading store that day: 332,503 rows (11.1%). Example: CELEBRATION, HOME CARE, MAGAZINES, PET SUPPLIES are zero in all stores for all of 2013. Plausibly not yet recorded, but the data cannot prove that.\n" +
  "5. Family zero while the store trades and the family sells elsewhere: 283,671 rows (9.5%) — the closest to 'zero demand', but could still be a stock-out.\n\n" +
  "Sources: 01_data_audit.py Cells 2–3; 12_figures_eda.py Cell 3. The categories use sales-based proxies (first positive sale, store-wide zero day); they are not verified openings or closures.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Zeros and gaps" });
T(s, "How you count zeros changes the answer");
table(s, [
  [cell("Share of zero days in a series", hdr), cell("Counted on all days after store's first sale", hdr), cell("Counted only on days the store traded", hdr)],
  [cell("none"), cell("25"), cell("678", { bold: true })],
  [cell("0–10%"), cell("899"), cell("256")],
  [cell("10–50%"), cell("553"), cell("545")],
  [cell("50–99.9%"), cell("252"), cell("250")],
  [cell("100% (never sells)"), cell("53"), cell("53")],
  [cell("Total series", { bold: true }), cell("1,782", { bold: true }), cell("1,782", { bold: true })],
], { x: 0.6, y: 1.4, w: 7.6, colW: [2.6, 2.5, 2.5] });
body(s, [
  "Same data, different denominator",
  "Most 'almost clean' series were zero only on store-wide zero days such as 1 January",
  "Counted on trading days, 678 of 1,782 series never miss a day",
], { x: 8.6, y: 1.4, w: 4.1, h: 3.8, fontSize: 16 });
takeaway(s, "Define the denominator before quoting a zero share.");
s.addNotes(
  "WHAT THIS SLIDE SAYS: the share of zero days per series depends on which days you count.\n\n" +
  "Column 1: each series' zero share over all days from the store's first positive sale onwards (01_data_audit.py Cell 2). Only 25 series have no zero at all.\n" +
  "Column 2: the same, but counting only store-days on which the store recorded positive total sales (01_data_audit.py Cell 3). Now 678 series have no zero.\n\n" +
  "Why: 1 January (and a few store-wide zero runs) puts a zero into every family of that store. Under column 1 those zeros are counted as if the family failed to sell; under column 2 they are excluded because the store itself recorded nothing.\n\n" +
  "WORKED EXAMPLE: a series zero only on the five 1 January dates has 5 zeros in about 1,680 days = 0.3% → '0–10%' in column 1, but 'none' in column 2.\n\n" +
  "CANNOT INFER: that the remaining zeros are true zero demand (stock-outs look identical).");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Zeros and gaps" });
T(s, "Store openings inflate chain totals — so we fix the store set");
s.addChart(pres.charts.BAR, [
  { name: "all 54 stores", labels: ["2013", "2014", "2015", "2016", "2017"], values: [160275, 180403, 209419, 235854, 251722] },
  { name: "40 fixed stores", labels: ["2013", "2014", "2015", "2016", "2017"], values: [145077, 163524, 178446, 194293, 204292] },
], {
  x: 0.6, y: 1.35, w: 7.4, h: 4.7, barDir: "col", barGrouping: "clustered",
  chartColors: [HEX.accent2, HEX.accent1], showLegend: true, legendPos: "b", legendFontSize: 12, legendColor: HEX.dk1,
  valAxisLabelFormatCode: "#,##0", valAxisLabelFontSize: 11, catAxisLabelFontSize: 12,
  valAxisLabelColor: HEX.dk1, catAxisLabelColor: HEX.dk1, valGridLine: { color: "D9E2D0", size: 0.5 }, catGridLine: { style: "none" },
  showTitle: true, title: "GROCERY I, mean daily sales per year (2017: Jan–Aug)", titleFontSize: 13, titleColor: HEX.dk1,
  showValue: false, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
});
body(s, [
  "GROCERY I 2013→2017: +57% over all stores, +41% over the 40 stores selling since Jan 2013",
  "MEATS: +13% vs +4%",
  "40 fixed stores = first sale by 31 Jan 2013, no long store-wide zero runs",
  "One gross error removed: Store 39 MEATS on 2016-10-07 = 89,576 against a usual ~137",
], { x: 8.3, y: 1.35, w: 4.4, h: 4.8, fontSize: 15 });
takeaway(s, "Growth in a chain total mixes demand with new stores; a fixed store set keeps the comparison like-for-like.");
s.addNotes(
  "WHAT THIS SLIDE SAYS: when stores join the data, chain totals jump for reasons unrelated to demand.\n\n" +
  "Eight stores record their first sale after January 2013. Their share of GROCERY I sales rises from about 1% (2013) to 12% (2017). Mean daily GROCERY I sales across all stores grow 160,275 → 251,722 (+57%); across the 40 stores present throughout, 145,077 → 204,292 (+41%). MEATS: +13% vs +4%. (12_figures_eda.py Cell 5; raw sales.)\n\n" +
  "THE 40 FIXED STORES (01_data_audit.py Cell 5): first positive sale by 2013-01-31, and not one of the six stores with more than 10 store-wide zero days (stores 12, 14, 18, 24, 25, 30).\n\n" +
  "OUTLIER RULE (01_data_audit.py Cell 4–5): a value above 50 × the median of the same series over the surrounding 29 days is treated as a recording error and replaced by that median. Only one day in the two aggregates changes: Store 39 MEATS on 2016-10-07 (89,576 vs neighbouring days of 120–280). A 10× rule was rejected because it also removed real Friday promotion peaks and post-earthquake buying.\n\n" +
  "CANNOT INFER: chain-wide growth from the 40 stores — they are chosen for stable history.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Zeros and gaps" });
T(s, "Context files: what they can and cannot tell us");
const card = (x, y, head, lines) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.9, h: 2.25, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, rectRadius: 0.08, objectName: "card " + head });
  s.addText([{ text: head, options: { bold: true, fontSize: 17, color: C.text2, breakLine: true } },
    ...lines.map((t, i) => ({ text: t, options: { bullet: true, fontSize: 14, color: C.text1, breakLine: i < lines.length - 1 } }))],
    { isTextBox: true, x: x + 0.15, y: y + 0.1, w: 5.6, h: 2.05, valign: "top", paraSpaceAfter: 4 });
};
card(0.6, 1.35, "Holidays", ["Date and location metadata (national → all stores, regional → state, local → city)", "Moved holidays: the 'transferred' date is dropped, the 'Transfer' row is the real day", "Does not prove a store was closed"]);
card(6.8, 1.35, "Oil price", ["Trading days only; carried forward over weekends", "Ecuador is oil-dependent: plausible macro context", "Test-period prices are realised, not known at the forecast date"]);
card(0.6, 3.85, "Transactions", ["Store-day count — not by family, not customers", "Train period only: unavailable for any forecast"]);
card(6.8, 3.85, "Promotions", ["Items on promotion per row; known in test.csv", "Zero throughout 2013 — likely not yet recorded", "Strongly concentrated on Fridays for MEATS"]);
takeaway(s, "For a 28-day forecast only calendar information is safely known in advance.");
s.addNotes(
  "WHAT THIS SLIDE SAYS: every extra file has a reach and a limit.\n\n" +
  "HOLIDAYS (02_build_panel.py Cell 4): 350 rows; types Holiday 221, Event 56, Additional 51, Transfer 12, Bridge 5, Work Day 5. A holiday with transferred=True was officially moved; nothing happens on that date, so it is dropped and the matching 'Transfer' row marks the observed day. Holiday, Transfer and Bridge count as days off. National holidays apply to all stores, regional ones to stores in that state, local ones to stores in that city. The file says nothing about whether a given store opened.\n\n" +
  "OIL (02_build_panel.py Cell 3): oil.csv runs to 2017-08-31, so it contains prices for the test period that were not known on 15 August 2017. Using them would leak the future.\n\n" +
  "TRANSACTIONS: available only for the training period, so a forecast cannot use them.\n\n" +
  "PROMOTIONS: onpromotion is 0 for every row in 2013, which points to it not being recorded then. In the 40 fixed stores, MEATS promoted items average 522 on Fridays in 2014 and 1,022 in 2017, against 44–146 on other days (09_calendar_regression.py Cell 4). Future promotions are only usable if the schedule is known at the forecast date.");

// ---------------------------------------------------------------- Patterns
pres.addSection({ title: "Patterns" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Patterns" });
T(s, "Two example series: trend, December peaks, a weekly rhythm");
s.addImage({ path: "fig_eda_series.png", x: 0.6, y: 1.3, w: 8.4, h: 3.86, altText: "Daily sales and 28-day mean of GROCERY I and MEATS, 40 fixed stores" });
body(s, [
  "GROCERY I rises steadily; MEATS is nearly flat",
  "Both peak every December; GROCERY I spikes after the April 2016 earthquake",
  "Day-to-day swings are larger when the level is higher — a reason to work in logs",
], { x: 9.3, y: 1.3, w: 3.4, h: 4.7, fontSize: 15 });
takeaway(s, "Visible structure: trend, annual peak, a one-off shock, and a strong week.", { y: 5.5 });
s.addNotes(
  "WHAT THE CHART SHOWS: grey = daily sales of the 40-store aggregate; black = 28-day moving average (four of each weekday, so the week averages out). Days on which demand was not observed (25 Dec, 1 Jan, seven dates where one of the 40 stores recorded nothing) are left out. (12_figures_eda.py Cell 6, data from 08_eda_unit_root.py Cell 1.)\n\n" +
  "READING: GROCERY I trends up (about +41% 2013→2017 in this store set); MEATS barely moves (+4%). Both have December peaks; GROCERY I almost doubles for a few days after the 16 April 2016 earthquake (relief buying).\n\n" +
  "SCALE: the correlation between the 28-day mean and the 28-day standard deviation is 0.68 for GROCERY I in levels but -0.08 after taking logs (08_eda_unit_root.py Cell 2). Variability grows with the level, so effects are proportional — the reason Part 2 models log sales.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Patterns" });
T(s, "GROCERY I's week is steady; MEATS' Friday keeps growing");
s.addImage({ path: "fig_eda_weekday_profiles.png", x: 0.6, y: 1.3, w: 8.4, h: 3.19, altText: "Weekday profile by year for GROCERY I and MEATS" });
table(s, [
  [cell("", hdr), cell("2013", hdr), cell("2015", hdr), cell("2017", hdr)],
  [cell("GROCERY I Thu"), cell("−22%"), cell("−21%"), cell("−22%")],
  [cell("GROCERY I Sun"), cell("+32%"), cell("+30%"), cell("+26%")],
  [cell("MEATS Fri"), cell("+11%"), cell("+26%"), cell("+37%")],
  [cell("MEATS promoted items, Fri"), cell("0"), cell("977"), cell("1,022")],
], { x: 9.3, y: 1.3, w: 3.4, colW: [1.6, 0.6, 0.6, 0.6], fontSize: 11 });
takeaway(s, "Is the weekly pattern fixed, or does it move — and how much of MEATS' Friday goes with promotions? Part 2 tests this.", { y: 5.0, h: 0.9 });
s.addNotes(
  "WHAT THE CHART SHOWS: for each year, the average log-sales deviation of each weekday from that year's average day, in % (approximately). 08_eda_unit_root.py Cell 2; plotted in 12_figures_eda.py Cell 6.\n\n" +
  "GROCERY I: almost the same shape every year — Thursday about 22% below an average day, weekends well above. Friday and Sunday drift a few points.\n" +
  "MEATS: Friday rises from +11% (2013) to +21%, +26%, +35%, +37% (2017).\n\n" +
  "PROMOTIONS: in the same 40 stores, promoted MEATS items average 0 on Fridays in 2013 (not recorded), 522 in 2014, 977 in 2015 and 1,022 in 2017, against 44–146 on other days (09_calendar_regression.py Cell 4).\n\n" +
  "CANNOT INFER from this chart: that promotions cause the Friday peak. Promotions may be scheduled on days stores already expect high demand. Part 2 quantifies the association inside a regression.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Patterns" });
T(s, "What the exploration hands to the modelling");
const step = (y, n, head, text) => {
  s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.6, h: 0.6, fill: { color: HEX.dk2 }, line: { color: HEX.dk2 }, objectName: "step " + n });
  s.addText(String(n), { isTextBox: true, x: 0.6, y, w: 0.6, h: 0.6, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0 });
  s.addText([{ text: head + "  ", options: { bold: true, color: C.text2 } }, { text }], { isTextBox: true, x: 1.4, y: y - 0.05, w: 11.3, h: 0.7, fontSize: 16, color: C.text1, valign: "middle" });
};
step(1.45, 1, "Target:", "sales on days the store set trades; 25 Dec, 1 Jan and partial days are unobserved, not zero");
step(2.35, 2, "Series:", "two 40-store aggregates to study structure; Store 3 GROCERY I as the real store–family target");
step(3.25, 3, "Scale:", "log sales — effects are proportional to the level");
step(4.15, 4, "Candidate calendar terms:", "weekday, month, start of month, national days off, Christmas run-up, earthquake");
step(5.05, 5, "Inputs left out of the forecast:", "oil, transactions and promotions — not known 28 days ahead");
s.addNotes(
  "This slide is the bridge to Part 2. Each item is a decision with its evidence on an earlier slide.\n\n" +
  "1. Target definition: slides 'calendar complete' and 'zeros'.\n2. Series: slide 'three targets' and 'store openings'.\n3. Logs: slide 'two example series' (rolling mean vs SD).\n4. Calendar terms are candidates; Part 2 keeps only those that earn their place in a regression with robust standard errors.\n5. Inputs not known at the forecast origin are excluded to avoid using future information.");

// ---------------------------------------------------------------- Appendix
pres.addSection({ title: "Appendix" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Appendix" });
T(s, "Appendix A: zero patterns in row counts");
table(s, [
  [cell("Pattern (first match wins)", hdr), cell("Rows", hdr), cell("% of train rows", hdr)],
  [cell("positive sales"), cell("2,061,758"), cell("68.7")],
  [cell("family zero in every trading store"), cell("332,503"), cell("11.1")],
  [cell("family zero, store trading"), cell("283,671"), cell("9.5")],
  [cell("before store's first sale"), cell("222,057"), cell("7.4")],
  [cell("series never sells"), cell("81,066"), cell("2.7")],
  [cell("store-wide zero day"), cell("19,833"), cell("0.7")],
  [cell("Total", { bold: true }), cell("3,000,888", { bold: true }), cell("100", { bold: true })],
], { x: 0.6, y: 1.4, w: 8.0, colW: [4.4, 1.8, 1.8] });
s.addNotes("Source: 12_figures_eda.py Cell 3, which writes presentation/eda_zero_types.csv. Order of checks: positive → before first sale → store-wide zero day → series never sells → family zero in every trading store → otherwise family zero while store trading.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Appendix" });
T(s, "Appendix B: definitions used in the audit");
table(s, [
  [cell("Term", hdr), cell("Definition", hdr), cell("Source", hdr)],
  [cell("first positive sale"), cell("First date with positive total sales across all families of a store (proxy for opening)"), cell("01 Cell 2")],
  [cell("store-wide zero day"), cell("Date after first positive sale on which the store's family sum is 0 (proxy for closure)"), cell("01 Cell 2")],
  [cell("trading store-day"), cell("Store-day with positive total sales"), cell("01 Cell 3")],
  [cell("fixed store set"), cell("40 stores: first sale by 2013-01-31 and at most 10 store-wide zero days"), cell("01 Cell 5")],
  [cell("partial dates"), cell("2015-07-07, 2016-03-22/23, 2016-11-14 to 17: one fixed store records nothing"), cell("08 Cell 1")],
  [cell("gross outlier"), cell("Value > 50 × the series' centred 29-day median; replaced by that median"), cell("01 Cell 4–5")],
], { x: 0.6, y: 1.4, w: 12.1, colW: [2.6, 7.9, 1.6] });
s.addNotes("01 = 01_data_audit.py, 08 = 08_eda_unit_root.py. All proxies are derived from sales; none is a verified store event.");

(async () => {
  await pres.writeFile({ fileName: "01_data_eda.pptx" });
  await applyTheme("01_data_eda.pptx", THEME);
  console.log("written");
})();
