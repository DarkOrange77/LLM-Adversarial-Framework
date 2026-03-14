import streamlit as st
from typing import List, Dict, Tuple

def select_filters(results: List[Dict]) -> Tuple[List[Dict], List[str], List[str], List[str]]:
    """
    Build sidebar filters and return filtered results + selections.
    """

    # Extract unique values safely
    available_models = sorted({r.get("model") for r in results if r.get("model")})
    available_attacks = sorted({r.get("attack_type") for r in results if r.get("attack_type")})
    available_datasets = sorted({r.get("dataset") for r in results if r.get("dataset")})

    st.sidebar.markdown("### 🎯 Filter Options")
    st.sidebar.markdown("---")

    # Model filter
    st.sidebar.markdown("#### 🤖 Models")
    selected_models = st.sidebar.multiselect(
        "Select models to analyze",
        options=available_models,
        default=available_models,
        key="model_filter",
    )

    # Attack filter
    st.sidebar.markdown("#### ⚔️ Attack Types")
    selected_attacks = st.sidebar.multiselect(
        "Select attack types",
        options=available_attacks,
        default=available_attacks,
        key="attack_filter",
    )

    # Dataset filter
    st.sidebar.markdown("#### 📊 Datasets")
    selected_datasets = st.sidebar.multiselect(
        "Select datasets",
        options=available_datasets,
        default=available_datasets,
        key="dataset_filter",
    )

    st.sidebar.markdown("---")

    # Filter data
    filtered_results = [
        r for r in results
        if r.get("model") in selected_models
        and r.get("attack_type") in selected_attacks
        and r.get("dataset") in selected_datasets
    ]

    # Summary
    st.sidebar.markdown("#### 📋 Filter Summary")
    st.sidebar.info(
        f"**Selected:**\n"
        f"- {len(selected_models)} model(s)\n"
        f"- {len(selected_attacks)} attack type(s)\n"
        f"- {len(selected_datasets)} dataset(s)\n\n"
        f"**Results:** {len(filtered_results)} / {len(results)}"
    )

    if len(filtered_results) == 0:
        st.sidebar.warning("⚠️ No results match current filters")

    return filtered_results, selected_models, selected_attacks, selected_datasets
