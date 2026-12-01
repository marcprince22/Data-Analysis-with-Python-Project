# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.nonparametric.smoothers_lowess import lowess
from statsmodels.stats.outliers_influence import variance_inflation_factor
import statsmodels.formula.api as smf

PATH = "../../"

# Colors that match the map in our app
BLUE = "#1466ae"
DARK_GREY = "#333333"

data = pd.read_csv(PATH + "data/clean_data/regression_data.csv")

# %%
# Prepare variables for regression
data["log_population"] = np.log(data["population"])
data["log_population_density"] = np.log(data["population_density"])
data["median_income_1000"] = data["median_income"] / 1000  # income in 1000 CHF
data["income_gini_100"] = data["income_gini"] * 100  # gini index in percentage
data["compulsory_voting"] = (data["canton"] == "Schaffhausen").astype(int)

# %%
# create main regression model
formula = ("turnout ~ tertiary_share + median_income_1000 + income_gini_100"
           " + log_population + log_population_density"
           " + share_age_0_19 + share_age_65plus + foreigner_rate + share_primary_sector"
           " + compulsory_voting")


model1 = sm.OLS.from_formula(formula, data=data).fit()
with open(PATH + "data/results/model1_summary.txt", "w") as f:
    f.write(model1.summary().as_text())


print(model1.summary())



# %%
# Save the full regression output of model 1 for the app and the report
ci = model1.conf_int()   # 95% confidence interval: column 0 = lower, column 1 = upper

coef_table = pd.DataFrame({
    "coef": model1.params,
    "std_err": model1.bse,
    "t": model1.tvalues,
    "p_value": model1.pvalues,
    "ci_lower": ci[0],
    "ci_upper": ci[1],
})
coef_table.to_csv(PATH + "data/results/model1_coefficients.csv")

model_stats = pd.Series({
    "R-squared": model1.rsquared,
    "Adj. R-squared": model1.rsquared_adj,
    "F-statistic": model1.fvalue,
    "Prob (F-statistic)": model1.f_pvalue,
    "Observations": model1.nobs,
    "AIC": model1.aic,
    "BIC": model1.bic,
})
model_stats.to_csv(PATH + "data/results/model1_stats.csv", header=["value"])

coef_table.round(4)
# %%
# plot residuals of the regression model
fig, axes = plt.subplots(2, 2, figsize=(16, 10))

# values we need for the plots
fitted = model1.fittedvalues                      # predicted values
resid = model1.resid                              # residuals
influence = model1.get_influence()
std_resid = influence.resid_studentized_internal  # standardized residuals
# leverage of each municipality
leverage = influence.hat_matrix_diag
cooks = influence.cooks_distance[0]               # Cook's distance

# Residuls vs Fitted -> linearity
ax = axes[0, 0]
ax.scatter(fitted, resid, s=8, alpha=0.4, color=BLUE)
smooth = lowess(resid, fitted)
ax.plot(smooth[:, 0], smooth[:, 1], color=DARK_GREY)
ax.axhline(0, color="grey", linestyle="--")
ax.set_xlabel("Fitted values")
ax.set_ylabel("Residuals")
ax.set_title("Residuals vs Fitted")

# Normal Q-Q plot -> normality of residuals
ax = axes[0, 1]
sm.qqplot(std_resid, line="45", ax=ax)
ax.set_ylabel("Standardized residuals")
ax.set_title("Normal Q-Q")

# Scale-Location plot -> equal variance of residuals
ax = axes[1, 0]
sqrt_std_resid = np.sqrt(np.abs(std_resid))
ax.scatter(fitted, sqrt_std_resid, s=8, alpha=0.4, color=BLUE)
smooth = lowess(sqrt_std_resid, fitted)
ax.plot(smooth[:, 0], smooth[:, 1], color=DARK_GREY)
ax.set_xlabel("Fitted values")
ax.set_ylabel("√|Standardized residuals|")
ax.set_title("Scale-Location")

# cooks distance plot -> influential observations
ax = axes[1, 1]
ax.scatter(leverage, std_resid, s=8, alpha=0.4, color=BLUE)
smooth = lowess(std_resid, leverage)
ax.plot(smooth[:, 0], smooth[:, 1], color=DARK_GREY)
ax.axhline(0, color="grey", linestyle="--")
ax.set_xlabel("Leverage")
ax.set_ylabel("Standardized residuals")
ax.set_title("Residuals vs Leverage")

fig.savefig(PATH + "figures/regression_assumption_check.png",
            dpi=150, bbox_inches="tight")


# %%
# checking for multicollinearity using VIF (problematic if values are above 5)

X = model1.model.exog            # explanatory variables of the model
names = model1.model.exog_names

vif_values = []
for i, name in enumerate(names):
    if name != "Intercept":
        vif_values.append({"variable": name, "VIF": round(
            variance_inflation_factor(X, i), 2)})

vif_table = pd.DataFrame(vif_values).sort_values("VIF", ascending=False)
vif_table.to_csv(PATH + "data/results/model1_vif.csv", index=False)
vif_table

# %% Checking if social Assistance has an influence

# only municipalities with social assistance rate

data_sa = data[data["social_assistance_rate"].notna()]
print(len(data_sa))

# Model 1b: same formula, only these municipalities
model1b = smf.ols(formula, data=data_sa).fit()

# Model 2: model 1b + social assistance rate
model2 = smf.ols(formula + " + social_assistance_rate", data=data_sa).fit()
print(model2.summary())


# Comparison table of all three models
comparison = pd.DataFrame({
    "Model 1": model1.params,
    "Model 1b": model1b.params,
    "Model 2": model2.params,
})
comparison.loc["R-squared"] = [model1.rsquared,
                               model1b.rsquared, model2.rsquared]
comparison.loc["N"] = [model1.nobs, model1b.nobs, model2.nobs]

comparison = comparison.round(3)
comparison.to_csv(PATH + "data/results/model_comparison.csv")
comparison
# look at log population density --> effect is have as big --> selection bias results cant be used
 