# Data preparation and analysis workflows

This folder documents how the raw data is cleaned, merged and analysed.
Workflow 1 prepares the voting data that workflows 2 and 4 use.
Workflow 2 builds the Switzerland-wide data (one row per municipality).
Workflows 3–7 build and analyse the Zurich time series (one row per
municipality and year).

| # | Workflow | Script |
| --- | --- | --- |
| 1 | [Voting turnout data preparation](#1-voting-turnout-data-preparation) | `voting_turnout_cleaning.py` and three follow-up scripts |
| 2 | [Switzerland cross-section data](#2-switzerland-cross-section-data) | `SozFa_clean.ipynb`, `socio_add_gdenr.py`, `education_clean.py`, `income_clean.py`, `turnout_prepare.py` |
| 3 | [Zurich socioeconomic panel](#3-zurich-socioeconomic-panel) | `socioeconomic_factors_panel_cleaning.py` |
| 4 | [Zurich turnout per municipality and year](#4-zurich-turnout-per-municipality-and-year) | `ts_zh_turnout_cleaning.py` |
| 5 | [Zurich regression panel](#5-zurich-regression-panel) | `scripts/analysis/zh_merge_panel.py` |
| 6 | [Fixed effects regression](#6-fixed-effects-regression) | `scripts/analysis/zh_fixed_effects_regression.py` |
| 7 | [Regression tests and figures](#7-regression-tests-and-figures) | `scripts/analysis/zh_regression_tests.py` |

Scripts without a folder are in `scripts/cleaning_scripts/`.

## Requirements

- Python 3.10 or newer with the packages in `requirements.txt`.
- Scripts that use a `bash` command below: run them from the repository
  root.
- Scripts with `# %%` cells (workflow 2): they use relative paths
  (`../../`). Open them in VS Code and run them in an interactive window,
  or run them from `scripts/cleaning_scripts/`.

---

## 1. Voting turnout data preparation

Cleans the BFS voting turnout data, assigns BFS municipality codes
(`GDENR`) and links each voting proposal to its Swissvotes ID.

**Inputs**

| Input | Location |
| --- | --- |
| BFS voting turnout export (`.csv.zip`) | `data/raw_data/voting_turnout/` |
| BFS municipality register (`BFS_Gemeindeverzeichnis_2026-01-01.csv`) | `data/raw_data/geographic_reference/bfs_municipalities/` |
| Swissvotes dataset (`swissvotes.csv`) | `data/raw_data/voting_turnout/` |
| Reviewed Swissvotes matches (`swissvotes_manual_matches.csv`) | `data/raw_data/voting_turnout/` |

### 1.1 Clean the voting turnout data

```bash
python scripts/cleaning_scripts/voting_turnout_cleaning.py
```

- Identifies the geographic level of each row and adds the canton.
- Assigns `GDENR` to regular municipality rows using the BFS register
  dated 1 January 2026.
- For municipalities with a shared ballot box, uses the municipality name
  before the ballot-box annotation.
- Special categories, such as Swiss voters abroad, stay in the data and
  are flagged in `Sonderfall`.

**Output:** `data/clean_data/voting_turnout_clean.csv.zip`

### 1.2 Build the Swissvotes crosswalk

```bash
python scripts/cleaning_scripts/build_voting_turnout_swissvotes_crosswalk.py
```

- Matches national voting proposals to Swissvotes using the voting date
  and a normalised version of the official or short title.
- For the current input data, 414 of the 511 proposals match
  automatically. The remaining 97 use the reviewed IDs in
  `swissvotes_manual_matches.csv`.
- Checks that the manual list covers exactly the open proposals and that
  each ID exists in Swissvotes for the recorded date.

> **If the manual matches file is missing**, the script creates a review
> list and stops. For each row, compare the date and proposal with
> `swissvotes.csv` and enter the matching `anr` in `Swissvotes_ID`. Keep
> `Datum` and `Vorlage` unchanged, then run the script again.

**Output:** `data/clean_data/voting_turnout_swissvotes_crosswalk.csv`

### 1.3 Join turnout data with Swissvotes

```bash
python scripts/cleaning_scripts/join_voting_turnout_swissvotes.py
```

- Joins the crosswalk to the turnout data by voting date and original
  proposal title.
- Checks that every turnout row receives a Swissvotes ID.
- For the current inputs, the output contains 1,207,493 rows.

**Output:** `data/clean_data/voting_turnout_swissvotes_joined.csv.zip`

### 1.4 Export a compact municipality table

```bash
python scripts/cleaning_scripts/compress_voting_turnout_table.py
```

- Reads the joined file in chunks of 100,000 rows.
- Keeps only municipality rows (`Geografietyp == "Gemeinde"`,
  `Sonderfall == False`, populated `GDENR`).
- Keeps six columns and gives them German labels (see table).
- Replaces the Swissvotes legal form code with its name. Stops with an
  error if a code is missing or unknown.

**Output:** `data/clean_data/voting_turnout_municipalities.csv.zip`
(semicolon-separated, UTF-8 with BOM)

| Column | Source column | Description |
| --- | --- | --- |
| `Gemeinde` | `Name` | Municipality name |
| `BFS Gemeindecode` | `GDENR` | BFS municipality number |
| `Datum` | `Datum` | Voting date |
| `Jahr` | `Jahr` | Voting year |
| `Rechtsform` | `Rechtsform_Code` | Obligatorisches Referendum, Fakultatives Referendum, Volksinitiative, Direkter Gegenentwurf zu einer Volksinitiative or Stichfrage |
| `Titel` | `Titel_offiziell_Swissvotes` | Official title from Swissvotes |

### 1.5 Using the output

Pandas can read the final ZIP directly. The file includes national,
cantonal, district and municipal rows. For a municipality-level analysis,
select rows with:

- `Geografietyp == "Gemeinde"`
- `Sonderfall == False`
- a populated `GDENR`

Check the values in `Beteiligung in %` before converting the column to a
numeric type.

---

## 2. Switzerland cross-section data

Prepares one row per Swiss municipality on the boundaries of 2026:
socioeconomic factors, education, income and average turnout. Run the
scripts in this order. The next step is
`scripts/analysis/build_regression_data.py`, which merges the four
outputs into `regression_data.csv`.

Scripts 2.2–2.4 convert older municipality codes to the 2026 codes with
a BFS correspondence table
(`data/raw_data/geographic_reference/bfs_municipalities/BFS_Gemeindekorrespondenz_<year>-2026.csv`).
When several old municipalities merged into one, shares (in %) are first
turned into absolute numbers, summed and then turned back into shares.
If any of the old municipalities has a missing value, the merged
municipality gets a missing value too.

### 2.1 Clean the BFS socioeconomic factors (`SozFa_clean.ipynb`)

Run the notebook cell by cell.

**Inputs:** in `data/raw_data/socioeconomic_factors/`
- `Sozioökonomische Faktoren 21.03.01.csv` (BFS regional portraits)
- `Sozioökonomische Faktoren 21.03.01-APPENDIX.ods` (indicator names,
  units and status codes)

**Steps**

1. Read the data as text, then convert `VALUE` to a number.
2. Build a table with one row per indicator: reference year, English
   description and unit.
3. Drop the row for Switzerland as a whole (`CODE_REGION == "CH"`).
4. Reshape to one row per municipality (by name) and one column per
   indicator, with English column names.

Values with status `M` or `Q` have no value and stay missing.

**Outputs:** in `data/clean_data/`
- `socioeconomics_factors.csv`: 41 indicators per municipality.
- `socioeconomics_factors_APPENDIX.csv`: indicator code, reference year,
  description and unit.

> The notebook reads and writes with absolute paths
> (`C:\Users\marcp\...`). Change them before running it on another
> computer.

### 2.2 Select factors and add 2026 codes (`socio_add_gdenr.py`)

**Inputs:** `data/clean_data/socioeconomics_factors.csv`,
`data/clean_data/socioeconomics_factors_APPENDIX.csv` and
`BFS_Gemeindekorrespondenz_2021-2026.csv`

**Steps**

1. Drop indicators whose last reference year is before 2010.
2. Keep the eight factors used in the report (see table below).
3. Add the 2026 municipality code by matching the municipality name with
   `InitialName` in the correspondence table.
4. Combine merged municipalities into their 2026 municipality (shares
   weighted by residents).
5. Compute population density (residents / area) and the share employed
   in the primary sector.

**Output:** `data/clean_data/socio_comnr_2026.csv` (index `GDENR`)

| Column | Description |
| --- | --- |
| `Population - Residents` | Number of residents |
| `Population - Share of age group 0-19 years` | % of residents |
| `Population - Share of age group 65+ years` | % of residents |
| `Population - Foreign nationals` | % of residents |
| `Social security - Social assistance rate` | % of residents |
| `Economy - Employed, total` | Number of employed people |
| `Economy - Employed, primary sector` | Number employed in the primary sector |
| `Area - Area, total` | Area in km² |
| `Population density` | Residents per km² |
| `Share primary sector` | % of employed people in the primary sector |

### 2.3 Education (`education_clean.py`)

**Inputs:** `data/raw_data/socioeconomic_factors/education_factors.csv`
and `BFS_Gemeindekorrespondenz_2021-2026.csv`

**Steps**

1. Keep `GDENR`, the population aged 25–64 (`BBTOT25_64`) and the shares
   with compulsory school, secondary II and tertiary education, plus the
   imputed share (`IMPUTATION`).
2. Convert the 2021 codes to 2026 codes. The 14 municipalities created
   after 2021 are not in the table and keep their own `GDENR`.
3. Combine merged municipalities (shares weighted by the population aged
   25–64).

**Output:** `data/clean_data/education_gdenr_2026.csv`
(`GDENR`, `BBTOT25_64`, `COMPULSORY`, `SECONDARYII`, `TERTIARY`,
`IMPUTATION`; shares in %)

### 2.4 Income (`income_clean.py`)

**Inputs:** `data/raw_data/socioeconomic_factors/Einkommen.xls` (sheet
`Gemeinden`) and `BFS_Gemeindekorrespondenz_2015-2026.csv`

**Steps**

1. Read the 2,324 municipalities of 2015 with taxable population, median
   income and Gini coefficient (the footer note is skipped).
2. Convert the 2015 codes to 2026 codes.
3. Combine merged municipalities: median and Gini are averaged, weighted
   by the taxable population. This is an approximation, because medians
   and Gini coefficients cannot be added up exactly.

**Output:** `data/clean_data/income_gdenr_2026.csv`
(2,110 municipalities; `GDENR`, `Taxable_Population_2015`,
`Median_2015`, `Gini_2015`)

### 2.5 Average turnout 2015–2023 (`turnout_prepare.py`)

**Input:** `data/clean_data/voting_turnout_swissvotes_joined.csv.zip`
(from step 1.3)

**Steps**

1. Keep municipality rows (`Geografietyp == "Gemeinde"`,
   `Sonderfall == False`).
2. Convert `Beteiligung in %` to a number. Entries such as `...` become
   missing.
3. Keep votes from 2015 to 2023.
4. Compute the mean turnout and the number of votes per municipality,
   and add the canton.

**Output:** `data/clean_data/turnout_gdenr_2026.csv`

| Column | Description |
| --- | --- |
| `GDENR` | BFS municipality number (2026) |
| `turnout_mean` | Mean turnout of all federal votes 2015–2023, in % |
| `n_votes` | Number of votes with a turnout value |
| `canton` | Canton |

---

## 3. Zurich socioeconomic panel

Cleans six Gemeindeporträt indicators of the Statistisches Amt Kanton
Zürich and the BFS education data, and merges them into one panel for the
160 Zurich municipalities of 1 January 2026.

```bash
python scripts/cleaning_scripts/socioeconomic_factors_panel_cleaning.py
```

**Inputs:** `data/raw_data/socioeconomic_factors/time_series_socio_factors/`
and `BFS_Gemeindeverzeichnis_2026-01-01.csv`

**Steps**

1. Drop districts, regions and the canton (`BFS_NR` 0).
2. Keep only municipalities that exist in 2026 (drops merged
   "(bis ...)" municipalities).
3. Keep municipality, year and value.
4. Merge all factors on `GDENR` and `year`.

**Output:** `data/clean_data/ts_zh_socioeconomic_panel_clean.csv`

| Column | Unit | Years |
| --- | --- | --- |
| `GDENR` | BFS municipality number | |
| `foreigner_rate` | % of population | 1978–2025 |
| `social_assistance_rate` | % of population | 2007–2024 |
| `unemployment_rate` | % of population aged 15–64 | 2011–2024 |
| `tertiary_share` | % of population aged 25–64 | 1990, 2000, 2017–2023 |
| `median_income` | CHF, taxable income | 1999–2022 |
| `old_age_ratio` | 65+ per 100 aged 20–64 | 1998–2025 |
| `population_density` | inhabitants per km² | 1962–2025 |

**Known gaps**

- Social assistance and unemployment are suppressed for some small
  municipalities (privacy).
- For merged municipalities (codes 291–298), some indicators only start
  in the merger year.

---

## 4. Zurich turnout per municipality and year

Computes the average turnout per Zurich municipality and year from the
cleaned BFS turnout data.

```bash
python scripts/cleaning_scripts/ts_zh_turnout_cleaning.py
```

**Input:** `data/clean_data/voting_turnout_clean.csv.zip` (from step 1.1)

**Steps**

1. Keep only rows with `Geografietyp` "Gemeinde", `Kanton` "Zürich" and
   `Sonderfall` False (no Swiss abroad).
2. Take the year from the first 4 characters of `Datum und Vorlage`.
3. Average the turnout of all votes per municipality and year.
4. Checks: no duplicate `GDENR` × `year` rows, exactly 160 municipalities.

**Output:** `data/clean_data/ts_zh_turnout_clean.csv`

| Column | Description |
| --- | --- |
| `GDENR` | BFS municipality number (2026 municipalities) |
| `year` | Year of the votes (1960–2026) |
| `turnout` | Mean turnout of all federal votes in that year, in % |

Municipalities that merged later (291–298) are already on the 2026
boundaries back to 1960.

---

## 5. Zurich regression panel

Merges the Zurich turnout data with the Zurich socioeconomic panel into
one table for the regression (one row per municipality and year).

```bash
python scripts/analysis/zh_merge_panel.py
```

**Inputs:** `data/clean_data/ts_zh_turnout_clean.csv` and
`data/clean_data/ts_zh_socioeconomic_panel_clean.csv` (run workflows 3
and 4 first)

**Steps**

1. Merge both tables on `GDENR` and `year`, keeping only
   municipality-years that exist in both (inner merge).
2. Checks: no duplicate `GDENR` × `year` rows, exactly 160 municipalities.
3. Sort by `GDENR` and `year`.

**Output:** `data/clean_data/zh_regression_panel.csv`
(10,207 rows, 160 municipalities, 1962–2025)

| Column | Description |
| --- | --- |
| `GDENR`, `year` | Municipality number and year |
| `turnout` | Mean turnout of all federal votes in that year, in % |
| `foreigner_rate` … `population_density` | Socioeconomic factors, see [workflow 3](#3-zurich-socioeconomic-panel) |

Missing values are kept. Choosing the regression period (2011–2022 or
1999–2022), dropping incomplete rows and log transformations happen in
the analysis, not here.

---

## 6. Fixed effects regression

Estimates how the socioeconomic factors of the Zurich municipalities
relate to turnout, and saves the results for the Streamlit app.

```bash
python scripts/analysis/zh_fixed_effects_regression.py
```

**Input:** `data/clean_data/zh_regression_panel.csv` (run workflow 5 first)

**Steps**

1. Select the period, drop rows with missing values and take logs of
   median income and population density.
2. Estimate six models with standard errors clustered by municipality:

   | Model | Period | Description |
   | --- | --- | --- |
   | Model 1 (OLS) | 2011–2022 | Pooled OLS, no fixed effects |
   | Model 2 (+ municipality FE) | 2011–2022 | Municipality fixed effects |
   | Model 3 (+ year FE) | 2011–2022 | Municipality and year fixed effects (**main model**) |
   | Model 4 (1999–2022) | 1999–2022 | As model 3, without unemployment and social assistance rate |
   | Model 5 (+ education) | 2017–2022 | As model 3, plus tertiary share |
   | Model 6 (without merged) | 2011–2022 | As model 3, without the merged municipalities (`GDENR` 291–298) |

3. Checks: the main sample has 1,677 rows, the results table has 6 models.

**Output**

| File | Content |
| --- | --- |
| `data/results/zh_regression_coefficients.csv` | Coefficients per factor (rows) and model (columns). The last row `observations` gives the number of rows per model. |
| `data/results/zh_regression_pvalues.csv` | p-values in the same layout |

Factors that are not part of a model are left empty.

---

## 7. Regression tests and figures

Checks the assumptions of the main model (Model 3: municipality and year
fixed effects, 2011–2022), saves its coefficient table and model
statistics, and creates figures of the data and the estimated effects.

```bash
python scripts/analysis/zh_regression_tests.py
```

**Inputs**

- `data/clean_data/zh_regression_panel.csv` (run workflow 5 first)
- `data/raw_data/app_data/municipalities_api_50m.geojson` (municipality
  boundaries for the map)

**Steps**

1. **Main model.** Build the same sample as the main regression
   (2011–2022, no missing values, logs of median income and population
   density) and estimate Model 3. Save:
   - the coefficient table (coefficient, standard error, z-value,
     p-value, 95% CI)
   - the model statistics (R², adjusted R², within R², joint F-test of
     the six factors, number of observations, municipalities and years)

   The within R² is the share of the variation left after removing
   municipality and year effects that the six factors explain.
2. **Multicollinearity (VIF).** Variance inflation factor of the six
   factors (problematic above 5), computed twice:
   - pooled: on the raw values
   - within: after removing municipality and year means (the variation
     Model 3 uses)
3. **Residual diagnostics** of Model 3:
   - residuals vs fitted values (linearity)
   - normal Q-Q plot (normality)
   - scale-location (equal variance)
   - Cook's distance (influential observations)

   The 5 municipalities with only one complete year are left out of the
   plots (leverage = 1); they do not affect the fixed effects estimates.
   A residuals vs leverage plot is not used, because in a fixed effects
   model the leverage mainly reflects how many years a municipality is
   observed.
4. **Cook's distance** (printed): no row should be above 1.
5. **Autocorrelation and heteroskedasticity.**
   - Autocorrelation: correlation of each municipality's residual with
     its residual of the previous year.
   - Heteroskedasticity: Breusch-Pagan test (p-value below 0.05 means
     unequal variance).

   Both are handled by the clustered standard errors.
6. **Checks:** the sample has 1,677 rows and no VIF is above 5.
7. **Figures:**
   - *Year effects:* turnout in each year compared with 2011 (reference
     year = 0).
   - *Municipality effects:* each municipality's turnout level not
     explained by the six factors, centred on the average municipality
     (histogram and map).
   - *Pooled vs. two-way fixed effects:* turnout against log median
     income, once with the raw values and once after removing
     municipality and year means (slopes printed).
   - *Turnout distribution:* average observed turnout per municipality
     2011–2022 (all 160 municipalities, not only the regression sample).

**Output**

| File | Content |
| --- | --- |
| `data/results/zh_model3_coefficients.csv` | Coefficient table of Model 3 (clustered standard errors) |
| `data/results/zh_model3_stats.csv` | R², adjusted R², within R², F-test of the six factors and sample size |
| `figures/zh_vif.csv` | Pooled and within VIF per factor |
| `figures/zh_residual_tests.csv` | Autocorrelation and Breusch-Pagan results |
| `figures/zh_regression_assumption_check.png` | The four diagnostic plots |
| `figures/zh_year_effects.png` | Year effects of Model 3 |
| `figures/zh_municipality_effects.csv` | Municipality effect per `GDENR` (centred on the mean) |
| `figures/zh_municipality_effects.png` | Histogram of the municipality effects |
| `figures/zh_municipality_effects_map.png` | Map of the municipality effects in canton Zurich |
| `figures/zh_income_pooled_vs_within.png` | Pooled vs. two-way fixed effects scatter for log median income |
| `figures/zh_turnout_distribution.png` | Histogram of the average observed turnout per municipality, 2011–2022 |
