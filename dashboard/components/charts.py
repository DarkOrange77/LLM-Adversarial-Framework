import streamlit as st
from typing import Dict, Any, Optional
import matplotlib.pyplot as plt


def render_section_header(title: str, subtitle: str = "") -> None:
    """Render a section header with optional subtitle."""
    st.markdown(f"## {title}")
    if subtitle:
        st.markdown(f"*{subtitle}*")
    st.markdown("---")


def render_overview_charts(figures: Dict[str, Any]) -> None:
    """Display overview charts in a grid layout."""
    if not figures:
        st.warning("No figures available to display.")
        return
    
    # Primary metrics in columns
    primary_keys = ["attack_success_rates", "defense_effectiveness", "per_model_summary"]
    available_primary = [k for k in primary_keys if k in figures and figures[k] is not None]
    
    if len(available_primary) == 1:
        st.pyplot(figures[available_primary[0]])
    elif len(available_primary) == 2:
        col1, col2 = st.columns(2)
        with col1:
            st.pyplot(figures[available_primary[0]])
        with col2:
            st.pyplot(figures[available_primary[1]])
    elif len(available_primary) >= 3:
        col1, col2 = st.columns(2)
        with col1:
            st.pyplot(figures[available_primary[0]][0])
        with col2:
            st.pyplot(figures[available_primary[1]][0])
        st.pyplot(figures[available_primary[2]][0])
    
    # Additional figures not in primary list
    remaining = [k for k in figures.keys() if k not in primary_keys and figures[k] is not None]
    for key in remaining:
        st.pyplot(figures[key][0])


def render_metric_card(label: str, value: Any, delta: Optional[str] = None) -> None:
    """Display a metric in card format."""
    st.metric(label=label, value=value, delta=delta)


def render_figure(fig: Any, title: str = "") -> None:
    """Render a single matplotlib figure with optional title."""
    if fig is None:
        st.info(f"Figure '{title}' not available.")
        return
    
    if title:
        st.markdown(f"### {title}")
    
    st.pyplot(fig[0] if isinstance(fig, tuple) else fig)


def render_two_column_figures(fig_left: Any, fig_right: Any, 
                               title_left: str = "", title_right: str = "") -> None:
    """Render two figures side by side."""
    col1, col2 = st.columns(2)
    
    with col1:
        if title_left:
            st.markdown(f"### {title_left}")
        if fig_left is not None:
            st.pyplot(fig_left[0] if isinstance(fig_left, tuple) else fig_left)
        else:
            st.info("Figure not available")
    
    with col2:
        if title_right:
            st.markdown(f"### {title_right}")
        if fig_right is not None:
            st.pyplot(fig_right[0] if isinstance(fig_right, tuple) else fig_right)
        else:
            st.info("Figure not available")


def render_figure_grid(figures: Dict[str, Any], columns: int = 2) -> None:
    """Render multiple figures in a grid layout."""
    if not figures:
        st.warning("No figures to display.")
        return
    
    available_figures = [(k, v) for k, v in figures.items() if v is not None]
    
    if not available_figures:
        st.info("All figures are currently unavailable.")
        return
    
    for i in range(0, len(available_figures), columns):
        cols = st.columns(columns)
        for j, col in enumerate(cols):
            idx = i + j
            if idx < len(available_figures):
                key, fig = available_figures[idx]
                with col:
                    display_name = key.replace("_", " ").title()
                    st.markdown(f"**{display_name}**")
                    st.pyplot(fig[0])


def render_summary_table(data: Dict[str, Any]) -> None:
    """Display summary statistics in table format."""
    if not data:
        st.info("No summary data available.")
        return
    
    st.dataframe(data, use_container_width=True)


def render_expandable_section(title: str, figures: Dict[str, Any]) -> None:
    """Render figures inside an expandable section."""
    with st.expander(title, expanded=False):
        render_figure_grid(figures)


def render_spacer(height: int = 20) -> None:
    """Add vertical spacing."""
    st.markdown(f"<div style='margin-top: {height}px;'></div>", unsafe_allow_html=True)


def render_divider() -> None:
    """Render a horizontal divider."""
    st.markdown("---")


def display_figure_with_caption(fig: Any, caption: str) -> None:
    """Display a figure with a caption below it."""
    if fig is None:
        st.info(f"Figure not available: {caption}")
        return
    
    st.pyplot(fig[0] if isinstance(fig, tuple) else fig)
    st.caption(caption)


def render_alert(message: str, alert_type: str = "info") -> None:
    """Display an alert message."""
    if alert_type == "info":
        st.info(message)
    elif alert_type == "warning":
        st.warning(message)
    elif alert_type == "error":
        st.error(message)
    elif alert_type == "success":
        st.success(message)
    else:
        st.info(message)