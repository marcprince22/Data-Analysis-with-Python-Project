"""Rebuild the canton map's data using BFS tables and the tracked swisstopo 2026 archive.

Run from Python with the project requirements installed. Network access is needed
for data preparation only. The app reads the resulting CSV and GeoJSON locally.
Set BFS_PXWEB_URL to another official STAT-TAB endpoint if needed.
"""

from io import BytesIO
from itertools import product
import json
from os import getenv
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pandas as pd
import pyogrio
import shapely


DATA_DIR = Path(__file__).resolve().parents[2] / "data"
MAP_DIR = DATA_DIR / "raw_data" / "app_data"
CLEAN_DIR = DATA_DIR / "clean_data"
PXWEB = getenv("BFS_PXWEB_URL", "https://www.pxweb.bfs.admin.ch/api/v1/de")
CANTON_VOTES = "px-x-1703030000_100"
MUNICIPAL_VOTES = "px-x-1703030000_101"
STATPOP = "px-x-0103010000_202"
SOCIAL_ASSISTANCE = "px-x-1304030000_302"
AREA = "https://disseminate.stats.swiss/rest/data/CH1.AREA,DF_AREA_NOLC,1.1.0"
GEOGRAPHY = "Kanton (-) / Bezirk (>>) / Gemeinde (......)"
BALLOT = "Datum und Vorlage"
SWITZERLAND_CODE = "8100"
OLD_MOUTIER_CODE = "0700"
MOUTIER_CODE = "6831"
BALLOT_COUNT = 75


def pxweb_url(table):
    return f"{PXWEB}/{table}/{table}.px"


def fetch(request):
    for delay in (2, 8, 20):
        try:
            with urlopen(request, timeout=60) as response:
                return response.read()
        except HTTPError as error:
            if error.code not in (429, 502, 503, 504):
                raise
            sleep(delay)
    with urlopen(request, timeout=60) as response:
        return response.read()


def pxweb(table, filters):
    query = [
        {"code": field, "selection": {"filter": "item", "values": values}}
        for field, values in filters.items()
    ]
    body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode()
    request = Request(pxweb_url(table), body, {"Content-Type": "application/json"})
    data = json.loads(fetch(request))
    dimensions = [
        sorted(data["dimension"][field]["category"]["index"],
               key=data["dimension"][field]["category"]["index"].get)
        for field in data["id"]
    ]
    index = pd.MultiIndex.from_tuples(product(*dimensions), names=data["id"])
    values = data["value"]
    if isinstance(values, dict):
        values = [values.get(str(i)) for i in range(len(index))]
    return pd.Series(values, index=index, dtype=float)


def canton_codes():
    path = DATA_DIR / "raw_data/geographic_reference/bfs_municipalities/BFS_Gemeindeverzeichnis_2026-01-01.csv"
    reference = pd.read_csv(path, usecols=["Level", "BfsCode", "ShortName"])
    return reference.loc[reference.Level.eq(1)].set_index("ShortName")["BfsCode"].sort_values()


def turnout(codes):
    local_votes = pd.read_csv(
        CLEAN_DIR / "voting_turnout_swissvotes_joined.csv.zip",
        usecols=["Jahr", BALLOT, "Geografietyp"],
        low_memory=False,
    )
    titles = set(local_votes.loc[
        local_votes.Jahr.between(2015, 2023) & local_votes.Geografietyp.eq("Schweiz"), BALLOT
    ])
    metadata = json.loads(fetch(pxweb_url(MUNICIPAL_VOTES)))
    variables = {field["code"]: field for field in metadata["variables"]}
    ballot = variables[BALLOT]
    ids = [code for code, title in zip(ballot["values"], ballot["valueTexts"]) if title in titles]
    if len(titles) != BALLOT_COUNT or len(ids) != BALLOT_COUNT:
        raise ValueError("Could not match the map's 75 federal ballot measures to the BFS table.")

    filters = {BALLOT: ids, "Ergebnis": ["1", "2"]}
    reference = pxweb(MUNICIPAL_VOTES, {GEOGRAPHY: [*codes, MOUTIER_CODE], **filters})
    published = pxweb(CANTON_VOTES, {"Kanton": codes, **filters})
    historic = published.rename_axis([GEOGRAPHY, BALLOT, "Ergebnis"])
    # Moutier has its 2026 municipality code. The official canton results in
    # both tables still report it in Bern for the historical ballot years.
    reference_cantons = reference.drop(index=MOUTIER_CODE, level=GEOGRAPHY)
    if reference.isna().any() or not historic.sort_index().equals(reference_cantons.sort_index()):
        raise ValueError("The two BFS voting tables disagree on the historical canton counts.")
    moved = reference.xs(MOUTIER_CODE)
    historic.loc["BE"] = (historic.xs("BE") - moved).to_numpy()
    historic.loc["JU"] = (historic.xs("JU") + moved).to_numpy()
    counts = historic.unstack("Ergebnis")
    if not (counts["2"].between(0, counts["1"]) & counts["1"].gt(0)).all():
        raise ValueError("Invalid ballot counts in the BFS table.")
    rates = (100 * counts["2"] / counts["1"]).groupby(level=GEOGRAPHY)
    return rates.agg(turnout="mean", n_votes="count")


def transfer_moutier(table):
    moved = table.loc[OLD_MOUTIER_CODE]
    updated = table.drop(index=OLD_MOUTIER_CODE).copy()
    updated.loc["BE"] -= moved
    updated.loc["JU"] += moved
    return updated


def population(codes):
    data = pxweb(STATPOP, {
        "Jahr": ["2018", "2019"], GEOGRAPHY: [SWITZERLAND_CODE, *codes, OLD_MOUTIER_CODE],
        "Bevölkerungstyp": ["1"], "Staatsangehörigkeit (Kategorie)": ["-99999", "2"],
        "Geburtsort": ["-99999"], "Geschlecht": ["-99999"],
        "Altersklasse": ["-99999", *[str(age) for age in range(0, 101, 5)]],
    })
    if data.isna().any():
        raise ValueError("Missing STATPOP population counts for a canton or Moutier.")
    counts = data.droplevel(["Bevölkerungstyp", "Geburtsort", "Geschlecht"]).unstack(
        ["Jahr", "Staatsangehörigkeit (Kategorie)", "Altersklasse"]
    )
    adjustment = transfer_moutier(counts.drop(index=SWITZERLAND_CODE))
    if not adjustment.sum().eq(counts.loc[SWITZERLAND_CODE]).all():
        raise ValueError("Cantonal STATPOP counts do not add up to the Swiss totals.")
    result = pd.DataFrame(index=adjustment.index)
    result["population"] = adjustment["2019", "-99999", "-99999"].astype(int)
    by_age = adjustment["2019", "-99999"]
    result["share_age_0_19"] = 100 * by_age[["0", "5", "10", "15"]].sum(axis=1) / result.population
    result["share_age_65plus"] = 100 * by_age.loc[:, [str(age) for age in range(65, 101, 5)]].sum(axis=1) / result.population
    result["foreigner_rate"] = 100 * adjustment["2019", "2", "-99999"] / result.population
    previous_year = adjustment["2018", "-99999", "-99999"]
    moutier_2018 = int(counts.loc[OLD_MOUTIER_CODE, ("2018", "-99999", "-99999")])
    return result, previous_year, moutier_2018


def land_area(codes):
    # Sum the six exhaustive land-cover classes, then deduct water (class 661).
    # The release already uses the 2026 canton boundaries.
    classes = ["1", "2", "3", "4", "5", "6", "661"]
    key = "+".join(classes) + ".A4." + "+".join([SWITZERLAND_CODE, *codes])
    request = Request(f"{AREA}/{key}?dimensionAtObservation=AllDimensions", headers={
        "Accept": "application/vnd.sdmx.data+csv;version=2.0.0",
    })
    raw = pd.read_csv(BytesIO(fetch(request)), dtype={"NOLC": str})
    hectares = raw.pivot(index="REGION", columns="NOLC", values="OBS_VALUE").reindex(
        index=[SWITZERLAND_CODE, *codes], columns=classes
    )
    land = hectares.drop(columns="661").sum(axis=1, skipna=False) - hectares["661"]
    # Swiss water area can include lake shares outside the cantonal totals.
    cantonal_land = land.drop(index=SWITZERLAND_CODE)
    if land.isna().any() or cantonal_land.sum() != land.loc[SWITZERLAND_CODE]:
        raise ValueError(f"Cantonal land areas do not reconcile with Swiss land area: {land.to_dict()}")
    return cantonal_land / 100


def social_assistance(codes, previous_year, moutier_2018):
    # SHS uses the previous year's permanent resident population as the denominator.
    official = pxweb(SOCIAL_ASSISTANCE, {
        "Kanton": [str(code) for code in codes], "Alter": ["."], "Jahr": ["2019"],
    }).droplevel(["Alter", "Jahr"])
    official.index = official.index.astype(int).map(pd.Series(codes.index, index=codes))
    local = pd.read_csv(CLEAN_DIR / "socioeconomics_factors.csv")
    rate = local.loc[local.Community.eq("Moutier"), "Social security - Social assistance rate"].item()
    moved = round(rate * moutier_2018 / 100)
    # The municipality rate is published to two decimals. Only use it when it
    # identifies a unique integer count for the matching reference population.
    possible_counts = [count for count in range(max(0, moved - 1), moved + 2)
                       if abs(100 * count / moutier_2018 - rate) < 0.005]
    if len(possible_counts) == 1:
        # Adjusted estimates because the source de-duplicates within historic cantons.
        official.loc["BE"] -= possible_counts[0]
        official.loc["JU"] += possible_counts[0]
    else:
        official.loc[["BE", "JU"]] = float("nan")
    return 100 * official / previous_year


def canton_geometry():
    archive = MAP_DIR / "swissboundaries3d_2026-01_2056_5728.gpkg.zip"
    with ZipFile(archive) as source:
        member, = [name for name in source.namelist() if name.endswith(".gpkg")]
    geography = pyogrio.read_dataframe(f"zip://{archive}!{member}", layer="tlm_kantonsgebiet",
                                       columns=["kantonsnummer", "name"], force_2d=True)
    geography = geography.sort_values("kantonsnummer")
    geography.geometry = shapely.coverage_simplify(geography.geometry.array, 50)
    if not shapely.coverage_is_valid(geography.geometry.array):
        raise ValueError("Simplified canton boundaries overlap or have invalid shared edges.")
    # Deck.gl uses WGS84 (longitude, latitude). Six decimals keep the GeoJSON compact.
    geography = geography.to_crs(4326)
    geography.geometry = geography.geometry.set_precision(1e-6)
    return geography


def main():
    codes = canton_codes()
    votes = turnout(list(codes.index))
    indicators, previous_year, moutier_2018 = population(list(codes.index))
    indicators["population_density"] = indicators.population / land_area(list(codes.index))
    indicators["social_assistance_rate"] = social_assistance(codes, previous_year, moutier_2018)
    indicators = indicators.join(votes).reindex(codes.index).set_index(codes.rename("kantonsnummer"))
    geography = canton_geometry()
    if len(indicators) != 26 or set(geography.kantonsnummer) != set(indicators.index):
        raise ValueError("Expected one row and one geometry for each of the 26 cantons.")
    indicators.sort_index().to_csv(CLEAN_DIR / "canton_indicators.csv", float_format="%.8f")
    features = json.loads(geography.to_json(drop_id=True))["features"]
    with (MAP_DIR / "cantons_2026.geojson").open("w", encoding="utf-8") as file:
        file.write('{"type":"FeatureCollection","features":[\n')
        file.write(",\n".join(json.dumps(feature, ensure_ascii=False, separators=(",", ":")) for feature in features))
        file.write("\n]}\n")


if __name__ == "__main__":
    main()
