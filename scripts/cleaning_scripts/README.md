# Voting turnout data preparation

    This workflow cleans the BFS voting turnout data, assigns BFS municipality
    codes (`GDENR`), and links each voting proposal to its Swissvotes ID.

    ## Requirements and inputs

    Use Python 3.10 or newer with `pandas` installed. Run the commands below
    from the repository root.

    | Input | Location |
    | --- | --- |
    | BFS voting turnout export (`.csv.zip`) | `data/raw_data/voting_turnout/` |
    | BFS municipality register (`BFS_Gemeindeverzeichnis_2026-01-01.csv`) | `data/raw_data/geographic_reference/bfs_municipalities/` |
    | Swissvotes dataset (`swissvotes.csv`) | `data/raw_data/voting_turnout/` |
    | Reviewed Swissvotes matches (`swissvotes_manual_matches.csv`) | `data/raw_data/voting_turnout/` |

    ## 1. Clean the voting turnout data

    ```bash
    python scripts/cleaning_scripts/voting_turnout_cleaning.py
    ```

    The script identifies the geographic level of each row, adds the canton,
    and assigns `GDENR` to regular municipality rows using the BFS register
    dated 1 January 2026. For municipalities with a shared ballot box, it
    uses the municipality name before the ballot-box annotation. Special
    categories, such as Swiss voters abroad, remain in the data and are
    flagged in `Sonderfall`.

    Output file → `data/clean_data/voting_turnout_clean.csv.zip`

    ## 2. Build the Swissvotes crosswalk

    ```bash
    python scripts/cleaning_scripts/build_voting_turnout_swissvotes_crosswalk.py
    ```

    The script matches national voting proposals to Swissvotes using the
    voting date and a normalised version of the official or short title.
    For the current input data, 414 of the 511 proposals match automatically.
    The remaining 97 use the reviewed IDs in `swissvotes_manual_matches.csv`.

    If the manual matches file is missing, the script creates a review list
    and stops. For each row, compare the date and proposal with
    `swissvotes.csv` and enter the matching `anr` in `Swissvotes_ID`.
    Keep `Datum` and `Vorlage` unchanged, then run the script again.
    The script checks that the manual list covers exactly the open proposals
    and that each ID exists in Swissvotes for the recorded date.

    Output file → `data/clean_data/voting_turnout_swissvotes_crosswalk.csv`

    ## 3. Join turnout data with Swissvotes

    ```bash
    python scripts/cleaning_scripts/join_voting_turnout_swissvotes.py
    ```

    The script joins the crosswalk to the turnout data by voting date and
    original proposal title. It checks that every turnout row receives a
    Swissvotes ID. For the current inputs, the output contains 1,207,493 rows.

    Output file → `data/clean_data/voting_turnout_swissvotes_joined.csv.zip`

    ## Use the output for analysis

    Pandas can read the final ZIP directly. The file includes national,
    cantonal, district, and municipal rows. For a municipality-level
    analysis, select rows with `Geografietyp == "Gemeinde"`,
    `Sonderfall == False`, and a populated `GDENR`. Check the values in
    `Beteiligung in %` before converting the column to a numeric type.

# Zurich socioeconomic time series

Cleans six Gemeindeporträt indicators of the Statistisches Amt Kanton Zürich
and the BFS education data, and merges them into one panel for the
160 Zurich municipalities of 1 January 2026.

    python scripts/cleaning_scripts/socioeconomic_factors_panel_cleaning.py

Inputs → `data/raw_data/socioeconomic_factors/time_series_socio_factors/`
and `BFS_Gemeindeverzeichnis_2026-01-01.csv`.

Steps: drop districts, regions and canton (`BFS_NR` 0); keep only
municipalities that exist in 2026 (drops merged "(bis ...)" municipalities);
keep municipality, year and value; merge all factors on `GDENR` and `year`.

Output → `data/clean_data/ts_zh_socioeconomic_panel_clean.csv`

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

Known gaps: social assistance and unemployment are suppressed for some
small municipalities (privacy). For merged municipalities (codes 291–298),
some indicators only start in the merger year.

# Zurich turnout per municipality and year

This workflow takes the cleaned BFS turnout data (`data/clean_data/voting_turnout_clean.csv.zip`) and computes the average turnout per Zurich municipality and year.

```bash
python scripts/cleaning_scripts/ts_zh_turnout_cleaning.py
```

**Steps:**
1. Keep only rows with Geografietyp "Gemeinde", Kanton "Zürich" and Sonderfall False (no Swiss abroad).
2. Take the year from the first 4 characters of "Datum und Vorlage".
3. Average the turnout of all votes per municipality and year.
4. Checks: no duplicate GDENR × year rows, exactly 160 municipalities.

**Output:** `data/clean_data/ts_zh_turnout_clean.csv`

| Column  | Description                                   |
|---------|-----------------------------------------------|
| GDENR   | BFS municipality number (2026 municipalities) |
| year    | Year of the votes (1960–2026)                 |
| turnout | Mean turnout of all federal votes in that year, in % |

Municipalities that merged later (291–298) are already on the 2026 boundaries back to 1960.

    # Zurich regression panel

    This workflow merges the Zurich turnout data with the Zurich socioeconomic panel into one table for the regression (one row per municipality and year).

    ```bash
    python scripts/analysis/zh_merge_panel.py
    ```

    **Inputs:** `data/clean_data/ts_zh_turnout_clean.csv` and `data/clean_data/ts_zh_socioeconomic_panel_clean.csv` (run their scripts first).

    **Steps:**
    1. Merge both tables on GDENR and year, keeping only municipality-years that exist in both (inner merge).
    2. Checks: no duplicate GDENR × year rows, exactly 160 municipalities.
    3. Sort by GDENR and year.

    **Output:** `data/clean_data/zh_regression_panel.csv` (10,207 rows, 160 municipalities, 1962–2025)

    | Column | Description |
    |--------|-------------|
    | GDENR, year | Municipality number and year |
    | turnout | Mean turnout of all federal votes in that year, in % |
    | foreigner_rate … population_density | Socioeconomic factors, see "Zurich socioeconomic panel" above |

    Missing values are kept. The regression period (2011–2022 or 1999–2022), dropping incomplete rows and log transformations are done in the analysis, not here.

# Fixed effects regression: turnout and socioeconomic factors (Zurich)

This workflow estimates how the socioeconomic factors of the Zurich municipalities relate to turnout, and saves the results for the Streamlit app.

```bash
python scripts/analysis/zh_fixed_effects_regression.py
```

**Input:** `data/clean_data/zh_regression_panel.csv` (run `scripts/analysis/zh_merge_panel.py` first).

**Steps:**
1. Select the period, drop rows with missing values and take logs of median income and population density.
2. Estimate six models with standard errors clustered by municipality:

| Model | Period | Description |
|-------|--------|-------------|
| Model 1 (OLS) | 2011–2022 | Pooled OLS, no fixed effects |
| Model 2 (+ municipality FE) | 2011–2022 | Municipality fixed effects |
| Model 3 (+ year FE) | 2011–2022 | Municipality and year fixed effects (**main model**) |
| Model 4 (1999–2022) | 1999–2022 | As model 3, without unemployment and social assistance rate |
| Model 5 (+ education) | 2017–2022 | As model 3, plus tertiary share |
| Model 6 (without merged) | 2011–2022 | As model 3, without the merged municipalities (GDENR 291–298) |

3. Checks: the main sample has 1,677 rows, the results table has 6 models.

**Output:**
- `data/results/zh_regression_coefficients.csv`: coefficients per factor (rows) and model (columns). The last row `observations` gives the number of rows per model.
- `data/results/zh_regression_pvalues.csv`: p-values in the same layout.

Factors that are not part of a model are left empty.

# Regression tests and figures: main model (Zurich)

This workflow checks the assumptions of the main fixed effects regression (Model 3: municipality and year fixed effects, 2011–2022), saves its coefficient table and model statistics, and saves figures of the data and the estimated effects.

```bash
python scripts/analysis/zh_regression_tests.py
```

**Input:** `data/clean_data/zh_regression_panel.csv` (run `scripts/analysis/zh_merge_panel.py` first) and `data/raw_data/app_data/municipalities_api_50m.geojson` (municipality boundaries for the map).

**Steps:**
1. Build the same sample as the main regression (2011–2022, no missing values, logs of median income and population density) and estimate Model 3. Save its coefficient table (coefficient, standard error, z-value, p-value, 95% CI) and model statistics (R², adjusted R², within R², joint F-test of the six factors, number of observations, municipalities and years). The within R² is the share of the variation left after removing municipality and year effects that the six factors explain.
2. VIF (variance inflation factor) of the six factors, to check for multicollinearity (problematic above 5): pooled (raw values) and within (after removing municipality and year means, the variation used by Model 3).
3. Residual diagnostics of Model 3: residuals vs fitted values (linearity), normal Q-Q plot (normality), scale-location (equal variance) and Cook's distance (influential observations). The 5 municipalities with only one complete year are left out of the plots (leverage = 1). They do not affect the fixed effects estimates. A residuals vs leverage plot is not used, because in a fixed effects model the leverage mainly reflects how many years a municipality is observed.
4. Cook's distance (printed): no row should be above 1.
5. Autocorrelation: correlation of each municipality's residual with its residual of the previous year. Heteroskedasticity: Breusch-Pagan test (p-value below 0.05 means unequal variance). Both are handled by the clustered standard errors.
6. Checks: the sample has 1,677 rows and no VIF is above 5.
7. Figures:
   - Year effects: turnout in each year compared with 2011 (reference year = 0).
   - Municipality effects: each municipality's turnout level not explained by the six factors, centred on the average municipality (histogram and map).
   - Pooled vs. two-way fixed effects: turnout against log median income, once with the raw values and once after removing municipality and year means (slopes printed).
   - Turnout distribution: average observed turnout per municipality 2011–2022 (all 160 municipalities, not only the regression sample).

**Output:**
- `data/results/zh_model3_coefficients.csv`: coefficient table of Model 3 (clustered standard errors).
- `data/results/zh_model3_stats.csv`: R², adjusted R², within R², F-test of the six factors and sample size.
- `figures/zh_vif.csv`: pooled and within VIF per factor.
- `figures/zh_residual_tests.csv`: autocorrelation and Breusch-Pagan results.
- `figures/zh_regression_assumption_check.png`: the four diagnostic plots.
- `figures/zh_year_effects.png`: year effects of Model 3.
- `figures/zh_municipality_effects.csv`: municipality effect per GDENR (centred on the mean).
- `figures/zh_municipality_effects.png`: histogram of the municipality effects.
- `figures/zh_municipality_effects_map.png`: map of the municipality effects in canton Zurich.
- `figures/zh_income_pooled_vs_within.png`: pooled vs. two-way fixed effects scatter for log median income.
- `figures/zh_turnout_distribution.png`: histogram of the average observed turnout per municipality, 2011–2022.
