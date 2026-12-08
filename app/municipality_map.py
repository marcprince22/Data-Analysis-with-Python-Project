import json
from contextlib import nullcontext
from math import expm1, log1p
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
YEAR = 2019
TURNOUT_LABEL = "Average voter turnout"
SWISS_TURNOUT_PERIOD = "2015–2023"
ZURICH_CANTON = 1
MAP_HEIGHT = 670
ZURICH_MAP_HEIGHT = 460
PLAY_INTERVAL_MS = 500

# Labels, display units and precision for each mapped indicator.
INDICATORS = {
    "turnout": (f"{TURNOUT_LABEL} ({SWISS_TURNOUT_PERIOD})", "%", 1),
    "population_density": ("Population density", "people/km²", 1),
    "share_age_0_19": ("Share aged 0–19", "%", 1),
    "share_age_65plus": ("Share aged 65 and over", "%", 1),
    "foreigner_rate": ("Share of foreign nationals", "%", 1),
    "social_assistance_rate": ("Social assistance rate", "%", 1),
}
ZURICH_INDICATORS = {
    "turnout": (TURNOUT_LABEL, "%", 1),
    "population_density": INDICATORS["population_density"],
    "foreigner_rate": INDICATORS["foreigner_rate"],
    "social_assistance_rate": INDICATORS["social_assistance_rate"],
    "unemployment_rate": ("Unemployment rate (ages 15–64)", "%", 1),
    "tertiary_share": ("Tertiary education attainment (ages 25–64)", "%", 1),
    "median_income": ("Median taxable income", "CHF", 0),
    "old_age_ratio": ("Old-age dependency ratio (65+)", "per 100 aged 20–64", 1),
}
MAP_GRADIENT = ("#ffe46b", "#b71932")
MISSING_COLOR = (145, 151, 160)
CANTON_DENSITY_NOTE = "Population density uses 2019 population and land area from 2013–2018."


@st.cache_data
def load_swiss_indicators() -> pd.DataFrame:
    indicators = pd.read_csv(DATA_DIR / "clean_data" / "regression_data.csv")
    return indicators.set_index("GDENR", verify_integrity=True)


@st.cache_data
def load_canton_map() -> tuple[list[dict], pd.DataFrame]:
    with (DATA_DIR / "raw_data/app_data/cantons_2026.geojson").open(encoding="utf-8") as file:
        features = json.load(file)["features"]
    indicators = pd.read_csv(DATA_DIR / "clean_data" / "canton_indicators.csv")
    return features, indicators.set_index("kantonsnummer", verify_integrity=True)


@st.cache_data
def load_zurich_panel() -> pd.DataFrame:
    panel = pd.read_csv(DATA_DIR / "clean_data" / "zh_regression_panel.csv")
    return panel.set_index(["year", "GDENR"], verify_integrity=True).sort_index()


@st.cache_data
def load_municipal_features(*, zurich_only: bool) -> list[dict]:
    with (DATA_DIR / "raw_data/app_data/municipalities_api_50m.geojson").open(
        encoding="utf-8"
    ) as file:
        features = json.load(file)["features"]

    return [
        feature
        for feature in features
        if feature["properties"].get("kantonsnummer") is not None
        and (not zurich_only or feature["properties"]["kantonsnummer"] == ZURICH_CANTON)
    ]


def format_value(value: float, unit: str, digits: int) -> str:
    if pd.isna(value):
        return "No data"
    formatted = f"{value:,.{digits}f}"
    if unit == "%":
        return f"{formatted}%"
    return f"{formatted} {unit}".rstrip()


def show_legend(
    low: float,
    high: float,
    unit: str,
    digits: int,
    *,
    logarithmic: bool,
    has_missing: bool,
) -> None:
    start, end = MAP_GRADIENT
    inverse = expm1 if logarithmic else float
    fractions = (0, 0.25, 0.5, 0.75, 1) if high != low else (0.5,)
    ticks = "".join(
        f"<span>{format_value(inverse(low + (high - low) * fraction), '', digits)}</span>"
        for fraction in fractions
    )
    st.html(
        '<div aria-label="Colour legend">'
        f'<div style="height:.65rem;border-radius:.25rem;background:linear-gradient(90deg,{start},{end})"></div>'
        f'<div style="display:flex;justify-content:space-between;font-size:.8rem">{ticks}</div>'
        "</div>"
    )
    st.caption(
        f"{unit} · logarithmic colour scale"
        if logarithmic
        else f"{unit} · linear colour scale"
    )
    if has_missing:
        st.caption("Grey indicates missing data.")


def render_area_profile(
    municipalities: pd.DataFrame,
    selected_id: int | None,
    variable: str,
    labels: dict,
    year: int,
    *,
    swiss_snapshot: bool,
    by_canton: bool,
) -> None:
    area_type = "canton" if by_canton else "municipality"
    with st.container(
        border=True,
        height=MAP_HEIGHT if swiss_snapshot else "content",
        key=None if swiss_snapshot else "zurich-profile",
        gap="small" if swiss_snapshot else "xxsmall",
    ):
        st.subheader(f"{area_type.title()} profile")
        if selected_id is None:
            st.write(f"Click a {area_type} on the map.")
            return

        row = municipalities.loc[selected_id]
        st.markdown(f"**{row['name']}**")
        if by_canton:
            st.caption(f"FSO canton code {selected_id}")
        else:
            st.caption(f"{row['canton']} · FSO municipality code {selected_id}")
        label, unit, digits = labels[variable]
        metric_label = label if swiss_snapshot and variable == "turnout" else f"{label} {year}"
        st.metric(metric_label, format_value(row[variable], unit, digits))
        st.markdown("**Other indicators**" if swiss_snapshot else f"**Indicators for {year}**")
        if swiss_snapshot:
            st.write(f"Population: **{format_value(row['population'], '', 0)}**")
        for field, (label, unit, digits) in labels.items():
            if field != variable:
                st.write(f"{label}: **{format_value(row[field], unit, digits)}**")
        if swiss_snapshot:
            st.caption(
                CANTON_DENSITY_NOTE if by_canton
                else "Population density uses 2019 population and 2016 land area."
            )
            count = row["n_votes"]
            if pd.notna(count) and count > 0:
                st.caption(
                    f"Turnout is based on {int(count)} federal ballot measures ({SWISS_TURNOUT_PERIOD})."
                )


def show_indicator_history(
    values: pd.Series,
    municipality_id: int | None,
    municipality: str,
    indicator: tuple[str, str, int],
    years: list[int],
    selected_year: int,
) -> None:
    with st.container(border=True, key="zurich-indicator-history"):
        if municipality_id is None:
            st.subheader("Indicator over time")
            st.caption("Select a municipality on the map to see its time series.")
            return

        label, unit, digits = indicator
        st.subheader(f"{municipality} · {label}")
        local = values[values.index.get_level_values("GDENR") == municipality_id]
        local = local.droplevel("GDENR").reindex(years)
        if local.isna().all():
            st.caption("No data are available for this municipality in the displayed period.")
            return

        # Start a new line segment after any missing observation.
        data = pd.DataFrame({
            "year": years,
            "value": local.to_numpy(),
            "segment": local.isna().cumsum().to_numpy(),
            "display_value": [format_value(value, unit, digits) for value in local],
        })
        x = {
            "field": "year", "type": "quantitative", "title": "Year",
            "scale": {"domain": [years[0], years[-1]], "nice": False, "zero": False},
            "axis": {"format": "d", "tickMinStep": 1},
        }
        y = {
            "field": "value", "type": "quantitative", "title": unit,
            "scale": {"zero": False},
        }
        tooltip = [
            {"field": "year", "type": "quantitative", "title": "Year", "format": "d"},
            {"field": "display_value", "type": "nominal", "title": label},
        ]
        st.vega_lite_chart(
            spec={
                "description": f"{label} by year in {municipality}.",
                "data": {"name": "municipality_history"},
                "datasets": {"municipality_history": data},
                "params": [{"name": "map_year", "value": selected_year}],
                "encoding": {"x": x},
                "layer": [
                    {
                        "transform": [{"filter": "datum.year === map_year"}],
                        "mark": {"type": "rule", "color": "#aab2bf", "strokeDash": [4, 4]},
                    },
                    {
                        "transform": [{"filter": "isValid(datum.value)"}],
                        "mark": {"type": "line", "point": {"filled": True, "size": 28}},
                        "encoding": {
                            "y": y,
                            "detail": {"field": "segment", "type": "nominal"},
                            "tooltip": tooltip,
                        },
                    },
                    {
                        "transform": [{"filter": "datum.year === map_year && isValid(datum.value)"}],
                        "mark": {"type": "circle", "color": "#ff4b4b", "size": 100},
                        "encoding": {"y": y, "tooltip": tooltip},
                    },
                ],
            },
            key="zuerich_indicator_history",
            width="stretch",
            height=250,
        )


def map_colors(values: pd.Series, transform, low: float, high: float) -> list[float]:
    span = high - low
    colors = (
        (values.map(transform, na_action="ignore") - low) / span
        if span
        else values.where(values.isna(), 0.5)
    )
    return colors.fillna(-1).tolist()


def consecutive_years(values: pd.Series) -> list[int]:
    years = sorted(values.dropna().index.get_level_values("year").unique().tolist())
    if not years:
        return []
    # Pick the longest annual run, favouring the more recent one in a tie.
    starts = [
        0,
        *[
            i
            for i, (previous, current) in enumerate(zip(years, years[1:]), start=1)
            if current != previous + 1
        ],
    ]
    start, end = max(
        zip(starts, [*starts[1:], len(years)]),
        key=lambda run: (run[1] - run[0], run[1]),
    )
    return years[start:end]


def reset_year_scrubber(scope: str) -> None:
    state = st.session_state
    key = f"{scope}_scrubber_revision"
    state[key] = state.get(key, 0) + 1
    state.pop(f"{scope}_scrubber_anchor", None)


def current_year(scope: str, years: list[int]) -> int:
    year_key = f"{scope}_year"
    previous = st.session_state.get(year_key, YEAR)
    year = min(years, key=lambda candidate: abs(candidate - previous))
    st.session_state[year_key] = year
    return year


def show_live_year_scrubber(
    scope: str,
    variable: str,
    years: list[int],
    year: int,
    *,
    playing: bool,
) -> None:
    state = st.session_state
    revision = state.get(f"{scope}_scrubber_revision", 0)
    chart_key = f"{scope}_{variable}_scrub_{revision}"
    anchor = state.setdefault(f"{scope}_scrubber_anchor", year)
    last_year = years[-1]
    range_event = "[event.target.name === 'timeline_year']"
    slider = {
        "name": "timeline_year",
        "value": anchor,
        "bind": {
            "input": "range",
            "min": years[0],
            "max": last_year,
            "step": 1,
            "name": "Timeline",
        },
    }
    signals = []
    finished = "false"
    if playing:
        # Vega keeps the native range input and runs the timer in the browser.
        # Hold playback while the pointer is down, even outside the slider track.
        signals = [
            {
                "name": "dragging",
                "value": False,
                "on": [
                    {"events": f"window:pointerdown{range_event}", "update": "true"},
                    {
                        "events": "window:pointerup, window:pointercancel, window:blur",
                        "update": "false",
                    },
                ],
            },
            {
                "name": "last_interaction",
                "init": "now()",
                "on": [
                    {"events": {"signal": "dragging"}, "update": "now()"},
                    {"events": f"window:keydown{range_event}", "update": "now()"},
                ],
            },
            {
                "name": "playback_tick",
                "init": "now()",
                "on": [
                    {
                        "events": {"type": "timer", "throttle": 40},
                        "update": f"!dragging && now() - max(last_interaction, playback_tick) >= {PLAY_INTERVAL_MS}"
                        " ? now() : playback_tick",
                    }
                ],
            },
        ]
        slider["on"] = [
            {
                "events": {"signal": "playback_tick"},
                "update": f"min(timeline_year + 1, {last_year})",
            }
        ]
        finished = f"!dragging && timeline_year === {last_year}"

    spec = {
        "$schema": "https://vega.github.io/schema/vega/v6.json",
        "height": 1,
        "padding": {"bottom": 0},
        # The Streamlit chart widget registers the Vega signal as a selection.
        "params": [
            {"name": "scrub_year", "select": {"type": "point", "fields": ["year"]}}
        ],
        "signals": [
            *signals,
            slider,
            {
                "name": "scrub_year",
                "update": f"{{year: [timeline_year], finished: [{finished}]}}",
            },
        ],
    }

    def select_year() -> None:
        selection = state[chart_key].selection.get("scrub_year", {})
        selected_years = selection.get("year", [])
        if selected_years and selected_years[-1] in years:
            state[f"{scope}_year"] = selected_years[-1]
        if playing and selection.get("finished") == [True]:
            state[f"{scope}_playing"] = False
            reset_year_scrubber(scope)

    st.html("""
    <style>
    .st-key-atlas-year-slider .vega-bind label {
        display: flex;
        align-items: center;
        gap: .75rem;
        width: 100%;
    }
    .st-key-atlas-year-slider input[type="range"] {
        flex: 1;
        min-width: 0;
        accent-color: #ff4b4b;
    }
    </style>
    """)
    with st.container(key="atlas-year-slider"):
        st.vega_lite_chart(
            spec=spec,
            key=chart_key,
            width="stretch",
            on_select=select_year,
            selection_mode="scrub_year",
        )


def show_year_controls(scope: str, variable: str, years: list[int], year: int) -> None:
    state = st.session_state
    year_key = f"{scope}_year"
    playing_key = f"{scope}_playing"
    playing = state.get(playing_key, False)
    input_key = f"{scope}_{variable}_year_input"

    def enter_year() -> None:
        state[year_key] = state[input_key]
        reset_year_scrubber(scope)

    def toggle_playback() -> None:
        if not playing and state[year_key] == years[-1]:
            state[year_key] = years[0]
        state[playing_key] = not playing
        reset_year_scrubber(scope)

    with st.container(
        key="zurich-year-controls",
        horizontal=True,
        vertical_alignment="bottom",
        gap="small",
    ):
        if len(years) > 1:
            if state.get(input_key) != year:
                state[input_key] = year
            st.number_input(
                "Year",
                min_value=years[0],
                max_value=years[-1],
                step=1,
                width=110,
                key=input_key,
                on_change=enter_year,
            )
        else:
            st.caption(f"Year: {year}")
        st.button(
            "❚❚ Pause" if playing else "▶ Play",
            key=f"{scope}_playback",
            disabled=len(years) < 2,
            on_click=toggle_playback,
            width=84,
        )
        if len(years) > 1:
            show_live_year_scrubber(scope, variable, years, year, playing=playing)


def show_pydeck_map(
    features: list[dict],
    municipalities: pd.DataFrame,
    scope: str,
    variable: str,
    year: int,
    *,
    by_canton: bool,
) -> int | None:
    area_id = "kantonsnummer" if by_canton else "bfs_nummer"
    layer_id = "cantons" if by_canton else "municipalities"
    start, end = (bytes.fromhex(colour.lstrip("#")) for colour in MAP_GRADIENT)
    paint = municipalities[["color_value", "display_value"]].to_dict("index")
    feature_data = []
    for feature in features:
        props = feature["properties"]
        number = props[area_id]
        color = paint[number]["color_value"]
        rgb = (
            MISSING_COLOR
            if color == -1
            else [round(a + (b - a) * color) for a, b in zip(start, end)]
        )
        feature_data.append(
            {
                **feature,
                "properties": {
                    **props,
                    "fill": list(rgb),
                    "display_value": paint[number]["display_value"],
                },
            }
        )

    # pydeck needs quoted strings for literal values such as the line width unit.
    layer = pdk.Layer(
        "GeoJsonLayer",
        feature_data,
        id=layer_id,
        pickable=True,
        get_fill_color="properties.fill",
        update_triggers={"getFillColor": [variable, year]},
        get_line_color=[99, 122, 141, 230],
        get_line_width=0.75,
        line_width_units="'pixels'",
        line_width_min_pixels=0.75,
    )
    view = (
        pdk.ViewState(longitude=8.67, latitude=47.427, zoom=7.75)
        if scope == "zuerich"
        else pdk.ViewState(longitude=8.2, latitude=46.86, zoom=6.35)
    )
    tooltip = "{name}\n{display_value}"
    if scope == "schweiz" and variable == "turnout":
        tooltip = f"{{name}}\n{INDICATORS[variable][0]}: {{display_value}}"
    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view,
        map_provider=None,
        tooltip={"text": tooltip},
    )
    event = st.pydeck_chart(
        deck,
        height="stretch" if scope == "zuerich" else MAP_HEIGHT,
        key=f"{scope}_cantons_pydeck_selection" if by_canton else f"{scope}_pydeck_selection",
        on_select="rerun",
        selection_mode="single-object",
    )
    selection = event.selection.objects.get(layer_id, [])
    return int(selection[0]["properties"][area_id]) if selection else None


def render_municipality_map(*, zurich_only: bool) -> None:
    try:
        features = load_municipal_features(zurich_only=zurich_only)
        panel = load_zurich_panel() if zurich_only else None
        indicators = panel if panel is not None else load_swiss_indicators()
    except FileNotFoundError as error:
        missing_file = Path(error.filename).name if error.filename else "unknown"
        st.error(
            f"The map could not load because a project file is missing: {missing_file}"
        )
        return

    scope = "zuerich" if zurich_only else "schweiz"
    labels = ZURICH_INDICATORS if zurich_only else INDICATORS
    st.fragment(render_map)(
        features, indicators, scope, labels, zurich_only=zurich_only
    )


def render_map(
    features: list[dict],
    indicators: pd.DataFrame,
    scope: str,
    labels: dict,
    *,
    zurich_only: bool,
) -> None:
    by_canton = False
    controls = nullcontext() if zurich_only else st.container(
        horizontal=True, vertical_alignment="bottom", gap="medium"
    )
    with controls:
        variable = st.selectbox(
            "Indicator",
            options=list(labels),
            format_func=lambda field: labels[field][0],
            key=f"{scope}_indicator",
            width=390,
            on_change=reset_year_scrubber if zurich_only else None,
            args=(scope,) if zurich_only else None,
        )
        if not zurich_only:
            by_canton = st.segmented_control(
                "Map level",
                ("Municipalities", "Cantons"),
                default="Municipalities",
                required=True,
                label_visibility="collapsed",
                key="schweiz_map_level",
            ) == "Cantons"
    if by_canton:
        try:
            features, indicators = load_canton_map()
        except FileNotFoundError:
            st.error("The canton map could not load because its project data are missing.")
            return
    area_id = "kantonsnummer" if by_canton else "bfs_nummer"
    _, unit, digits = labels[variable]
    values = indicators[variable]
    is_density = variable == "population_density"
    municipalities = (
        pd.DataFrame(feature["properties"] for feature in features)
        .drop_duplicates(subset=area_id)
        .set_index(area_id)
    )
    if zurich_only:
        years = consecutive_years(values)
        if not years:
            st.info("No annual data are available for this indicator.")
            return
        year = current_year(scope, years)
        municipalities["canton"] = "Zurich"
        municipalities = municipalities.join(indicators.loc[year])
        values = values[values.index.get_level_values("year").isin(years)]
        has_missing = values.isna().any() or len(values) < len(municipalities) * len(
            years
        )
    else:
        municipalities = municipalities.join(indicators)
        year = YEAR
        has_missing = municipalities[variable].isna().any()

    local_values = municipalities[variable]
    # Fix the scale across the entire period, so colours remain comparable between years.
    transform = log1p if is_density else float
    valid = values.dropna()
    low = 0.0 if is_density or valid.empty else transform(valid.min())
    high = low if valid.empty else transform(valid.max())
    municipalities["color_value"] = map_colors(local_values, transform, low, high)
    municipalities["display_value"] = [
        format_value(value, unit, digits) for value in local_values
    ]

    chart_key = f"{scope}_map"
    map_column, details = st.columns([2, 1], gap="medium")
    with map_column:
        with st.container(
            key=chart_key, height=ZURICH_MAP_HEIGHT if zurich_only else "content"
        ):
            clicked_id = show_pydeck_map(
                features, municipalities, scope, variable, year, by_canton=by_canton
            )
        selected_id = clicked_id if clicked_id in municipalities.index else None
        if zurich_only:
            show_year_controls(scope, variable, years, year)
        show_legend(
            low,
            high,
            unit,
            0 if is_density else digits,
            logarithmic=is_density,
            has_missing=has_missing,
        )
        if zurich_only:
            st.caption(
                "The colour scale is fixed across the years shown. Municipal boundaries are from 2026."
            )
        elif by_canton:
            st.caption(
                "Historical BFS data on swisstopo canton boundaries as of 1 January 2026."
            )
            if is_density:
                st.caption(CANTON_DENSITY_NOTE)
            elif variable == "social_assistance_rate":
                st.caption("2019 social assistance recipients per 100 permanent residents at the end of 2018.")
                if municipalities.loc[[2, 26], variable].notna().all():
                    st.caption("Bern and Jura are estimates adjusted for Moutier's transfer.")
        elif is_density:
            st.caption("Population density uses 2019 population and 2016 land area.")
    with details:
        render_area_profile(
            municipalities,
            selected_id,
            variable,
            labels,
            year,
            swiss_snapshot=not zurich_only,
            by_canton=by_canton,
        )

    if zurich_only:
        municipality = municipalities.at[selected_id, "name"] if selected_id is not None else ""
        show_indicator_history(values, selected_id, municipality, labels[variable], years, year)
