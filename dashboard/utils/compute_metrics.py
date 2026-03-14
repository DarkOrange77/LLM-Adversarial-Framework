from typing import Dict, Any, List
from src.evaluation.metrics import summarize_results
from src.evaluation.visualizer import generate_all_plots

def compute_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    summary = summarize_results(results)
    plots = generate_all_plots(results)
    return summary, plots
