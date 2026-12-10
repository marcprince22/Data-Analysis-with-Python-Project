# Data-Analysis-with-Python-Project

# Voter Turnout in Swiss Municipalities

Group project for the course "Introduction to Data Analysis with Python".

**Team:** Enea Esteban, Louis Aslaksen, Marc Prince

## Research question

How do socioeconomic factors affect voter turnout in Swiss municipalities,
and are there differences between vote types?

## Main findings
-  Compulsory voting in Schaffhausen increases turnout by about 20 percentage points, which makes Schaffhausen an outlier.

- Education is the strongest socioeconomic factor. A 10 percentage point increase in people with tertiary degree go along with a 3.1 percentage point higher turnout. Income matters less.  A 10'000 CHF higher median income goes along with an increase of only 0.6 percentage points.

- Turnout depends almost only on the ballot day and not on the vote type. (R^2 0.999 vs 0.0222). Probably it depends on the interest in the other votes on the same ballot.

- Zurich (158 municipalities, 2011-2022, two-way fixed effects): within the same municipality, income is the strongest factor. A 10% higher median income goes along with about 0.9 percentage points higher turnout. A 10 percentage point higher old-age ratio goes along with 1.1 percentage points higher turnout, and a 10% higher population density with about 0.7 percentage points lower turnout. Unemployment, social assistance and the share of foreigners show no clear association.

## Installation

Python 3.10 or newer. 

```
pip install -r  requirements.txt

```

The cleaned data and all results are already in the repository,
so you can start directly with step 3 or the app.

** scripts  with "# %%" ** cells run on relative paths. Open them in VS code and run them in an interactive window 

** All other scripts **: run them from the project folder

### 1. Cleaning the voting turnout data
See 'scripts/cleaning_scripts/README.md'

    ### 2. Prepare the data for Switzerland

    Run these scripts in this order:
    1. `SozFa_clean.ipynb` -> `socioeconomics_factors.csv`
    2. `socio_add_gdenr.py` -> `socio_comnr_2026.csv`
    3. `education_clean.py` -> `education_gdenr_2026.csv`
    4. `income_clean.py` -> `income_gdenr_2026.csv`
    5. `turnout_prepare.py` -> `turnout_gdenr_2026.csv`
    6. `build_regression_data.py` (in `scripts/analysis/`) -> `regression_data.csv`

    The first five scripts are in `scripts/cleaning_scripts/`.

### 3. Analysis for Switzerland

Run these scripts in this order:
1. `scripts/analysis/eda.py` -> Runs an Exploratory Data Analysis for Regression Data
2. `scripts/analysis/regression.py` -> Runs a linear regression for turnouts in Switzerland
3. `scripts/analysis/vote_types.py` -> Compares turnouts by vote type to ballot day

All results are saved in 'data/results' and all figures are saved in figures

### 4. Analysis for Zurich

Run these scripts in this order:
1. `socioeconomic_factors_panel_cleaning.py` -> `ts_zh_socioeconomic_panel_clean.csv`
2. `ts_zh_turnout_cleaning.py` -> `ts_zh_turnout_clean.csv` (needs `voting_turnout_clean.csv.zip` from step 1)
3. `zh_merge_panel.py` -> `zh_regression_panel.csv`
4. `zh_fixed_effects_regression.py` -> Runs the fixed effects regressions (models 1-6) for turnout in Zurich
5. `zh_regression_tests.py` -> Tests the main model (model 3) and creates the Zurich figures

The first two scripts are in `scripts/cleaning_scripts/`, the last three in `scripts/analysis/`.
More details are in `scripts/cleaning_scripts/README.md` (sections 3-7).

All results are saved in 'data/results' and all figures are saved in figures

### 5. Start the app
```
python -m streamlit run app/streamlit_app.py
```

# Data sources 

- Voting turnout: Federal Statistical Office (BFS), federal votes per municipality since 1960 (px-x-1703030000_101)
    Download: https://www.pxweb.bfs.admin.ch/pxweb/de/px-x-1703030000_101/px-x-1703030000_101/px-x-1703030000_101.px
- Socioeconomic factors: Federal Statistical Office (BFS)
    Download: https://opendata.swiss/de/dataset/regionalportrats-2021-kennzahlen-aller-gemeinden
- Education: Federal Statistical Office (BFS)
    Download: https://data.geo.admin.ch/browser/index.html#/collections/ch.bfs.bildungsstand
- Income: Federal Tax Administration (ESTV)
    Download: https://www.estv2.admin.ch/d/dokumentation/zahlen_fakten/karten/dbst/2015/imposable/Daten.xls
- Swissvotes: Année Politique Suisse, University of Bern
    Download: https://swissvotes.ch/page/dataset
- Zurich socioeconomic factors (time series per municipality): Statistical Office of the Canton of Zurich, Gemeindeporträt
    Download: https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_<ID>.csv
    IDs: 205 foreigner rate, 541 social assistance rate, 380 unemployment rate, 316 median taxable income, 95 old-age ratio, 460 population density
- Zurich municipality mergers: Statistical Office of the Canton of Zurich
    Download: https://daten.statistik.zh.ch/ogd/daten/ressourcen/KTZH_00003082_00006504.csv