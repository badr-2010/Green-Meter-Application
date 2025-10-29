
# green_meter_app.py
# Streamlit "Green Meter" app: Track and visualize CO2e emissions for a logistics company
# Run:  streamlit run green_meter_app.py

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Green Meter App", layout="wide")

# -----------------------------
# Constants (Emission Factors)
# -----------------------------
EF = {
    "cars_kg_per_km": 0.18,
    "trucks_kg_per_km": 0.90,
    "buses_kg_per_km": 1.10,
    "forklifts_kg_per_hour": 4.0,
    "planes_kg_per_hour": 9000.0,
    "electricity_kg_per_kwh": 0.42,
    "heating_kg_per_kwhth": 0.20,
    # EV saving assumption for cars: EV emits 70% less than ICE
    "ev_saving_fraction": 0.70,
}

CATEGORIES = [
    "Cars",
    "Trucks",
    "Buses",
    "Forklifts",
    "Cargo Planes",
    "Office Lighting",
    "Heating",
    "Cooling (A/C)",
    "Computing (IT)",
    "Subcontractors",
]

# -----------------------------
# Helpers
# -----------------------------
def tons(kg: float) -> float:
    return kg / 1000.0

def calculate_emissions(activity, sliders):
    """Return baseline & optimized emissions per category + totals."""
    results_baseline = {}
    results_optimized = {}

    # Cars
    cars_kg_baseline = activity["cars_km"] * EF["cars_kg_per_km"]
    cars_tons_baseline = tons(cars_kg_baseline)
    # Optimized with EV share & KM reduction
    ev = sliders["ev_share_pct"] / 100.0
    kmred = sliders["km_reduction_pct"] / 100.0
    car_multiplier = (1 - EF["ev_saving_fraction"] * ev) * (1 - kmred)
    cars_tons_opt = tons(activity["cars_km"] * EF["cars_kg_per_km"] * car_multiplier)

    results_baseline["Cars"] = cars_tons_baseline
    results_optimized["Cars"] = cars_tons_opt

    # Trucks
    trucks_tons = tons(activity["trucks_km"] * EF["trucks_kg_per_km"])
    results_baseline["Trucks"] = trucks_tons
    results_optimized["Trucks"] = trucks_tons

    # Buses
    buses_tons = tons(activity["buses_km"] * EF["buses_kg_per_km"])
    results_baseline["Buses"] = buses_tons
    results_optimized["Buses"] = buses_tons

    # Forklifts
    forklifts_tons = tons(activity["forklift_hours"] * EF["forklifts_kg_per_hour"])
    results_baseline["Forklifts"] = forklifts_tons
    results_optimized["Forklifts"] = forklifts_tons

    # Cargo Planes
    planes_tons_baseline = tons(activity["plane_hours"] * EF["planes_kg_per_hour"])
    plane_load = sliders["plane_load_factor_pct"] / 100.0
    planes_tons_opt = tons(activity["plane_hours"] * EF["planes_kg_per_hour"] * plane_load)
    results_baseline["Cargo Planes"] = planes_tons_baseline
    results_optimized["Cargo Planes"] = planes_tons_opt

    # Office Lighting (electricity)
    lighting_tons = tons(activity["lighting_kwh"] * EF["electricity_kg_per_kwh"])
    results_baseline["Office Lighting"] = lighting_tons
    results_optimized["Office Lighting"] = lighting_tons

    # Heating (thermal energy)
    heating_tons = tons(activity["heating_kwhth"] * EF["heating_kg_per_kwhth"])
    results_baseline["Heating"] = heating_tons
    results_optimized["Heating"] = heating_tons

    # Cooling (A/C) electricity
    cooling_tons = tons(activity["cooling_kwh"] * EF["electricity_kg_per_kwh"])
    results_baseline["Cooling (A/C)"] = cooling_tons
    results_optimized["Cooling (A/C)"] = cooling_tons

    # Computing (IT) electricity
    computing_tons = tons(activity["computing_kwh"] * EF["electricity_kg_per_kwh"])
    results_baseline["Computing (IT)"] = computing_tons
    results_optimized["Computing (IT)"] = computing_tons

    # Subcontractors (enter tons directly; sum if list)
    subs_tons = sum([v for v in activity["subcontractor_tons"] if v is not None])
    results_baseline["Subcontractors"] = subs_tons
    results_optimized["Subcontractors"] = subs_tons

    # Totals
    total_baseline = sum(results_baseline.values())
    total_optimized = sum(results_optimized.values())

    return results_baseline, results_optimized, total_baseline, total_optimized

def format_tons(x):
    return float(f"{x:.1f}")

def load_sample():
    st.session_state.activity = dict(
        cars_km=250_000,
        trucks_km=120_000,
        buses_km=20_000,
        forklift_hours=9_800,
        plane_hours=480,
        lighting_kwh=1_200_000,
        heating_kwhth=950_000,
        cooling_kwh=1_100_000,
        computing_kwh=950_000,
        subcontractor_tons=[120.0, 95.0, 45.0],
    )
    st.session_state.sliders = dict(
        ev_share_pct=30.0,
        km_reduction_pct=10.0,
        plane_load_factor_pct=80.0,
    )

def reset_all():
    st.session_state.activity = dict(
        cars_km=0.0, trucks_km=0.0, buses_km=0.0, forklift_hours=0.0,
        plane_hours=0.0, lighting_kwh=0.0, heating_kwhth=0.0,
        cooling_kwh=0.0, computing_kwh=0.0,
        subcontractor_tons=[0.0, 0.0, 0.0],
    )
    st.session_state.sliders = dict(
        ev_share_pct=0.0, km_reduction_pct=0.0, plane_load_factor_pct=100.0
    )
    st.session_state.trigger_calc = False

def ensure_state():
    if "activity" not in st.session_state or "sliders" not in st.session_state:
        reset_all()
    if "trigger_calc" not in st.session_state:
        st.session_state.trigger_calc = False

ensure_state()

# -----------------------------
# Header & Actions
# -----------------------------
col_a, col_b, col_c = st.columns([1, 1, 1])
with col_a:
    st.title("🌿 Green Meter App")
with col_b:
    if st.button("Load Sample Data"):
        load_sample()
with col_c:
    if st.button("Reset"):
        reset_all()

st.markdown("---")

# -----------------------------
# Sidebar Inputs
# -----------------------------
st.sidebar.header("Inputs • Activity Data (per year)")
act = st.session_state.activity
sld = st.session_state.sliders

act["cars_km"] = st.sidebar.number_input("Cars — distance (km/year)", min_value=0.0, value=float(act["cars_km"]), step=1000.0)
act["trucks_km"] = st.sidebar.number_input("Trucks — distance (km/year)", min_value=0.0, value=float(act["trucks_km"]), step=1000.0)
act["buses_km"] = st.sidebar.number_input("Buses — distance (km/year)", min_value=0.0, value=float(act["buses_km"]), step=1000.0)
act["forklift_hours"] = st.sidebar.number_input("Forklifts — operating time (hours/year)", min_value=0.0, value=float(act["forklift_hours"]), step=100.0)
act["plane_hours"] = st.sidebar.number_input("Cargo planes — flight time (hours/year)", min_value=0.0, value=float(act["plane_hours"]), step=10.0)

st.sidebar.markdown("---")
act["lighting_kwh"] = st.sidebar.number_input("Office lighting — electricity (kWh/year)", min_value=0.0, value=float(act["lighting_kwh"]), step=10_000.0)
act["heating_kwhth"] = st.sidebar.number_input("Heating — thermal energy (kWh-th/year)", min_value=0.0, value=float(act["heating_kwhth"]), step=10_000.0)
act["cooling_kwh"] = st.sidebar.number_input("Cooling (A/C) — electricity (kWh/year)", min_value=0.0, value=float(act["cooling_kwh"]), step=10_000.0)
act["computing_kwh"] = st.sidebar.number_input("Computing (IT) — electricity (kWh/year)", min_value=0.0, value=float(act["computing_kwh"]), step=10_000.0)

st.sidebar.markdown("---")
st.sidebar.subheader("Subcontractors — estimated tons CO₂e (year)")
sub1 = st.sidebar.number_input("Subcontractor #1 (tons)", min_value=0.0, value=float(act["subcontractor_tons"][0]), step=10.0)
sub2 = st.sidebar.number_input("Subcontractor #2 (tons)", min_value=0.0, value=float(act["subcontractor_tons"][1]), step=10.0)
sub3 = st.sidebar.number_input("Subcontractor #3 (tons)", min_value=0.0, value=float(act["subcontractor_tons"][2]), step=10.0)
act["subcontractor_tons"] = [sub1, sub2, sub3]

st.sidebar.markdown("---")
st.sidebar.header("Adjustments • Sliders (Optimized scenario)")
sld["ev_share_pct"] = st.sidebar.slider("EV Share for Cars (%)", 0.0, 100.0, float(sld["ev_share_pct"]), 1.0)
sld["km_reduction_pct"] = st.sidebar.slider("KM Reduction for Cars (%)", 0.0, 100.0, float(sld["km_reduction_pct"]), 1.0)
sld["plane_load_factor_pct"] = st.sidebar.slider("Plane Load Factor (%)", 0.0, 100.0, float(sld["plane_load_factor_pct"]), 1.0)

# Calculate button
if st.sidebar.button("Calculate"):
    st.session_state.trigger_calc = True

# -----------------------------
# Main: Results & Charts
# -----------------------------
if st.session_state.trigger_calc:
    baseline, optimized, total_baseline, total_optimized = calculate_emissions(act, sld)

    # Display totals
    met1, met2 = st.columns(2)
    met1.metric("Baseline total (tons CO₂e)", f"{format_tons(total_baseline):,.1f}")
    met2.metric("Optimized total (tons CO₂e)", f"{format_tons(total_optimized):,.1f}")

    # Build DataFrame for tables / charts
    df = pd.DataFrame({
        "Category": CATEGORIES,
        "Baseline (tons CO₂e)": [format_tons(baseline[c]) for c in CATEGORIES],
        "Optimized (tons CO₂e)": [format_tons(optimized[c]) for c in CATEGORIES],
    })

    # Pie: share by category (Optimized)
    pie_df = df[df["Optimized (tons CO₂e)"] > 0].copy()
    if pie_df.empty:
        pie_fig = px.pie(values=[1], names=["No data"], title="Emission Share by Category (Optimized)")
    else:
        pie_fig = px.pie(pie_df, values="Optimized (tons CO₂e)", names="Category",
                         title="Emission Share by Category (Optimized)", hole=0.0)
        pie_fig.update_traces(textposition='inside', textinfo='percent+label')

    # Bar: baseline vs optimized totals
    bar_df = pd.DataFrame({
        "Scenario": ["Baseline", "Optimized"],
        "Tons CO₂e": [format_tons(total_baseline), format_tons(total_optimized)],
    })
    bar_fig = px.bar(bar_df, x="Scenario", y="Tons CO₂e", title="Total Emissions — Baseline vs Optimized")

    col1, col2 = st.columns([1.2, 1])
    with col1:
        st.plotly_chart(pie_fig, use_container_width=True)
    with col2:
        st.plotly_chart(bar_fig, use_container_width=True)

    st.markdown("### Detailed Results")
    st.dataframe(df, use_container_width=True)

else:
    st.info("Use the sidebar to enter activity data and click **Calculate** to see results. Or click **Load Sample Data** first.")

# -----------------------------
# Assumptions & Notes
# -----------------------------
with st.expander("Assumptions & Emission Factors"):
    st.markdown(
        "- Base formula: Emissions (kg CO2e) = Activity Data × Emission Factor. Tons CO2e = kg ÷ 1000.\n"
        "- Cars: 0.18 kg/km. Optimized applies EV share (EV emits 70% less than ICE) and KM reduction.\n"
        "- Trucks: 0.90 kg/km. Buses: 1.10 kg/km. Forklifts: 4.0 kg/hour.\n"
        "- Cargo Planes: 9,000 kg/hour × Load Factor (%) in optimized scenario.\n"
        "- Electricity (lighting, cooling, computing): 0.42 kg/kWh. Heating (thermal): 0.20 kg/kWh-th.\n"
        "- Subcontractors: entered directly in tons CO2e and summed.\n"
        "- Sliders affect only the optimized scenario."
    )

st.caption("© Green Meter App — Example implementation for demonstration and planning purposes.")
