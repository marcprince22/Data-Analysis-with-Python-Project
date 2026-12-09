from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.nonparametric.smoothers_lowess import lowess
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "data" / "clean_data" / "zh_regression_panel.csv"
VIF_FILE = PROJECT_ROOT / "figures" / "zh_vif.csv"
PLOT_FILE = PROJECT_ROOT / "figures" / "zh_regression_assumption_check.png"
TESTS_FILE = PROJECT_ROOT / "figures" / "zh_residual_tests.csv"
MAP_INPUT_FILE = (
    PROJECT_ROOT / "data" / "raw_data" / "app_data" / "municipalities_api_50m.geojson"
)
YEAR_PLOT_FILE = PROJECT_ROOT / "figures" / "zh_year_effects.png"
MUNICIPALITY_FILE = PROJECT_ROOT / "figures" / "zh_municipality_effects.csv"
MUNICIPALITY_PLOT_FILE = PROJECT_ROOT / "figures" / "zh_municipality_effects.png"
MUNICIPALITY_MAP_FILE = PROJECT_ROOT / "figures" / "zh_municipality_effects_map.png"
INCOME_PLOT_FILE = PROJECT_ROOT / "figures" / "zh_income_pooled_vs_within.png"
TURNOUT_HIST_FILE = PROJECT_ROOT / "figures" / "zh_turnout_distribution.png"
MODEL_TABLE_FILE = PROJECT_ROOT / "data" / "results" / "zh_model3_coefficients.csv"
MODEL_STATS_FILE = PROJECT_ROOT / "data" / "results" / "zh_model3_stats.csv"


BLUE = "#1466ae"


def main():

    df = pd.read_csv(INPUT_FILE)
    df = df[(df["year"] >= 2011) & (df["year"] <= 2022)]
    df = df.drop(columns="tertiary_share")
    df = df.dropna()
    df["log_median_income"] = np.log(df["median_income"])
    df["log_population_density"] = np.log(df["population_density"])

    formula = "turnout ~ foreigner_rate + social_assistance_rate + unemployment_rate + log_median_income + old_age_ratio + log_population_density"
    model3 = smf.ols(formula + " + C(GDENR) + C(year)", data=df).fit(
        cov_type="cluster", cov_kwds={"groups": df["GDENR"]}
    )

    factors = [
        "foreigner_rate",
        "social_assistance_rate",
        "unemployment_rate",
        "log_median_income",
        "old_age_ratio",
        "log_population_density",
    ]

    model_table = model3.summary2().tables[1].loc[factors]
    model_table = model_table.rename(
        columns={
            "Coef.": "coef",
            "Std.Err.": "std_err",
            "z": "z",
            "P>|z|": "p_value",
            "[0.025": "ci_lower",
            "0.975]": "ci_upper",
        }
    )

    model_fe_only = smf.ols("turnout ~ C(GDENR) + C(year)", data=df).fit()
    within_r2 = (model3.rsquared - model_fe_only.rsquared) / (1 - model_fe_only.rsquared)

    f_test = model3.f_test(
        "foreigner_rate = 0, social_assistance_rate = 0, unemployment_rate = 0, "
        "log_median_income = 0, old_age_ratio = 0, log_population_density = 0"
    )

    model_stats = pd.DataFrame(
        {
            "statistic": [
                "R-squared",
                "Adj. R-squared",
                "Within R-squared",
                "F-statistic (six factors)",
                "Prob (F-statistic)",
                "Observations",
                "Municipalities",
                "Years",
            ],
            "value": [
                model3.rsquared,
                model3.rsquared_adj,
                within_r2,
                float(f_test.fvalue),
                float(f_test.pvalue),
                model3.nobs,
                df["GDENR"].nunique(),
                df["year"].nunique(),
            ],
        }
    )

    within = df[factors] - df.groupby("GDENR")[factors].transform("mean")
    within = within - within.groupby(df["year"]).transform("mean")

    X_pooled = sm.add_constant(df[factors])
    X_within = sm.add_constant(within)

    vif_pooled = []
    vif_within = []
    for i in range(1, len(factors) + 1):
        vif_pooled.append(variance_inflation_factor(X_pooled.values, i))
        vif_within.append(variance_inflation_factor(X_within.values, i))

    vif = pd.DataFrame(
        {"variable": factors, "VIF pooled": vif_pooled, "VIF within": vif_within}
    )

    df["resid"] = model3.resid
    df = df.sort_values(["GDENR", "year"])
    df["resid_lag"] = df.groupby("GDENR")["resid"].shift(1)
    autocorrelation = df["resid"].corr(df["resid_lag"])

    bp_stat, bp_pvalue, f_stat, f_pvalue = het_breuschpagan(
        model3.resid, X_pooled.loc[model3.resid.index]
    )

    tests = pd.DataFrame(
        {
            "test": ["Autocorrelation of residuals (lag 1)", "Breusch-Pagan p-value"],
            "value": [autocorrelation, bp_pvalue],
        }
    )

    influence = model3.get_influence()

    diag = pd.DataFrame(
        {
            "fitted": model3.fittedvalues,
            "resid": model3.resid,
            "std_resid": influence.resid_studentized_internal,
            "leverage": influence.hat_matrix_diag,
            "cooks": influence.cooks_distance[0],
        }
    )

    diag = diag[diag["leverage"] < 0.99]

    if len(df) != 1677:
        raise ValueError("The main sample does not contain 1677 rows")
    if vif[["VIF pooled", "VIF within"]].max().max() > 5:
        raise ValueError("At least one VIF is above 5")

    fig, axes = plt.subplots(2, 2, figsize=(16, 10))

    ax = axes[0, 0]
    ax.scatter(diag["fitted"], diag["resid"], s=8, alpha=0.4)
    smooth = lowess(diag["resid"], diag["fitted"])
    ax.plot(smooth[:, 0], smooth[:, 1], color="red")
    ax.axhline(0, color="grey", linestyle="--")
    ax.set_xlabel("Fitted values")
    ax.set_ylabel("Residuals")
    ax.set_title("Residuals vs Fitted")

    ax = axes[0, 1]
    sm.qqplot(diag["std_resid"], line="45", ax=ax)
    ax.set_ylabel("Standardized residuals")
    ax.set_title("Normal Q-Q")

    ax = axes[1, 0]
    sqrt_std_resid = np.sqrt(np.abs(diag["std_resid"]))
    ax.scatter(diag["fitted"], sqrt_std_resid, s=8, alpha=0.4)
    smooth = lowess(sqrt_std_resid, diag["fitted"])
    ax.plot(smooth[:, 0], smooth[:, 1], color="red")
    ax.set_xlabel("Fitted values")
    ax.set_ylabel("√|Standardized residuals|")
    ax.set_title("Scale-Location")

    ax = axes[1, 1]
    ax.scatter(range(len(diag)), diag["cooks"], s=8, alpha=0.4)
    ax.axhline(1, color="red", linestyle="--")
    ax.set_xlabel("Observation")
    ax.set_ylabel("Cook's distance")
    ax.set_title("Cook's distance")

    years = sorted(df["year"].unique())
    year_effects = [0.0]
    for year in years[1:]:
        year_effects.append(model3.params[f"C(year)[T.{year}]"])

    fig2, ax2 = plt.subplots(figsize=(9, 5))
    ax2.plot(years, year_effects, marker="o")
    ax2.axhline(0, color="grey", linestyle="--")
    ax2.set_xticks(years)
    ax2.set_xlabel("Year")
    ax2.set_ylabel("Turnout compared to 2011 (percentage points)")
    ax2.set_title("Year effects in the main model")

    municipalities = sorted(df["GDENR"].unique())
    municipality_effects = [0.0]
    for gdenr in municipalities[1:]:
        municipality_effects.append(model3.params[f"C(GDENR)[T.{gdenr}]"])

    effects = pd.DataFrame(
        {"GDENR": municipalities, "municipality_effect": municipality_effects}
    )
    effects["municipality_effect"] = (
        effects["municipality_effect"] - effects["municipality_effect"].mean()
    )

    fig3, ax3 = plt.subplots(figsize=(8, 4))
    ax3.hist(effects["municipality_effect"], bins=30)
    ax3.axvline(0, color="red", linestyle="--")
    ax3.set_xlabel("Municipality effect (percentage points vs. typical municipality)")
    ax3.set_ylabel("Number of municipalities")
    ax3.set_title("Municipality fixed effects, Model 3")

    shapes = gpd.read_file(MAP_INPUT_FILE)
    shapes = shapes[shapes["kantonsnummer"] == 1]
    shapes = shapes.rename(columns={"bfs_nummer": "GDENR"})
    shapes = shapes.merge(effects, on="GDENR")

    fig4, ax4 = plt.subplots(figsize=(8, 8))
    shapes.plot(
        column="municipality_effect",
        cmap="RdBu",
        vmin=-18,
        vmax=18,
        legend=True,
        edgecolor="white",
        linewidth=0.3,
        ax=ax4,
    )
    ax4.set_axis_off()
    ax4.set_title("Municipality fixed effects, Model 3")

    df["turnout_within"] = df["turnout"] - df.groupby("GDENR")["turnout"].transform(
        "mean"
    )
    df["turnout_within"] = df["turnout_within"] - df.groupby("year")[
        "turnout_within"
    ].transform("mean")

    df["income_within"] = df["log_median_income"] - df.groupby("GDENR")[
        "log_median_income"
    ].transform("mean")
    df["income_within"] = df["income_within"] - df.groupby("year")[
        "income_within"
    ].transform("mean")

    slope_pooled, intercept_pooled = np.polyfit(
        df["log_median_income"], df["turnout"], 1
    )
    slope_within, intercept_within = np.polyfit(
        df["income_within"], df["turnout_within"], 1
    )

    fig5, ax5 = plt.subplots(1, 2, figsize=(12, 5))

    ax5[0].scatter(df["log_median_income"], df["turnout"], s=5)
    ax5[0].plot(
        df["log_median_income"],
        intercept_pooled + slope_pooled * df["log_median_income"],
        color="red",
    )
    ax5[0].set_title("Pooled")
    ax5[0].set_xlabel("Log median income")
    ax5[0].set_ylabel("Turnout (%)")

    ax5[1].scatter(df["income_within"], df["turnout_within"], s=5)
    ax5[1].plot(
        df["income_within"],
        intercept_within + slope_within * df["income_within"],
        color="red",
    )
    ax5[1].set_title("Two-way fixed effects")
    ax5[1].set_xlabel("Log median income (within)")
    ax5[1].set_ylabel("Turnout (within)")

    panel = pd.read_csv(INPUT_FILE)
    panel = panel[(panel["year"] >= 2011) & (panel["year"] <= 2022)]
    mean_turnout = panel.groupby("GDENR")["turnout"].mean()

    # histogram 
    # one bar per 2 percentage points, from 34% to 62%
    bins = np.arange(34, 64, 2)

    fig6, ax6 = plt.subplots(figsize=(8, 5))
    ax6.hist(mean_turnout, bins=bins, edgecolor="white", color=BLUE)
    ax6.set_yticks([0, 5, 10, 15, 20, 25, 30])

    # no frame on top and right
    ax6.spines["top"].set_visible(False)
    ax6.spines["right"].set_visible(False)

    ax6.set_xlabel("Average turnout 2011–2022 (%)")
    ax6.set_ylabel("Number of municipalities")
    ax6.set_title("Turnout in Zurich municipalities")

    model_table.to_csv(MODEL_TABLE_FILE)
    model_stats.to_csv(MODEL_STATS_FILE, index=False)
    vif.round(2).to_csv(VIF_FILE, index=False)
    tests.round(3).to_csv(TESTS_FILE, index=False)
    fig.savefig(PLOT_FILE, dpi=150, bbox_inches="tight")
    fig2.savefig(YEAR_PLOT_FILE, dpi=150, bbox_inches="tight")
    effects.round(2).to_csv(MUNICIPALITY_FILE, index=False)
    fig3.savefig(MUNICIPALITY_PLOT_FILE, dpi=150, bbox_inches="tight")
    fig4.savefig(MUNICIPALITY_MAP_FILE, dpi=150, bbox_inches="tight")
    fig5.savefig(INCOME_PLOT_FILE, dpi=150, bbox_inches="tight")
    fig6.savefig(TURNOUT_HIST_FILE, dpi=150, bbox_inches="tight")

    print(model_table.round(3))
    print(model_stats.round(3))
    print(vif.round(2))
    print("Largest Cook's distance:", round(diag["cooks"].max(), 3))
    print("Rows with Cook's distance above 1:", (diag["cooks"] > 1).sum())
    print(tests.round(3))
    print(
        "Slope pooled:", round(slope_pooled, 1), "Slope within:", round(slope_within, 1)
    )
    print(
        "Saved",
        MODEL_TABLE_FILE.name,
        MODEL_STATS_FILE.name,
        VIF_FILE.name,
        TESTS_FILE.name,
        PLOT_FILE.name,
        YEAR_PLOT_FILE.name,
        MUNICIPALITY_FILE.name,
        MUNICIPALITY_PLOT_FILE.name,
        MUNICIPALITY_MAP_FILE.name,
        INCOME_PLOT_FILE.name,
        "and",
        TURNOUT_HIST_FILE.name,
    )


if __name__ == "__main__":
    main()
