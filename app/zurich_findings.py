import pandas as pd
import streamlit as st

from swiss_findings import FIGURES_DIR, RESULTS_DIR, show_finding, significance_stars

LABELS = {
    "log_median_income": "Median income (log)",
    "old_age_ratio": "Old-age dependency ratio (65+ per 100 aged 20-64)",
    "log_population_density": "Population density (log)",
    "foreigner_rate": "Foreign nationals (%)",
    "unemployment_rate": "Unemployment rate (%)",
    "social_assistance_rate": "Social assistance rate (%)",
    "tertiary_share": "Tertiary education (%)",
    "observations": "Observations",
}

ORDER = [
    "log_median_income",
    "old_age_ratio",
    "log_population_density",
    "foreigner_rate",
    "unemployment_rate",
    "social_assistance_rate",
    "tertiary_share",
]


def show_zurich_regression() -> None:
    st.header("Regression")
    st.markdown(
        "We estimate a two-way fixed effects regression of the yearly turnout in the federal "
        "votes on six socioeconomic factors. The model includes one dummy for each municipality "
        "and one for each year. Each coefficient therefore shows how turnout changes when a "
        "factor changes within the same municipality over time, compared with the other "
        "municipalities in the same year. Standard errors are clustered by municipality."
    )

    coefficients = pd.read_csv(RESULTS_DIR / "zh_regression_coefficients.csv", index_col=0)
    p_values = pd.read_csv(RESULTS_DIR / "zh_regression_pvalues.csv", index_col=0)
    model_table = pd.read_csv(RESULTS_DIR / "zh_model3_coefficients.csv", index_col=0)
    stats = pd.read_csv(RESULTS_DIR / "zh_model3_stats.csv", index_col=0)["value"]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("R²", f"{stats['R-squared']:.3f}")
    col2.metric("Adjusted R²", f"{stats['Adj. R-squared']:.3f}")
    col3.metric(
        "Within R²",
        f"{stats['Within R-squared']:.3f}",
        help="Share of the changes within municipalities over time that the six factors explain.",
    )
    col4.metric(
        "F-statistic",
        f"{stats['F-statistic (six factors)']:.2f}",
        help=f"Joint test of the six factors. p-value: {stats['Prob (F-statistic)']:.3g}",
    )
    col5.metric("Observations", f"{stats['Observations']:,.0f}")

    st.markdown(
        "The high R² mostly comes from the fixed effects. The six factors explain about "
        f"{stats['Within R-squared'] * 100:.0f}% of the changes within municipalities over time "
        "(within R²), which is typical for fixed effects models."
    )

    table = model_table.loc[ORDER[:6]].copy()
    table["sig."] = table["p_value"].apply(significance_stars)
    table["95% CI"] = [
        f"[{low:.3f}, {high:.3f}]" for low, high in zip(table["ci_lower"], table["ci_upper"])
    ]
    table = table[["coef", "std_err", "z", "p_value", "sig.", "95% CI"]]
    table = table.rename(
        index=LABELS,
        columns={"coef": "Coefficient", "std_err": "Std. error", "z": "z-value", "p_value": "p-value"},
    )
    st.dataframe(
        table.style.format(
            {"Coefficient": "{:.3f}", "Std. error": "{:.3f}", "z-value": "{:.2f}", "p-value": "{:.3f}"}
        ),
        width="stretch",
    )
    st.caption(
        "Dependent variable: Turnout in the federal votes (%). Main model with municipality and "
        f"year fixed effects, {stats['Municipalities']:.0f} municipalities, "
        f"{stats['Years']:.0f} years (2011-2022). Significance: *** p < 0.001, ** p < 0.01, "
        "* p < 0.05. Standard errors clustered by municipality, so statsmodels reports z-values "
        "instead of t-values. 95% CI = 95% confidence interval of the coefficient."
    )

    with st.container(border=True):
        st.subheader("What drives turnout?", anchor=False)
        st.markdown(
            "- **Income:** When the median income of a municipality rises by 10%, its turnout "
            "rises by about **0.9 percentage points**.\n"
            "- **Ageing:** 10 more people aged 65+ per 100 people aged 20-64 go along with about "
            "**1.1 percentage points** higher turnout.\n"
            "- **Population density:** When the density rises by 10%, turnout falls by about "
            "**0.7 percentage points**.\n"
            "- **Foreign nationals, unemployment and social assistance** are **not statistically "
            "significant** once the fixed effects are included.\n\n"
            "Turnout also swings strongly between years, by up to about 10 percentage points "
            "compared with 2011 (see Year effects below). The results are associations, not "
            "causal effects. The data describe municipalities, not individuals."
        )

    with st.expander("Year effects"):
        st.markdown(
            "The year effects show how turnout in each year differs from 2011 in all "
            "municipalities at once, after taking the six factors into account. They range from "
            "about -9 percentage points (2012) to about +10 percentage points (2021). We assume "
            "that these changes were driven by how mobilising the votes of each year were."
        )
        st.image(FIGURES_DIR / "zh_year_effects.png")

    with st.expander("Model checks"):
        st.markdown(
            "The residual plots show no strong violation of the regression assumptions. No "
            "single observation has a large influence on the results (largest Cook's distance "
            "about 0.05). All VIF values are below 3.5, and below 1.5 within municipalities, so "
            "there is no problematic multicollinearity.\n\n"
            "The residuals of the same municipality are slightly correlated from one year to the "
            "next (0.106), and the Breusch-Pagan test shows that their variance is not constant "
            "(p < 0.001). We therefore use standard errors clustered by municipality."
        )
        st.image(FIGURES_DIR / "zh_regression_assumption_check.png")
        vif = pd.read_csv(FIGURES_DIR / "zh_vif.csv")
        vif["variable"] = vif["variable"].replace(LABELS)
        st.dataframe(vif, hide_index=True)
        tests = pd.read_csv(FIGURES_DIR / "zh_residual_tests.csv")
        st.dataframe(tests, hide_index=True)

    with st.expander("Robustness checks"):
        st.markdown(
            "Model 1 is a pooled OLS regression without fixed effects. Model 2 adds municipality "
            "fixed effects, and Model 3, our main model, also adds year fixed effects. Models 4 "
            "to 6 repeat Model 3 with one change each: Model 4 uses the longer period 1999-2022 "
            "(without unemployment and social assistance, which are not available for the early "
            "years), Model 5 adds education (only available 2017-2022), and Model 6 leaves out "
            "merged municipalities.\n\n"
            "- **The fixed effects matter:** From Model 1 to Model 3, several coefficients "
            "shrink or change sign. Unemployment and social assistance are only significant "
            "without year fixed effects.\n"
            "- **The results are stable:** Income, ageing and density keep their sign and "
            "significance over 1999-2022 and without merged municipalities.\n"
            "- **Education:** With education, the income effect shrinks to about a third and is "
            "no longer significant. It could be that part of this "
            "comes from the shorter period 2017-2022."
        )
        comparison = pd.DataFrame()
        for model in coefficients.columns:
            column = []
            for variable in ORDER:
                coef = coefficients.loc[variable, model]
                if pd.isna(coef):
                    column.append("")
                else:
                    column.append(f"{coef:.2f}{significance_stars(p_values.loc[variable, model])}")
            column.append(f"{coefficients.loc['observations', model]:,.0f}")
            comparison[model] = column
        comparison.index = [LABELS[variable] for variable in ORDER + ["observations"]]
        st.dataframe(comparison, width="stretch")
        st.caption("Significance: *** p < 0.001, ** p < 0.01, * p < 0.05.")


def render_zurich_findings() -> None:
    st.header("Findings")

    show_finding(
        "Distribution",
        "How is voter turnout distributed across municipalities?",
        "zh_turnout_distribution.png",
        "On average, about **51%** of the voters took part in the federal votes 2011-2022. "
        "Most municipalities lie between 48% and 55%. The range goes from 36% to 62%.\n\n"
        "The highest turnout is found in two groups: **wealthy suburbs** like Uitikon and Zumikon, "
        "and **small rural villages** in the Weinland like Berg am Irchel and Truttikon. "
        "The lowest turnout is found in the **agglomeration** around the airport and in the "
        "Limmattal, like Oberglatt, Schlieren and Opfikon.",
    )

    show_finding(
        "Municipality fixed effects",
        "Which municipalities vote more or less than their socioeconomic profile predicts?",
        "zh_municipality_effects_map.png",
        "Our main model predicts each municipality's turnout from its six socioeconomic factors "
        "and the year. The map shows the municipality fixed effects of this model: How far each "
        "municipality lies above or below this prediction on average over 2011–2022. **Blue** "
        "municipalities vote more than their profile predicts, **red** ones vote less. A typical "
        "municipality is at 0, and the differences range from about −16 to +18 percentage points."
        "\n\n"
        "The lake shore and the suburbs close to the city of Zurich are mostly blue, while many "
        "rural municipalities in the north and east are red.",
    )

    show_finding(
        "Associations",
        "How does turnout relate to median income?",
        "zh_income_pooled_vs_within.png",
        "**Left:** The relationship between turnout and median income in a pooled OLS "
        "regression, which compares all municipalities and years with each other. Richer "
        "municipalities clearly vote more.\n\n"
        "**Right:** The relationship between turnout and median income in a two-way fixed "
        "effects regression. The model accounts for potential bias caused by time-constant "
        "differences between municipalities and by shocks that affect all municipalities "
        "equally in a given year. The relationship becomes much flatter.\n\n"
        "According to our findings, the difference between the Left and Right figure comes from "
        "both entity fixed effects and year fixed effects. Both figures use income only. The "
        "regression below controls for all six factors.",
    )

    show_zurich_regression()
