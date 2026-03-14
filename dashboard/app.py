import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
results_file = "results/csv/llama3_8b_minimal_2025-12-23_21-46-04.csv"


from utils.load_results import load_results
from utils.compute_metrics import compute_metrics
from components.model_selector import select_filters
from components.charts import (
    render_section_header,
    render_overview_charts,
    render_expandable_section
)


st.set_page_config(
    page_title="LADF Research Dashboard",
    layout="wide"
)

st.title("📊 LLM Adversarial Attack & Defense Dashboard")

st.markdown(
    """
This dashboard visualizes evaluation experiments across:

- 🧠 Models
- ⚔️ Attack strategies
- 🛡️ Defenses
- 📊 Datasets

All results are pre-computed — this app only analyzes and visualizes.
"""
)

# ----------------------
# FILE INPUT
# ----------------------

results_file = st.sidebar.text_input(
    "Results CSV path",
    value="results/csv/llama3_8b_minimal_2025-12-24_16-17-50.csv",
    help="Path to experiment CSV output"
)

results = load_results(results_file)

if len(results) == 0:
    st.warning("No results loaded. Check the file path.")
    st.stop()

# ----------------------
# FILTERS
# ----------------------

filtered_results, selected_models, selected_attacks, selected_datasets = select_filters(results)

if len(filtered_results) == 0:
    st.warning("No records match the selected filters.")
    st.stop()

# ----------------------
# METRICS + PLOTS
# (backend does all computation)
# ----------------------

metrics, figures = compute_metrics(filtered_results)

render_section_header(
    "Overview",
    "Global metrics across selected filters"
)

render_overview_charts(figures)

# Optional expandable plot groups if backend returns them
if "by_attack" in figures:
    render_expandable_section("Attack Analysis", figures["by_attack"])

if "by_model" in figures:
    render_expandable_section("Model Analysis", figures["by_model"])

if "by_defense" in figures:
    render_expandable_section("Defense Analysis", figures["by_defense"])
