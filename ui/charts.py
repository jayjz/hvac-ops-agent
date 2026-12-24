# ui/charts.py
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import logging
from io import BytesIO

# Use 'Agg' for non-interactive server-side rendering
matplotlib.use('Agg')

# Design Tokens (Centralized for easy branding updates)
THEME = {
    "bg": "#050505",
    "text_primary": "#FAFAFA",
    "text_secondary": "#A1A1AA",
    "teal": "#00F5D4",
    "purple": "#8B5CF6",
    "grid": "#1A1A1A"
}

def _apply_dark_theme(ax: plt.Axes, fig: plt.Figure):
    """Utility to enforce brand consistency across all charts."""
    ax.set_facecolor(THEME["bg"])
    fig.patch.set_facecolor(THEME["bg"])
    ax.tick_params(colors=THEME["text_secondary"], labelsize=9)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis="x", alpha=0.3, color=THEME["grid"], linestyle="--")

class RiskFrameDefaults:
    """Fill risk display columns that upstream risk items may omit.

    Specialist risk items can arrive without the ranked 'score' / 'severity'
    fields. Missing values default cleanly so rendering never raises KeyError.
    """

    DEFAULT_SCORE = 0.0
    DEFAULT_SEVERITY = "Unknown"

    @staticmethod
    def with_score(risks_df: pd.DataFrame) -> pd.DataFrame:
        frame = risks_df.copy()
        if "score" in frame.columns:
            frame["score"] = pd.to_numeric(frame["score"], errors="coerce").fillna(RiskFrameDefaults.DEFAULT_SCORE)
        else:
            frame["score"] = RiskFrameDefaults.DEFAULT_SCORE
        return frame

    @staticmethod
    def fill_from_baseline(risks_df: pd.DataFrame, baseline_risks: list | None) -> pd.DataFrame:
        """Copy ranked 'score' / 'severity' from the dispatch baseline for matching risk names.

        Only values missing on the risk item itself are filled; anything still
        missing afterwards falls back to the defaults in with_score / with_severity.
        """
        frame = risks_df.copy()
        if frame.empty or not baseline_risks or "risk" not in frame.columns:
            return frame
        ranked = {
            item.get("risk"): item
            for item in baseline_risks
            if isinstance(item, dict) and item.get("risk") is not None
        }
        for column in ("score", "severity"):
            from_baseline = frame["risk"].map(lambda name, col=column: ranked.get(name, {}).get(col))
            if column in frame.columns:
                frame[column] = frame[column].where(frame[column].notna(), from_baseline)
            else:
                frame[column] = from_baseline
        return frame

    @staticmethod
    def with_severity(risks_df: pd.DataFrame) -> pd.DataFrame:
        frame = risks_df.copy()
        if "severity" in frame.columns:
            frame["severity"] = frame["severity"].fillna(RiskFrameDefaults.DEFAULT_SEVERITY)
        else:
            frame["severity"] = RiskFrameDefaults.DEFAULT_SEVERITY
        return frame


def build_risk_chart_png(risks_df: pd.DataFrame) -> bytes | None:
    """
    Renders risk chart as raw PNG bytes for UI stability and ZIP exports.
    """
    if risks_df.empty:
        return None

    try:
        scored = RiskFrameDefaults.with_score(risks_df)
        if "risk" not in scored.columns:
            scored["risk"] = [f"Risk {i}" for i in range(1, len(scored) + 1)]
        plot_df = scored.sort_values("score", ascending=True)
        fig, ax = plt.subplots(figsize=(8, 4))

        ax.barh(plot_df["risk"].astype(str), plot_df["score"].astype(float), color=THEME["teal"], height=0.6)
        
        ax.set_xlabel("Risk Score", color=THEME["text_secondary"], fontweight="bold")
        ax.set_title("Top PM Risk Exposure", color=THEME["text_primary"], pad=15, fontweight="bold")
        
        _apply_dark_theme(ax, fig)
        fig.tight_layout()
        
        buffer = BytesIO()
        # [OPTIMIZED] Ensure labels aren't clipped and bg color is explicitly passed
        fig.savefig(buffer, format="png", dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor(), transparent=False)
        plt.close(fig) # Explicit memory cleanup
        
        return buffer.getvalue()
    except Exception as e:
        logging.error(f"Risk chart generation failed: {e}")
        return None

def build_gantt_chart_png(schedule_df: pd.DataFrame) -> bytes | None:
    """
    Renders Gantt chart as raw PNG bytes. 
    Prevents Streamlit serialization crashes associated with returning plt.Figure.
    """
    if schedule_df.empty:
        return None

    try:
        frame = schedule_df.sort_values("start_day", ascending=True).copy()
        frame["start_day"] = pd.to_numeric(frame["start_day"], errors="coerce").fillna(0)
        frame["duration_days"] = pd.to_numeric(frame["duration_days"], errors="coerce").fillna(1)

        fig, ax = plt.subplots(figsize=(10, max(3, len(frame) * 0.55)))
        
        ax.barh(
            frame["task"].astype(str), frame["duration_days"], left=frame["start_day"], 
            color=THEME["purple"], height=0.4, edgecolor=THEME["teal"], linewidth=1.5
        )
        
        ax.set_xlabel("Project Day", color=THEME["text_secondary"], fontweight="bold")
        ax.set_title("Sequential Baseline Schedule", color=THEME["text_primary"], pad=15, fontweight="bold")
        
        _apply_dark_theme(ax, fig)
        ax.invert_yaxis()
        fig.tight_layout()
        
        buffer = BytesIO()
        # [OPTIMIZED] Ensure labels aren't clipped and bg color is explicitly passed
        fig.savefig(buffer, format="png", dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor(), transparent=False)
        plt.close(fig)
        
        return buffer.getvalue()
    except Exception as e:
        logging.error(f"Gantt chart generation failed: {e}")
        return None
