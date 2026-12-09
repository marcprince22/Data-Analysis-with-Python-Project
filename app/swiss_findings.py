from pathlib import Path

import pandas as pd
import streamlit as st

# The app is started from the project folder (streamlit run app/streamlit_app.py),
# so we build the paths from the location of this file instead of using "../../".
PROJECT_DIR = Path(__file__).resolve().parents[1]
FIGURES_DIR = PROJECT_DIR / "figures"
RESULTS_DIR = PROJECT_DIR / "data" / "results"

# Readable names for the variables in the regression table
LABELS = {
    "compulsory_voting": "Compulsory voting (Schaffhausen)",
    "tertiary_share": "Tertiary education (%)",
    "median_income_1000": "Median income (1,000 CHF)",
    "income_gini_100": "Income inequality (Gini, 0-100)",
    "log_population": "Population (log)",
    "log_population_density": "Population density (log)",
    "share_age_0_19": "Share aged 0-19 (%)",
    "share_age_65plus": "Share aged 65+ (%)",
    "foreigner_rate": "Foreign nationals (%)",
    "share_primary_sector": "Employment in agriculture (%)",
    "social_assistance_rate": "Social assistance rate (%)",
}


def show_finding(title: str, question: str, image_file: str, text: str) -> None:
    """One box with a chart on the left and the explanation on the right."""
    with st.container(border=True):
        chart, explanation = st.columns(
            [1, 1], gap="medium", vertical_alignment="center")
        with chart:
            st.image(FIGURES_DIR / image_file)
        with explanation:
            st.subheader(title, anchor=False)
            st.markdown(f"**{question}**\n\n{text}")


def significance_stars(p_value: float) -> str:
    """Stars as in most regression tables: *** p<0.001, ** p<0.01, * p<0.05."""
    if p_value < 0.001:
        return "***"
    if p_value < 0.01:
        return "**"
    if p_value < 0.05:
        return "*"
    return ""


def show_regression() -> None:
    st.header("Regression")
    st.markdown(
        "We estimate an OLS regression of the average turnout 2015-2023 on the "
        "socioeconomic factors. Each coefficient shows by how many percentage points "
        "turnout changes when the factor increases by one unit, with all other factors held constant."
    )

    stats = pd.read_csv(RESULTS_DIR / "model1_stats.csv", index_col=0)["value"]
    coefficients = pd.read_csv(RESULTS_DIR / "model1_coefficients.csv", index_col=0)
    comparison = pd.read_csv(RESULTS_DIR / "model_comparison.csv", index_col=0)

    # Key numbers of the main model
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("R²", f"{stats['R-squared']:.3f}")
    col2.metric("Adjusted R²", f"{stats['Adj. R-squared']:.3f}")
    col3.metric("F-statistic", f"{stats['F-statistic']:.1f}", help=f"p-value: {stats['Prob (F-statistic)']:.3g}")
    col4.metric("Municipalities", f"{stats['Observations']:.0f}")

    # Full coefficient table
    table = coefficients.copy()
    table["sig."] = table["p_value"].apply(significance_stars)
    table["95% CI"] = [f"[{low:.3f}, {high:.3f}]" for low, high in zip(table["ci_lower"], table["ci_upper"])]
    table = table[["coef", "std_err", "t", "p_value", "sig.", "95% CI"]]
    table = table.rename(
        index=LABELS,
        columns={"coef": "Coefficient", "std_err": "Std. error", "t": "t", "p_value": "p-value"},
    )
    st.dataframe(
        table.style.format({"Coefficient": "{:.3f}", "Std. error": "{:.3f}", "t": "{:.2f}", "p-value": "{:.3f}"}),
        width="stretch",
    )
    st.caption(
        "Dependent variable: average turnout 2015-2023 (%). "
        "Significance: *** p < 0.001, ** p < 0.01, * p < 0.05. "
        "95% CI = 95% confidence interval of the coefficient."
    )

    with st.container(border=True):
        st.subheader("What is related to turnout?", anchor=False)
        st.markdown(
            "- **Compulsory voting** goes along with by far the largest difference: municipalities in "
            "Schaffhausen, the only canton with compulsory voting, have a turnout about "
            "**20 percentage points** higher.\n"
            "- **Education** is the strongest socioeconomic factor: 10 percentage points more "
            "people with a tertiary degree go along with about **3 percentage points** higher turnout.\n"
            "- **Income** matters less once education is included: 10,000 CHF more median "
            "income go along with about **0.6 percentage points** higher turnout.\n"
            "- **Larger and denser** municipalities and municipalities with **more foreign "
            "nationals** have a slightly lower turnout.\n"
            "- The share of young people and of employment in agriculture are **not "
            "statistically significant** (their confidence intervals include 0).\n\n"
            "The model explains about 61% of the differences in turnout between municipalities. "
            "The data describe municipalities, not individuals. We cannot conclude how "
            "single persons behave. Our results show associations, not causal effects: other "
            "characteristics of the municipalities that we do not observe could explain part "
            "of these differences."
        )

    with st.expander("Full regression output"):
        st.code((RESULTS_DIR / "model1_summary.txt").read_text(encoding="utf-8"), language=None)

    with st.expander("Model checks"):
        st.markdown(
            "The residual plots show no clear violation of the regression assumptions. "
            "No municipality has a large influence on the results (largest Cook's distance "
            "about 0.02), and all VIF values are below 3.5, so there is no problematic multicollinearity."
        )
        st.image(FIGURES_DIR / "regression_assumption_check.png")
        vif = pd.read_csv(RESULTS_DIR / "model1_vif.csv")
        vif["variable"] = vif["variable"].replace(LABELS)
        st.dataframe(vif, hide_index=True)

    with st.expander("Robustness check: social assistance rate"):
        st.markdown(
            "The social assistance rate is missing for many small municipalities (privacy). "
            "Model 1b uses the same variables as model 1, but only the municipalities that have "
            "a social assistance rate. Model 2 then adds the social assistance rate.\n\n"
            "The effect of population size is already halved in model 1b. This change comes "
            "from leaving out the smallest municipalities (selection effect) and not from the "
            "social assistance rate. The social assistance rate itself is significant, but adds "
            "little explanatory power (R² +0.007)."
        )
        full_table = comparison.drop("Intercept").rename(index=LABELS)
        st.dataframe(full_table, width="stretch")


def render_swiss_findings() -> None:
    st.header("Findings")

    show_finding(
        "Distribution",
        "How is voter turnout distributed across municipalities?",
        "hist_turnout_schaffhausen.png",
        "On average, about **50%** of the voters took part in the federal votes 2015-2023. "
        "Most municipalities lie between 40% and 60%. The range goes from 33% to 77%.\n\n"
        "The long tail on the right is mostly the canton of **Schaffhausen** (yellow). "
        "23 of the 34 municipalities above 65% are in this canton. Schaffhausen is the only canton "
        "with **compulsory voting**.",
    )

    show_finding(
        "Municipality comparison",
        "How much does turnout vary between cantons?",
        "boxplot_turnout_canton.png",
        "Schaffhausen clearly stands out with an average turnout of about 70%. "
        "The next canton, Basel-Stadt, reaches only about 59%.\n\n"
        "Because the high turnout in Schaffhausen is caused by a rule and not by "
        "socioeconomic factors, the regression includes a variable for compulsory voting.",
    )

    with st.container(border=True):
        st.subheader("Associations", anchor=False)
        st.markdown(
            "**How does turnout relate to socioeconomic factors?**\n\n"
            "The clearest pattern is with **education**: the higher the share of people with a "
            "tertiary degree, the higher the turnout (correlation 0.59). Turnout is also higher "
            "in municipalities with higher income and lower in municipalities with more social "
            "assistance and more inhabitants. Population and population density are shown on "
            "a log scale because a few cities are much larger than all other municipalities."
        )
        st.image(FIGURES_DIR / "scatter_turnout_variables.png")
        with st.expander("Correlation matrix"):
            st.image(FIGURES_DIR / "correlation_matrix.png")

    show_regression()

    # Full width because the figure has two panels side by side
    with st.container(border=True):
        st.subheader("Vote types", anchor=False)
        st.markdown(
            "**Does turnout depend on the type of vote?**\n\n"
            "**Left:** turnout of all 75 federal votes 2015-2023 by vote type. The boxes are wide and "
            "overlap strongly: every vote type has votes with low and with high turnout (from about "
            "35% to 65%). The orange line is the median.\n\n"
            "**Right:** the same votes, shown as the difference to the other votes on the **same ballot "
            "day** (only days with at least two votes). Note the much smaller scale: all votes are within "
            "about 0.6 percentage points of the other votes on that day.\n\n"
            "So turnout depends on the ballot day, not on the vote type: the ballot day explains almost "
            "all differences (R² 0.9996), the vote type almost none (R² 0.022). The counter-proposal "
            "box is based on only 2 votes."
        )
        st.image(FIGURES_DIR / "vote_type_boxplots.png")
