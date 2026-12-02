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

## Installation

Python 3.10 or newer. 

```
pip install -r  requirements.text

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

### 5. Start the app
```
python -m streamlit run app/streamlit_app.py
```

# Data sources 

- Voting turnout: ___ (BFS)
- Socioeconomic factors: Federal Statistical Office (BFS)
    Download: https://opendata.swiss/de/dataset/regionalportrats-2021-kennzahlen-aller-gemeinden
- Education:  Federal Statistical Office (BFS)
    Download: https://data.geo.admin.ch/browser/index.html#/collections/ch.bfs.bildungsstand
- Income: Income: Federal Tax Administration (ESTV)
    Download:https://www.estv2.admin.ch/d/dokumentation/zahlen_fakten/karten/dbst/2015/imposable/Daten.xls 
- Swissvotes: ___