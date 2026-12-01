# %%
import matplotlib.pyplot as plt
import pandas as pd
import statsmodels.formula.api as smf

PATH = "../../"

# same style as eda.py: no frame on top and right
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

BLUE = "#1466ae"

# load the Data we need
columns = ["Beteiligung in %", "Geografietyp",
           "Datum", "Jahr", "Rechtsform_Code"]

votes = pd.read_csv(
    PATH + "data/clean_data/voting_turnout_swissvotes_joined.csv.zip",
    usecols=columns,
    low_memory=False
)

votes.head()

# %%
# keep only
votes = votes[(votes["Geografietyp"] == "Schweiz") & (
    votes["Jahr"] >= 2015) & (votes["Jahr"] <= 2023)]

# convert to numbers
votes["turnout"] = pd.to_numeric(votes["Beteiligung in %"], errors="coerce")

votes.head()
votes.shape


# %%
# change names of vote_type
type_names = {
    1: "Mandatory Referendum",
    2: "Optional Referendum",
    3: "Popular Initiative",
    4: "Counter-proposal"

}

votes["vote_type"] = votes["Rechtsform_Code"].map(type_names)
votes.head()
# between 2015 and 2023 following types where voted this often
votes["vote_type"].value_counts()

# %%
# mean turnout per vote type
type_means = votes.groupby("vote_type")["turnout"].agg(["count", "mean"])
type_means = type_means.sort_values("mean", ascending=False)

type_means.head()

# %%
# figure of the votes
fig, ax = plt.subplots(1, figsize=(8, 5))

labels = []
for vote_type in type_means.index:
    n = type_means.loc[vote_type, "count"]
    labels.append(f"{vote_type} (N = {n})")

print(labels)

# mean turnout per vote type
ax.barh(labels, type_means["mean"], color=BLUE)
ax.set_xlabel("Turnout in Switzerland (%)")
ax.set_title("Average by vote type")
ax.set_xlim(0, 100)

fig.savefig(PATH + "figures/vote_type_means.png", dpi=150, bbox_inches="tight")
plt.show()


# mean with only 2 obs. gives no informations
# %%
# Every vote by ballot day
type_colors = {
    "Mandatory Referendum": "#00b894",
    "Optional Referendum": "#f47230",
    "Popular Initiative": "#1466ae",
    "Counter-proposal": "#b71932",
}

type_markers = {
    "Mandatory Referendum": "o",
    "Optional Referendum": "s",
    "Popular Initiative": "^",
    "Counter-proposal": "D",
}

print(votes.dtypes)

# %%
votes["Datum"] = pd.to_datetime(
    votes["Datum"], format="%Y-%m-%d", errors="coerce")
print(votes["Datum"].isna().sum())

# %%
# number for every ballot day
days = votes["Datum"].drop_duplicates().sort_values()

day_position = {}
for i, day in enumerate(days):
    day_position[day] = i

votes["day_nr"] = votes["Datum"].map(day_position)

print(len(days))   # should be 26

# %%
fig, ax = plt.subplots(figsize=(12, 5))

for vote_type in type_colors:
    # get only from a specific vote type
    subset = votes[votes["vote_type"] == vote_type]
    ax.scatter(subset["day_nr"], subset["turnout"],
               edgecolor=type_colors[vote_type],
               marker=type_markers[vote_type],
               label=vote_type,
               s=100,
               facecolors="none"
               )

# show the dates on the x-axis
ax.set_xticks(range(len(days)))
ax.set_xticklabels(days.dt.strftime("%d.%m.%Y"), rotation=90)

ax.legend()
ax.set_xlabel("Ballot day")
ax.set_ylabel("Turnout in Switzerland (%)")
ax.set_title("Turnout by ballot day and vote type")

fig.savefig(PATH + "figures/vote_type_by_ballot_day.png", dpi=150, bbox_inches="tight")
plt.show()
# %%
# regression for only the ballot day
model_day = smf.ols("turnout ~ C(day_nr)", data=votes).fit()

# regression for only the vote type
model_type = smf.ols("turnout ~ C(vote_type)", data=votes).fit()

print("Ballot day: R² =", model_day.rsquared, " adj. R² =", model_day.rsquared_adj)
print("Vote type:  R² =", model_type.rsquared, " adj. R² =", model_type.rsquared_adj)
# ballot day explains almost everything and vote type almost nothing. This is because the turnout is very similar for all votes on the same day, but can vary a lot between different days.
# %%
