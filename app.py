import streamlit as st
import pandas as pd
import altair as alt

# ------------------
# Load and prepare data
# ------------------
@st.cache_data
def load_data():
    df = pd.read_csv("yearly_deaths_by_clinic.csv")

    # Normalize column names: lowercase + strip spaces
    df.columns = df.columns.str.strip().str.lower()

    # Try to detect the relevant columns even if names are slightly different
    def find_col(keyword):
        for c in df.columns:
            if keyword in c:
                return c
        return None

    year_col = find_col("year")
    birth_col = find_col("birth")
    death_col = find_col("death")
    clinic_col = find_col("clinic")

    missing = [name for name, col in [
        ("year", year_col),
        ("births", birth_col),
        ("deaths", death_col),
        ("clinic", clinic_col),
    ] if col is None]

    if missing:
        st.error(
            f"Could not find expected columns: {missing}. "
            f"Columns in your CSV are: {list(df.columns)}"
        )
        st.stop()

    # Standardize column names for the rest of the app
    df = df.rename(columns={
        year_col: "year",
        birth_col: "births",
        death_col: "deaths",
        clinic_col: "clinic"
    })

    # Compute mortality rate (deaths per 100 births)
    df["mortality_rate"] = df["deaths"] / df["births"] * 100

    return df

df = load_data()

handwashing_year = 1847
year_min, year_max = int(df["year"].min()), int(df["year"].max())
clinics = df["clinic"].unique().tolist()

# ------------------
# App title & description
# ------------------
st.title("Semmelweis and the Discovery of Handwashing")

st.write(
    """
    This app explores yearly births and deaths from two maternity clinics in Vienna. 
    These data helped Dr. Ignaz Semmelweis show that introducing handwashing dramatically 
    reduced maternal deaths.
    """
)

# ------------------
# Sidebar filters
# ------------------
st.sidebar.header("Filters")

selected_clinics = st.sidebar.multiselect(
    "Select clinic(s):",
    options=clinics,
    default=clinics
)

selected_year_range = st.sidebar.slider(
    "Year range:",
    min_value=year_min,
    max_value=year_max,
    value=(year_min, year_max),
    step=1
)

# Filter data
filtered = df[
    df["clinic"].isin(selected_clinics)
    & df["year"].between(selected_year_range[0], selected_year_range[1])
].copy()

# ------------------
# Visualization 1: Mortality rate over time
# ------------------
st.subheader("Mortality rate over time (deaths per 100 births)")

if filtered.empty:
    st.warning("No data for the selected filters. Try choosing more clinics or a wider year range.")
else:
    # Line chart of mortality rate by clinic
    line_chart = (
        alt.Chart(filtered)
        .mark_line(point=True)
        .encode(
            x=alt.X("year:Q", title="Year"),
            y=alt.Y("mortality_rate:Q", title="Deaths per 100 births"),
            color=alt.Color("clinic:N", title="Clinic"),
            tooltip=[
                alt.Tooltip("year:Q", title="Year"),
                alt.Tooltip("clinic:N", title="Clinic"),
                alt.Tooltip("births:Q", title="Births"),
                alt.Tooltip("deaths:Q", title="Deaths"),
                alt.Tooltip("mortality_rate:Q", format=".2f", title="Deaths per 100 births")
            ]
        )
    )

    # Vertical rule for handwashing introduction
    rule = (
        alt.Chart(pd.DataFrame({"year": [handwashing_year]}))
        .mark_rule(strokeDash=[4, 4])
        .encode(
            x="year:Q"
        )
    )

    # Text label for the handwashing year
    max_rate = float(filtered["mortality_rate"].max())
    text_label = (
        alt.Chart(pd.DataFrame({"year": [handwashing_year], "y": [max_rate]}))
        .mark_text(dy=-10)
        .encode(
            x="year:Q",
            y=alt.Y("y:Q"),
            text=alt.value("Handwashing introduced (1847)")
        )
    )

    st.altair_chart((line_chart + rule + text_label).interactive(), use_container_width=True)

# ------------------
# Visualization 2: Births and deaths by clinic and year
# ------------------
st.subheader("Births and deaths by clinic and year")

if filtered.empty:
    st.info("Adjust the filters to see births and deaths by clinic and year.")
else:
    bars = (
        alt.Chart(filtered)
        .transform_fold(
            ["births", "deaths"],
            as_=["measure", "count"]   # <- new columns created by the fold
        )
        .mark_bar()
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("count:Q", title="Number of births/deaths"),
            color=alt.Color("measure:N", title="Measure"),
            column=alt.Column("clinic:N", title="Clinic"),
            tooltip=[
                alt.Tooltip("year:Q", title="Year"),
                alt.Tooltip("clinic:N", title="Clinic"),
                alt.Tooltip("measure:N", title="Measure"),
                alt.Tooltip("count:Q", title="Count")
            ]
        )
    )

    st.altair_chart(bars, use_container_width=True)

# ------------------
# Short explanation of findings
# ------------------
st.subheader("What the data suggests")

clinic1 = df[df["clinic"] == "clinic 1"].copy()
before = clinic1[clinic1["year"] < handwashing_year]["mortality_rate"].mean()
after = clinic1[clinic1["year"] >= handwashing_year]["mortality_rate"].mean()

st.write(
    f"""
    In Clinic 1, the average mortality rate drops from about **{before:.1f}** deaths per 100 births 
    before {handwashing_year} to about **{after:.1f}** deaths per 100 births after handwashing was introduced. 
    This sharp decline, along with already lower but still improving rates in Clinic 2, strongly supports Semmelweis’s 
    conclusion that handwashing greatly reduced maternal deaths.
    """
)


