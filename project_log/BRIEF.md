# Store sales case study — Collaboration Brief (for any AI agent)

Read this whole file before touching anything. Then read `STORY.md` (the narrative so far), `COLLABORATION.md`, `PLAN.md`, and `LOG.md` (newest entry first).

## 1. What this is
A time-series forecasting case study on the Kaggle "Store Sales – Time Series Forecasting"
(an Ecuadorian grocery chain) dataset. Owner: Vivek ("Vive"), quantitative researcher /
econometrician. It will be sent to a reviewer at Freshflow (demand forecasting).

**Goal: a coherent story from data to forecast that shows econometric rigour and
step-by-step reasoning — NOT leaderboard accuracy, and NOT finishing every series.**

## 2. Principles (not a method)
- Understand the data in depth before choosing any model. The method is decided step by
  step from what the data shows, and each decision is recorded in `LOG.md` with its evidence.
  Nothing here prescribes a model class or order of work.
- Econometric depth and practical data analysis are the point; explain *why* each choice fits.
- Be technically honest. If the owner (or another agent) states something wrong, say so
  and explain why. Do not just agree.
- Build only what the data shows. If something does not hold up, say so; don't pad.
- Every reported number must be defensible: an estimate from a stated model, with uncertainty and a test
  where relevant. No ad hoc ratios as evidence.
- Present as a flow: one question per step, at most one figure and one small table per step. The owner
  should never have to wade through output that the step's conclusion does not use.

## 3. Data (`data/`, git-ignored, never commit it)
train.csv (3,000,888 rows; date × store_nbr × family; sales, onpromotion; 2013-01-01..2017-08-15),
test.csv (28,512 rows; 2017-08-16..2017-08-31), stores.csv (54), oil.csv (1,218),
holidays_events.csv (350), transactions.csv (83,488; train period only, NOT available for test),
sample_submission.csv. 54 stores × 33 families = 1,782 series.
**The Freshflow brief** (see ../docs/00_overview.md): EDA with a short presentation; forecast demand for the
next 4 weeks (28 days); assess model quality and its business meaning. Business metrics: WAPE and bias;
RMSLE (Kaggle, 16-day test) is secondary.
Never modify files in `data/`. Derived data goes to `outputs/`.

## 4. Code conventions (strict)
- Plain Python scripts, numbered: `01_data_audit.py`, `02_...py`.
- Straight-line code in `#%%` cells (Spyder style) that runs top to bottom.
  No argparse, no classes, no helper modules. A function only if logic repeats 3+ times
  or a test targets it.
- Each cell starts with a short comment: what it does and why.
- Paths relative to the repository root.
- Smallest thing that answers the question. No unrequested complexity.
- The owner must be able to read every line. Ask before writing large amounts of code.
- Owner runs code in his conda env `versuni` (macOS). Agents may run code in their own
  environment to verify; state which env and package versions produced any number you report.

## 5. Working with other agents
Read `COLLABORATION.md` (roles, commit format, review rules, how disagreements are settled).

## 6. Plan and status
`PLAN.md` holds the working plan, decisions and open questions. `LOG.md` holds the step-by-step record.
