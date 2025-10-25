import streamlit as st
import math

# --- Constants ---

# Resistivity (rho) in Ohm-meters (Ω·m)
RHO_COPPER = 1.68e-8
RHO_ALUMINUM = 2.65e-8

# --- Data Tables ---
# These tables are simplified approximations for common conditions (e.g., single-phase, 
# copper, common insulation like THHN). Real-world ampacity is complex and
# depends on insulation type, ambient temp, and bundling.
# ALWAYS CONSULT A QUALIFIED ELECTRICIAN AND LOCAL CODES.

# --- AWG (American Wire Gauge) Data ---
# Ordered from thinnest to thickest
AWG_DATA = {
    "24": {"mm2": 0.205, "ampacity_cu": 3.5},
    "22": {"mm2": 0.326, "ampacity_cu": 7.0},
    "20": {"mm2": 0.518, "ampacity_cu": 11.0},
    "18": {"mm2": 0.823, "ampacity_cu": 16.0},
    "16": {"mm2": 1.31, "ampacity_cu": 22.0},
    "14": {"mm2": 2.08, "ampacity_cu": 25.0}, # Common 15A household
    "12": {"mm2": 3.31, "ampacity_cu": 30.0}, # Common 20A household
    "10": {"mm2": 5.26, "ampacity_cu": 40.0}, # Dryer, A/C
    "8": {"mm2": 8.37, "ampacity_cu": 55.0}, # Range
    "6": {"mm2": 13.3, "ampacity_cu": 75.0},
    "4": {"mm2": 21.15, "ampacity_cu": 95.0},
    "2": {"mm2": 33.6, "ampacity_cu": 130.0},
    "1": {"mm2": 42.4, "ampacity_cu": 150.0},
    "1/0 (0)": {"mm2": 53.5, "ampacity_cu": 170.0},
    "2/0 (00)": {"mm2": 67.4, "ampacity_cu": 195.0},
    "3/0 (000)": {"mm2": 85.0, "ampacity_cu": 225.0},
    "4/0 (0000)": {"mm2": 107.2, "ampacity_cu": 260.0},
}
# Create a reverse lookup (mm2 to AWG) for comparison
AWG_SIZES_ORDERED = list(AWG_DATA.keys()) # Already ordered thinnest to thickest

# --- Metric (IEC 60228) Data ---
# Ordered from thinnest to thickest
METRIC_DATA = {
    "0.5": {"ampacity_cu": 11.0},
    "0.75": {"ampacity_cu": 15.0},
    "1.0": {"ampacity_cu": 17.5},
    "1.5": {"ampacity_cu": 24.0}, # Common lighting
    "2.5": {"ampacity_cu": 32.0}, # Common outlets
    "4.0": {"ampacity_cu": 41.0}, # Ovens
    "6.0": {"ampacity_cu": 57.0},
    "10.0": {"ampacity_cu": 76.0},
    "16.0": {"ampacity_cu": 101.0},
    "25.0": {"ampacity_cu": 125.0},
    "35.0": {"ampacity_cu": 151.0},
    "50.0": {"ampacity_cu": 192.0},
}
METRIC_SIZES_ORDERED = list(METRIC_DATA.keys()) # Already ordered

# --- Helper Functions ---

def find_min_size_by_ampacity(current, standard, material):
    """Find the smallest wire size that can safely handle the current."""
    if material == "Aluminum":
        st.warning("Ampacity data for Aluminum is not included in this simple calculator. Ampacity calculation will be based on Copper.")
    
    if standard == "AWG (North America)":
        for awg_size in AWG_SIZES_ORDERED:
            if AWG_DATA[awg_size]["ampacity_cu"] >= current:
                return awg_size, AWG_DATA[awg_size]["mm2"]
        return None, float('inf') # Current is too high for table
    
    else: # Metric
        for mm2_size_str in METRIC_SIZES_ORDERED:
            if METRIC_DATA[mm2_size_str]["ampacity_cu"] >= current:
                return mm2_size_str, float(mm2_size_str)
        return None, float('inf') # Current is too high for table

def find_min_size_by_voltage_drop(min_area_mm2, standard):
    """Find the smallest wire size that meets the calculated minimum area."""
    if standard == "AWG (North America)":
        for awg_size in AWG_SIZES_ORDERED:
            if AWG_DATA[awg_size]["mm2"] >= min_area_mm2:
                return awg_size, AWG_DATA[awg_size]["mm2"]
        return None, float('inf') # Area is too large for table
    
    else: # Metric
        for mm2_size_str in METRIC_SIZES_ORDERED:
            mm2_size = float(mm2_size_str)
            if mm2_size >= min_area_mm2:
                return mm2_size_str, mm2_size
        return None, float('inf') # Area is too large for table

def get_final_gauge(size_amp, size_vd, mm2_amp, mm2_vd, standard):
    """Compare the two required sizes and return the larger one."""
    if mm2_vd > mm2_amp:
        return size_vd, "Voltage Drop"
    else:
        return size_amp, "Ampacity"

# --- Streamlit App UI ---

st.set_page_config(layout="wide")
st.title("🔌 Electrical Wire Gauge Calculator")
st.markdown("""
This tool calculates the recommended wire size based on **Ampacity** (safe current) and **Voltage Drop** (performance).
The final recommendation is the **larger (thicker) size** required to meet both safety and performance standards.
""")

st.warning("**Disclaimer:** This calculator is for informational and educational purposes ONLY. It uses simplified ampacity data. Always consult a **qualified electrician** and refer to your **local electrical codes** (e.g., NEC, BS 7671, IEC) before performing any electrical work.Write to services@serinthomas.in for assistance and customized requirement")

# --- Sidebar Inputs ---
st.sidebar.header("1. Calculation Inputs")
standard = st.sidebar.radio(
    "Output Standard",
    ("AWG (North America)", "Metric (IEC)"),
    help="AWG is the standard in North America. Most of the rest of the world uses Metric (mm²)."
)
material = st.sidebar.selectbox(
    "Conductor Material",
    ("Copper", "Aluminum"),
    help="Copper is more conductive. Aluminum requires a larger wire for the same current."
)
voltage = st.sidebar.number_input(
    "System Voltage (Volts)", 
    min_value=1.0, value=120.0, step=1.0,
    help="e.g., 120V (US), 230V (Europe/India), or 12V (DC)"
)
current = st.sidebar.number_input(
    "Appliance Current (Amps)", 
    min_value=0.1, value=15.0, step=0.5,
    help="Find this on the appliance's nameplate. e.g., 15A"
)

st.sidebar.header("2. Cable Length & Voltage Drop")
unit = st.sidebar.radio("Length Unit", ("Feet", "Meters"), index=0)
length_input = st.sidebar.number_input(
    "One-Way Cable Length", 
    min_value=1.0, value=50.0, step=1.0,
    help="The distance from the power source to the appliance."
)
v_drop_percent = st.sidebar.slider(
    "Allowable Voltage Drop (%)", 
    min_value=1.0, max_value=10.0, value=3.0, step=0.5,
    help="3% is standard for most circuits to ensure appliance efficiency. 5% is sometimes acceptable."
)

# --- Calculations ---

# 1. Set constants
rho = RHO_COPPER if material == "Copper" else RHO_ALUMINUM

# 2. Convert length to meters
length_m = length_input * 0.3048 if unit == "Feet" else length_input
total_length_m = 2 * length_m # Round trip for single-phase

# 3. Calculate allowed voltage drop in Volts
v_drop_allowed = voltage * (v_drop_percent / 100.0)

# 4. Calculate minimum area for VOLTAGE DROP
# Formula: A = (I * rho * L_total) / V_drop
min_area_m2 = (current * rho * total_length_m) / v_drop_allowed
min_area_mm2_vd = min_area_m2 * 1_000_000

# 5. Find required wire size based on VOLTAGE DROP
size_vd, mm2_vd = find_min_size_by_voltage_drop(min_area_mm2_vd, standard)

# 6. Find required wire size based on AMPACITY
size_amp, mm2_amp = find_min_size_by_ampacity(current, standard, material)

# 7. Determine final recommended size
final_size, reason = get_final_gauge(size_amp, size_vd, mm2_amp, mm2_vd, standard)

# --- Display Results ---

st.header("📊 Calculation Results")
col1, col2, col3 = st.columns(3)

# Column 1: Ampacity Requirement
with col1:
    st.subheader("Safety (Ampacity)")
    st.write(f"A load of **{current} A** requires a wire that can safely handle it without overheating.")
    if size_amp:
        if standard == "AWG (North America)":
            st.metric(label=f"Min. Size for {current}A", value=f"{size_amp} AWG")
        else:
            st.metric(label=f"Min. Size for {current}A", value=f"{size_amp} mm²")
    else:
        st.error(f"Current of {current}A is too high for this calculator's data.")

# Column 2: Voltage Drop Requirement
with col2:
    st.subheader("Performance (Voltage Drop)")
    st.write(f"To keep voltage drop below **{v_drop_percent}%** ({v_drop_allowed:.2f} V) over **{length_input} {unit}**, the wire must be thick enough.")
    if size_vd:
        if standard == "AWG (North America)":
            st.metric(label=f"Min. Size for {v_drop_percent}% Drop", value=f"{size_vd} AWG")
        else:
            st.metric(label=f"Min. Size for {v_drop_percent}% Drop", value=f"{size_vd} mm²")
    else:
        st.error(f"The required area ({min_area_mm2_vd:.2f} mm²) is too large for this calculator's data.")
    st.caption(f"Calculated Min. Area: {min_area_mm2_vd:.4f} mm²")


# Column 3: Final Recommendation
with col3:
    st.subheader("✅ Final Recommendation")
    st.write(f"The recommended size is the **largest** of the two calculations to satisfy both safety and performance.")
    
    if final_size:
        if standard == "AWG (North America)":
            st.metric(label="Recommended Size", value=f"{final_size} AWG",
                      help=f"This size was selected based on the {reason} requirement.")
        else:
            st.metric(label="Recommended Size", value=f"{final_size} mm²",
                      help=f"This size was selected based on the {reason} requirement.")
        
        if reason == "Voltage Drop":
            st.info("Note: Your cable run is long, so a thicker wire is needed to prevent power loss, even though a thinner wire could have handled the current safely.")
        elif reason == "Ampacity":
            st.info("Note: The current itself requires this size. If your cable run were longer, you might need an even thicker wire.")
    else:
        st.error("A required size could not be determined. The load or distance may be too large for the data in this calculator.")
