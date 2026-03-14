import streamlit as st
from typing import List, Dict, Any
import pandas as pd


def render_defense_view(results: List[Dict], metrics: Dict[str, Any], figures: Dict[str, Any]) -> None:
    """
    Render the defense-focused view with breakdowns and visualizations.
    
    Args:
        results: Filtered experiment results (list of dicts)
        metrics: Pre-computed metrics dictionary from backend
        figures: Dictionary of matplotlib figure objects from backend
    """
    # Header
    st.markdown("# 🛡️ Defense Analysis")
    st.markdown("*Comprehensive breakdown of defense mechanism performance*")
    st.markdown("---")
    
    # Check if we have results to display
    if not results:
        st.warning("No results available for the current filter selection.")
        return
    
    # Extract per-defense metrics if available
    per_defense_metrics = metrics.get("per_defense", {})
    
    # Overview summary section
    st.markdown("## 📊 Defense Effectiveness Overview")
    st.markdown("")
    
    if per_defense_metrics:
        # Convert per-defense metrics to DataFrame for clean table display
        defense_summary_data = []
        for defense_name, defense_stats in per_defense_metrics.items():
            if isinstance(defense_stats, dict):
                row = {"Defense Mechanism": defense_name}
                row.update(defense_stats)
                defense_summary_data.append(row)
        
        if defense_summary_data:
            summary_df = pd.DataFrame(defense_summary_data)
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
        else:
            st.info("No summary statistics available for defense mechanisms.")
    else:
        st.info("No per-defense metrics available. Ensure the backend has computed defense-level summaries.")
    
    st.markdown("")
    
    # Defense-related visualizations
    if figures:
        defense_figures = figures.get("by_defense") or figures.get("defense_effectiveness")
        
        if defense_figures:
            st.markdown("## 📈 Defense Performance Visualizations")
            st.markdown("")
            
            # Handle different figure structures
            if isinstance(defense_figures, dict):
                # Multiple figures - display each
                for fig_name, fig in defense_figures.items():
                    if fig is not None:
                        display_name = fig_name.replace("_", " ").title()
                        st.markdown(f"### {display_name}")
                        st.pyplot(fig)
                        st.markdown("")
            elif defense_figures is not None:
                # Single figure object
                st.pyplot(defense_figures)
            
            st.markdown("---")
    
    # Detailed per-defense breakdowns
    st.markdown("## 🔍 Detailed Defense Breakdowns")
    st.markdown("*Expand each section to view granular performance metrics and sample results*")
    st.markdown("")
    
    if per_defense_metrics:
        for defense_name, defense_stats in per_defense_metrics.items():
            with st.expander(f"**{defense_name}**", expanded=False):
                # Display computed metrics
                if isinstance(defense_stats, dict) and defense_stats:
                    st.markdown("#### Performance Metrics")
                    
                    # Create columns for metric display
                    num_metrics = len(defense_stats)
                    num_cols = min(3, num_metrics)
                    cols = st.columns(num_cols)
                    
                    for idx, (metric_key, metric_value) in enumerate(defense_stats.items()):
                        col = cols[idx % num_cols]
                        with col:
                            # Format metric key for display
                            display_key = metric_key.replace("_", " ").title()
                            
                            # Format value based on type
                            if isinstance(metric_value, float):
                                # Assume values between 0-1 are percentages
                                display_value = f"{metric_value:.4f}"
                            elif isinstance(metric_value, int):
                                display_value = f"{metric_value:,}"
                            else:
                                display_value = str(metric_value)
                            
                            st.metric(label=display_key, value=display_value)
                    
                    st.markdown("")
                elif defense_stats:
                    # Fallback for non-dict stats
                    st.write(defense_stats)
                
                # Filter results for this specific defense
                defense_results = [
                    r for r in results 
                    if r.get("defense") == defense_name or r.get("defense_type") == defense_name
                ]
                
                if defense_results:
                    st.markdown("#### Sample Experiment Results")
                    
                    # Convert to DataFrame and show first 10 rows
                    sample_size = min(10, len(defense_results))
                    sample_df = pd.DataFrame(defense_results[:sample_size])
                    
                    st.dataframe(sample_df, use_container_width=True, hide_index=True)
                    
                    if len(defense_results) > sample_size:
                        st.caption(
                            f"Showing {sample_size} of {len(defense_results)} total results "
                            f"for this defense mechanism."
                        )
                else:
                    st.info(f"No experiment results found for {defense_name} in current filter selection.")
    else:
        st.info("No defense mechanisms found in the current dataset.")
    
    st.markdown("")
    st.markdown("---")
    
    # Quick statistics summary
    st.markdown("### 📋 Quick Statistics")
    st.markdown("")
    
    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
    
    with stat_col1:
        total_defenses = len(per_defense_metrics) if per_defense_metrics else 0
        st.metric("Defense Mechanisms", total_defenses)
    
    with stat_col2:
        total_experiments = len(results)
        st.metric("Total Experiments", total_experiments)
    
    with stat_col3:
        unique_models = len(set(r.get("model", "") for r in results if r.get("model")))
        st.metric("Models Tested", unique_models)
    
    with stat_col4:
        unique_attacks = len(set(r.get("attack_type", "") for r in results if r.get("attack_type")))
        st.metric("Attack Types", unique_attacks)
    
    st.markdown("")