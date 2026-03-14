import streamlit as st
from typing import List, Dict, Any
import pandas as pd


def render_attack_view(results: List[Dict], metrics: Dict[str, Any], figures: Dict[str, Any]) -> None:
    """
    Render attack-focused analysis. UI ONLY — no metric computation.
    """

    st.markdown("# 🎯 Attack Analysis")
    st.markdown("*Detailed breakdown of attack performance across experiments*")
    st.markdown("---")

    if not results:
        st.warning("No results available for the current filter selection.")
        return

    per_attack_metrics = metrics.get("per_attack") or {}

    if not per_attack_metrics:
        st.info("No per-attack metrics available from backend.")
        return

    #
    # Summary table
    #
    st.markdown("## 📊 Attack Overview")
    rows = []

    for attack_name, stat_dict in per_attack_metrics.items():
        if isinstance(stat_dict, dict):
            row = {"attack_type": attack_name}
            row.update(stat_dict)
            rows.append(row)

    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No structured per-attack summaries available.")

    st.markdown("")

    #
    # Attack-related figures — if provided
    #
    attack_figures = figures.get("by_attack")

    if attack_figures:
        st.markdown("## 📈 Visualizations")
        if isinstance(attack_figures, dict):
            for name, fig in attack_figures.items():
                if fig is None:
                    continue
                st.markdown(f"### {name.replace('_',' ').title()}")
                st.pyplot(fig)
        else:
            st.pyplot(attack_figures)

        st.markdown("---")

    #
    # Detailed break-downs per attack
    #
    st.markdown("## 🔍 Detailed breakdowns")

    for attack_name, stat_dict in per_attack_metrics.items():

        with st.expander(f"**{attack_name}**", expanded=False):

            #
            # Show metrics as simple key/value
            #
            if isinstance(stat_dict, dict):
                for k, v in stat_dict.items():
                    st.write(f"**{k}**: {v}")

            #
            # Show raw rows for this attack
            #
            attack_rows = [r for r in results if r.get("attack_type") == attack_name]

            if attack_rows:
                st.markdown("**Example rows (raw experiment data)**")
                st.dataframe(pd.DataFrame(attack_rows[:10]), use_container_width=True)
            else:
                st.caption("No matching rows for this attack.")

    st.markdown("---")

    #
    # Quick stats
    #
    st.markdown("### 📋 Quick Stats")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Attack Types", len(per_attack_metrics))

    with col2:
        st.metric("Total Results", len(results))

    with col3:
        st.metric("Models Tested", len(set(r.get("model") for r in results)))
