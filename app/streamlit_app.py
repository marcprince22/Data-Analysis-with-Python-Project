import streamlit as st

from municipality_map import render_municipality_map
from swiss_findings import render_swiss_findings
from zurich_findings import render_zurich_findings


def show_placeholder(label: str) -> None:
    st.html(f'<div class="atlas-placeholder"><span>{label}</span></div>')


def overview() -> None:
    st.title("Municipality Atlas")
    st.markdown(
        "Our seminar project examines voter turnout in Swiss municipalities and how it relates "
        "to socioeconomic factors."
    )

    st.markdown(
        "Why does turnout in federal votes vary across Swiss municipalities? "
        "We look at this question in two ways. The Switzerland analysis compares "
        "municipalities across the country. The Zurich analysis follows the same "
        "municipalities over time.\n\n"
    )
    st.space("small")

    with st.container(border=True):
        chart, summary = st.columns([1, 6], gap="small", vertical_alignment="center")
        with chart:
            st.image("app/images/flag_switzerland.png", width=140)
        with summary:
            st.subheader("Switzerland")
            st.write(
                "Compare voter turnout across Swiss municipalities.\n\n"
                "Our regression uses average turnout in federal votes from 2015 "
                "to 2023. Turnout was about 20 percentage points higher in "
                "Schaffhausen, where voting is compulsory. Municipalities with "
                "more residents holding tertiary qualifications also tended to "
                "have higher turnout."
            )
            st.page_link(
                swiss_page, label="Explore Switzerland", icon=":material/arrow_forward:"
            )

    with st.container(border=True):
        chart, summary = st.columns([1, 6], gap="small", vertical_alignment="center")
        with chart:
            st.image("app/images/flag_zurich.png", width=140)
        with summary:
            st.subheader("Zurich")
            st.write(
                "Our regression follows the same municipalities from 2011 to 2022. "
                "Within municipalities, rising median income and a larger share "
                "of residents aged 65 or older relative to those aged 20–64 were "
                "associated with higher turnout. Rising population density was "
                "associated with lower turnout."
            )
            st.page_link(
                zurich_page, label="Explore Zurich", icon=":material/arrow_forward:"
            )


def region(name: str, *, zurich_only: bool = False) -> None:
    if zurich_only:
        with st.container(key="zurich-heading"):
            st.title(name)
    else:
        st.title(name)
    render_municipality_map(zurich_only=zurich_only)

    # Switzerland: EDA and regression results (see swiss_findings.py)
    if not zurich_only:
        render_swiss_findings()
        return

    render_zurich_findings()
    return

    st.header("Findings")
    for title, description, placeholder in (
        (
            "Distribution",
            "How is voter turnout distributed across municipalities?",
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor "
            "incididunt ut labore et dolore magna aliqua. Aenean eu leo quam. Pellentesque ornare "
            "sem lacinia quam venenatis vestibulum. Donec id elit non mi porta gravida at eget metus.",
        ),
        (
            "Municipality comparison",
            "How much does turnout vary between municipalities?",
            "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut "
            "aliquip ex ea commodo consequat. Integer posuere erat a ante venenatis dapibus posuere "
            "velit aliquet. Maecenas faucibus mollis interdum. Sed posuere consectetur est at lobortis.",
        ),
        (
            "Associations",
            "How does turnout relate to socioeconomic factors?",
            "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore "
            "eu fugiat nulla pariatur. Cras mattis consectetur purus sit amet fermentum. Praesent "
            "commodo cursus magna, vel scelerisque nisl consectetur et. Nullam id dolor id nibh ultricies.",
        ),
    ):
        with st.container(border=True):
            chart, explanation = st.columns(
                [1, 2], gap="medium", vertical_alignment="center"
            )
            with chart:
                show_placeholder(f"Chart · {title}")
            with explanation:
                st.subheader(title, anchor=False)
                st.markdown(f"{description}\n\n{placeholder}")


def switzerland() -> None:
    region("Switzerland")


def zurich() -> None:
    region("Zurich", zurich_only=True)


def data_sources() -> None:
    st.title("Where do our data come from?")
    st.write(
        "This page documents the sources, reference periods, and preparation of the data used in the app."
    )
    with st.container(border=True):
        st.subheader("Data sources")
        st.markdown(
            "- **Municipality boundaries** from swisstopo "
            "([swissBOUNDARIES3D, January 2026]"
            "(https://www.swisstopo.admin.ch/en/landscape-model-swissboundaries3d-update-20260101))\n"
            "- **Federal vote turnout** from the Federal Statistical Office (BFS) "
            "([municipality-level vote results](https://www.pxweb.bfs.admin.ch/pxweb/de/"
            "px-x-1703030000_101/px-x-1703030000_101/px-x-1703030000_101.px))\n"
            "- **Socioeconomic factors:** Federal Statistical Office (BFS), Regionalporträts 2021: "
            "Kennzahlen aller Gemeinden "
            "([opendata.swiss](https://opendata.swiss/de/dataset/regionalportrats-2021-kennzahlen-aller-gemeinden))\n"
            "- **Education:** Federal Statistical Office (BFS), Bildungsstand – Geodaten, 2023 "
            "([data.geo.admin.ch](https://data.geo.admin.ch/browser/index.html#/collections/ch.bfs.bildungsstand))\n"
            "- **Income:** Federal Tax Administration (ESTV), income distribution 2015 "
            "([estv.admin.ch](https://www.estv2.admin.ch/d/dokumentation/zahlen_fakten/karten/dbst/2015/grafiken_2015.php))\n"
            "- **Municipality mergers:** Federal Statistical Office (BFS), municipality correspondence tables"
        )

    with st.container(border=True):
        st.subheader("Download our data")
        st.write(
            "The cleaned data we used for the regression for Switzerland: one row per municipality "
            "(municipalities of 2026), with the average turnout 2015-2023 and the socioeconomic factors."
        )
        with open("data/clean_data/regression_data.csv") as file:
            st.download_button(
                "Download regression data (CSV)",
                data=file.read(),
                file_name="regression_data.csv",
                mime="text/csv",
            )


st.set_page_config(page_title="Municipality Atlas", layout="wide")

swiss_page = st.Page(switzerland, title="Switzerland", url_path="schweiz")
zurich_page = st.Page(zurich, title="Zurich", url_path="zuerich")
current_page = st.navigation(
    [
        st.Page(overview, title="Overview", default=True),
        swiss_page,
        zurich_page,
        st.Page(data_sources, title="Data", url_path="daten"),
    ],
    position="top",
)

st.html("""
<style>
/* Balance the space on either side of Streamlit's top navigation. */
@media (min-width: 640px) {
    [data-testid="stToolbar"] > div {
        display: grid;
        grid-template-columns: 8rem minmax(0, 1fr) 8rem;
    }
    [data-testid="stToolbar"] > div > :nth-child(2) {
        justify-content: center;
    }
    :is(.st-key-zurich-heading, .st-key-zuerich_indicator) {
        margin-inline-start: 3rem;
        max-width: calc(100% - 3rem);
    }
}
[data-testid="stMainBlockContainer"]:has(.st-key-zurich-heading) {
    --zurich-map-height: clamp(265px, calc(100dvh - 385px), 440px);
    padding-top: 5rem;
}
@media (min-width: 640px) {
    [data-testid="stLayoutWrapper"]:has(> .st-key-zurich-profile) {
        flex-grow: 1;
    }
    .st-key-zurich-profile {
        min-height: var(--zurich-map-height);
    }
}
.st-key-zurich-heading h1 {
    font-size: 2rem;
    padding-block: .35rem;
}
/* Reserve space above and below the map for the title and playback controls. */
[data-testid="stLayoutWrapper"]:has(> .st-key-zuerich_map) {
    flex-basis: var(--zurich-map-height) !important;
    min-height: 0;
}
.st-key-zuerich_map {
    min-height: 0 !important;
    max-height: var(--zurich-map-height);
    height: var(--zurich-map-height) !important;
    padding: 0 !important;
    border: 0;
    overflow: visible !important;
}
@media (max-width: 940px) {
    /* Keep the toolbar clear of the indicator on narrow screens. */
    .st-key-zuerich_map [data-testid="stElementToolbar"] {
        translate: 0 2.25rem;
        z-index: 2;
    }
}
.st-key-zurich-profile h3 {
    font-size: 1.15rem;
}
.st-key-atlas-year-slider [data-testid="stVegaLiteChart"] svg {
    display: none;
}
.st-key-zurich-year-controls [data-testid="stLayoutWrapper"]:has(> .st-key-atlas-year-slider) {
    flex: 1 1 16rem !important;
}
.st-key-atlas-year-slider .vega-bindings {
    padding-block: 0 !important;
}
.st-key-atlas-year-slider .vega-bind {
    min-height: 2.5rem;
}
.atlas-placeholder {
    display: grid;
    place-items: center;
    min-height: 7rem;
    padding: 1rem;
    border: 1px dashed color-mix(in srgb, currentColor 25%, transparent);
    border-radius: .75rem;
    background: color-mix(in srgb, #398779 10%, transparent);
    text-align: center;
}
</style>
""")

with st.container(horizontal=True, horizontal_alignment="center"):
    width = 1250 if current_page.url_path in {"schweiz", "zuerich"} else 1100
    with st.container(width=width):
        current_page.run()
