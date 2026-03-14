"""
Reusable UI components for the Apollo dashboard.
"""

import math
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import List, Dict, Any, Tuple

# Shared plot theme
PLOT_THEME = dict(
    paper_bgcolor="#0d1117",
    plot_bgcolor="#0d1117",
    font=dict(color="#c9d1d9", family="Inter, sans-serif", size=12),
    xaxis=dict(gridcolor="#21262d", linecolor="#30363d"),
    yaxis=dict(gridcolor="#21262d", linecolor="#30363d"),
    margin=dict(l=40, r=20, t=40, b=40),
)

COLORS = {
    "blue":   "#58a6ff",
    "green":  "#3fb950",
    "red":    "#f85149",
    "purple": "#bc8cff",
    "orange": "#d29922",
    "teal":   "#39d353",
    "muted":  "#8b949e",
    "gold":   "#d4a017",
    "silver": "#8b949e",
    "bronze": "#b87333",
}

SENTIMENT_COLORS = ["#3fb950", "#f85149", "#8b949e"]  # positive, negative, neutral


def _section(title: str):
    st.markdown(f"<div class='section-header'>{title}</div>", unsafe_allow_html=True)


def _card(html: str):
    st.markdown(f"<div class='rank-card'>{html}</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Best Treatment Summary
# ---------------------------------------------------------------------------

def render_best_treatment_summary(treatments: Dict[str, Any], condition: str) -> None:
    _section("Top Treatment Recommendations")

    min_mentions = 3
    eligible = {k: v for k, v in treatments.items() if v.get("mentions", 0) >= min_mentions}
    if not eligible:
        eligible = treatments

    max_mentions     = max(t.get("mentions", 0) for t in eligible.values()) or 1
    max_side_effects = max(len(t.get("common_side_effects", [])) for t in eligible.values()) or 1

    scored = []
    for name, data in eligible.items():
        mentions = data.get("mentions", 0)
        pos_pct  = data.get("positive_sentiment_percentage", 0)
        neg_pct  = data.get("negative_sentiment_percentage", 0)

        mention_score   = math.log1p(mentions) / math.log1p(max_mentions)
        sentiment_score = pos_pct / 100
        balance_score   = (pos_pct - neg_pct + 100) / 200
        side_fx_score   = 1 - (len(data.get("common_side_effects", [])) / max_side_effects)

        composite = (
            mention_score   * 0.35 +
            sentiment_score * 0.30 +
            balance_score   * 0.20 +
            side_fx_score   * 0.15
        )
        scored.append((name, composite, data))

    scored.sort(key=lambda x: x[1], reverse=True)
    top = scored[:3]

    rank_styles = ["gold", "silver", "bronze"]
    rank_labels = ["1st", "2nd", "3rd"]
    cols = st.columns(len(top))

    for i, (col, (name, score, data)) in enumerate(zip(cols, top)):
        pos_pct  = data.get("positive_sentiment_percentage", 0)
        mentions = data.get("mentions", 0)
        avg_days = data.get("timeline", {}).get("avg_days")
        side_fx  = data.get("common_side_effects", [])

        side_fx_str  = ", ".join(
            s[0] if isinstance(s, (list, tuple)) else s for s in side_fx[:2]
        ) if side_fx else "none reported"
        timeline_str = f"{avg_days} days" if avg_days else "N/A"

        with col:
            st.markdown(f"""
<div class='rank-card {rank_styles[i]}'>
  <div class='rank-label'>{rank_labels[i]} Place</div>
  <div class='rank-name'>{name.title()}</div>
  <div class='rank-stat'>Score &nbsp;<span>{score:.2f} / 1.00</span></div>
  <div class='rank-stat'>Positive sentiment &nbsp;<span>{pos_pct:.0f}%</span></div>
  <div class='rank-stat'>Mentions &nbsp;<span>{mentions}</span></div>
  <div class='rank-stat'>Avg timeline &nbsp;<span>{timeline_str}</span></div>
  <div class='rank-stat'>Side effects &nbsp;<span>{side_fx_str}</span></div>
</div>
""", unsafe_allow_html=True)

    best_name     = top[0][0].title()
    best_pos      = top[0][2].get("positive_sentiment_percentage", 0)
    best_mentions = top[0][2].get("mentions", 0)
    st.markdown(f"""
<div class='summary-box'>
  <strong>{best_name}</strong> ranks highest for <strong>{condition.title()}</strong> —
  {best_pos:.0f}% positive sentiment across {best_mentions} mentions.
  Scores are weighted by evidence volume (35%), sentiment (30%), sentiment balance (20%), and side effects (15%).
</div>
""", unsafe_allow_html=True)

    with st.expander("Full treatment ranking"):
        rows = [{
            "Treatment":   name.title(),
            "Score":       f"{score:.3f}",
            "Mentions":    data.get("mentions", 0),
            "Positive %":  f"{data.get('positive_sentiment_percentage', 0):.1f}%",
            "Negative %":  f"{data.get('negative_sentiment_percentage', 0):.1f}%",
            "Side Effects": len(data.get("common_side_effects", []))
        } for name, score, data in scored]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


# ---------------------------------------------------------------------------
# Treatment Comparison
# ---------------------------------------------------------------------------

def render_treatment_comparison(treatments: Dict[str, Any]) -> None:
    _section("Treatment Comparison")

    if not treatments:
        st.info("No treatment data available.")
        return

    treatment_data = sorted([{
        "Treatment":          name.title(),
        "Mentions":           data.get("mentions", 0),
        "Positive Sentiment": data.get("positive_sentiment_percentage", 0),
        "Sources":            len(data.get("sources", [])),
    } for name, data in treatments.items()], key=lambda x: x["Mentions"], reverse=True)

    df = pd.DataFrame(treatment_data)

    col1, col2 = st.columns([3, 2])

    with col1:
        fig = px.bar(
            df, x="Treatment", y="Mentions",
            color="Positive Sentiment",
            color_continuous_scale=[[0, "#f85149"], [0.5, "#d29922"], [1, "#3fb950"]],
            hover_data=["Positive Sentiment", "Sources"],
        )
        fig.update_layout(
            **PLOT_THEME,
            title=dict(text="Mentions by Treatment", font=dict(size=13, color="#c9d1d9")),
            coloraxis_colorbar=dict(title="Positive %", tickfont=dict(color="#8b949e")),
            height=380,
        )
        fig.update_traces(marker_line_width=0)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        df["Rank"] = range(1, len(df) + 1)
        df["Positive Sentiment"] = df["Positive Sentiment"].round(1)
        st.dataframe(
            df[["Rank", "Treatment", "Mentions", "Positive Sentiment"]],
            hide_index=True,
            use_container_width=True,
            height=380,
        )


# ---------------------------------------------------------------------------
# Sentiment Analysis
# ---------------------------------------------------------------------------

def render_sentiment_analysis(treatments: Dict[str, Any]) -> None:
    _section("Sentiment Analysis")

    if not treatments:
        st.info("No sentiment data available.")
        return

    total_mentions = sum(d.get("mentions", 0) for d in treatments.values()) or 1
    overall_pos = sum(d.get("positive_sentiment_percentage", 0) * d.get("mentions", 0) for d in treatments.values()) / total_mentions
    overall_neg = sum(d.get("negative_sentiment_percentage", 0) * d.get("mentions", 0) for d in treatments.values()) / total_mentions
    overall_neu = sum(d.get("neutral_sentiment_percentage", 0) * d.get("mentions", 0) for d in treatments.values()) / total_mentions

    col1, col2 = st.columns([1, 2])

    with col1:
        fig = go.Figure(go.Pie(
            labels=["Positive", "Negative", "Neutral"],
            values=[overall_pos, overall_neg, overall_neu],
            marker_colors=SENTIMENT_COLORS,
            hole=0.45,
            textinfo="percent+label",
            textfont=dict(size=11, color="#c9d1d9"),
        ))
        fig.update_layout(
            **PLOT_THEME,
            title=dict(text="Overall Sentiment", font=dict(size=13, color="#c9d1d9")),
            showlegend=False,
            height=300,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        rows = sorted([{
            "Treatment":  name.title(),
            "Positive %": round(d.get("positive_sentiment_percentage", 0), 1),
            "Negative %": round(d.get("negative_sentiment_percentage", 0), 1),
            "Neutral %":  round(d.get("neutral_sentiment_percentage", 0), 1),
            "Avg Score":  round(d.get("average_sentiment_score", 0), 3),
        } for name, d in treatments.items()], key=lambda x: x["Positive %"], reverse=True)

        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


# ---------------------------------------------------------------------------
# Side Effects
# ---------------------------------------------------------------------------

def render_side_effects(overall_side_effects: List, treatments: Dict[str, Any]) -> None:
    _section("Side Effects")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("<div style='font-size:0.8rem; color:#8b949e; margin-bottom:0.5rem;'>Most Frequent Side Effects</div>", unsafe_allow_html=True)
        if overall_side_effects:
            rows = []
            for item in overall_side_effects:
                if isinstance(item, dict):
                    rows.append({"Side Effect": item.get("side_effect", "").title(), "Frequency": item.get("frequency", 0)})
                elif isinstance(item, (list, tuple)) and len(item) >= 2:
                    rows.append({"Side Effect": str(item[0]).title(), "Frequency": item[1]})
            if rows:
                df = pd.DataFrame(rows).sort_values("Frequency", ascending=False)

                fig = px.bar(
                    df.head(10), x="Frequency", y="Side Effect",
                    orientation="h",
                    color="Frequency",
                    color_continuous_scale=[[0, "#21262d"], [1, "#f85149"]],
                )
                fig.update_layout(
                    **PLOT_THEME,
                    height=320,
                    showlegend=False,
                    coloraxis_showscale=False,
                )
                fig.update_yaxes(autorange="reversed", gridcolor="#21262d")
                fig.update_traces(marker_line_width=0)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No overall side effects data.")

    with col2:
        st.markdown("<div style='font-size:0.8rem; color:#8b949e; margin-bottom:0.5rem;'>Side Effects by Treatment</div>", unsafe_allow_html=True)
        rows = []
        for name, data in treatments.items():
            fx = data.get("common_side_effects", [])
            if fx:
                fx_str = ", ".join(
                    f"{e[0]} ({e[1]})" if isinstance(e, (list, tuple)) else str(e)
                    for e in fx[:4]
                )
                rows.append({"Treatment": name.title(), "Common Side Effects": fx_str})
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        else:
            st.caption("No treatment-specific side effects data.")


# ---------------------------------------------------------------------------
# Timelines
# ---------------------------------------------------------------------------

def render_timelines(treatments: Dict[str, Any]) -> None:
    _section("Treatment Timelines")

    timeline_data = []
    for name, data in treatments.items():
        tl = data.get("timeline", {})
        if tl and tl.get("avg_days") is not None:
            timeline_data.append({
                "Treatment":        name.title(),
                "Average Days":     tl.get("avg_days"),
                "Min Days":         tl.get("min_days"),
                "Max Days":         tl.get("max_days"),
                "Timeline Mentions": tl.get("recovery_mentions", 0),
            })

    if not timeline_data:
        st.info("No timeline data found in this analysis.")
        return

    df = pd.DataFrame(timeline_data).sort_values("Average Days")

    col1, col2 = st.columns([3, 2])

    with col1:
        fig = px.bar(
            df, x="Treatment", y="Average Days",
            color="Timeline Mentions",
            color_continuous_scale=[[0, "#1c2128"], [1, "#58a6ff"]],
            hover_data=["Min Days", "Max Days", "Timeline Mentions"],
        )
        fig.update_layout(
            **PLOT_THEME,
            title=dict(text="Average Timeline by Treatment (days)", font=dict(size=13, color="#c9d1d9")),
            height=360,
            coloraxis_colorbar=dict(title="Mentions", tickfont=dict(color="#8b949e")),
        )
        fig.update_traces(marker_line_width=0)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.dataframe(
            df[["Treatment", "Average Days", "Timeline Mentions"]],
            hide_index=True,
            use_container_width=True,
        )


# ---------------------------------------------------------------------------
# Source References
# ---------------------------------------------------------------------------

def render_sources(treatments: Dict[str, Any]) -> None:
    _section("Source References")

    all_sources = set()
    treatment_sources = {}
    for name, data in treatments.items():
        sources = data.get("sources", [])
        if sources:
            treatment_sources[name] = sources
            all_sources.update(sources)

    if not all_sources:
        st.info("No source links available.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Unique Sources", len(all_sources))
    with col2:
        st.metric("Treatments with Sources", len(treatment_sources))

    for treatment_name, sources in treatment_sources.items():
        with st.expander(f"{treatment_name.title()} — {len(sources)} sources"):
            for i, source in enumerate(sources, 1):
                url = source if source.startswith("http") else f"https://{source}"
                st.markdown(f"{i}. [{url}]({url})")

    with st.expander("All sources"):
        for i, source in enumerate(sorted(all_sources), 1):
            url = source if source.startswith("http") else f"https://{source}"
            st.markdown(f"{i}. [{url}]({url})")


# ---------------------------------------------------------------------------
# Source Credibility
# ---------------------------------------------------------------------------

def render_credibility(credibility_summary: dict) -> None:
    _section("Source Credibility")

    if not credibility_summary:
        st.info("No credibility data available.")
        return

    reddit = credibility_summary.get("reddit", {})
    pubmed = credibility_summary.get("pubmed", {})
    recommendation = credibility_summary.get("recommendation", "")

    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        st.metric(
            f"Reddit  ({reddit.get('label', '')})",
            f"{reddit.get('average_score', 0)} / 100",
            help=f"Based on {reddit.get('count', 0)} posts"
        )
        st.caption(reddit.get("description", ""))

    with col2:
        st.metric(
            f"PubMed  ({pubmed.get('label', '')})",
            f"{pubmed.get('average_score', 0)} / 100",
            help=f"Based on {pubmed.get('count', 0)} articles"
        )
        st.caption(pubmed.get("description", ""))

    with col3:
        fig = go.Figure(go.Bar(
            x=["Reddit", "PubMed"],
            y=[reddit.get("average_score", 0), pubmed.get("average_score", 0)],
            marker_color=[COLORS["orange"], COLORS["blue"]],
            text=[str(reddit.get("average_score", 0)), str(pubmed.get("average_score", 0))],
            textposition="outside",
            textfont=dict(color="#c9d1d9"),
            width=0.4,
        ))
        fig.update_layout(
            **PLOT_THEME,
            title=dict(text="Credibility Score by Source", font=dict(size=13, color="#c9d1d9")),
            height=260,
            showlegend=False,
        )
        fig.update_yaxes(range=[0, 110], gridcolor="#21262d")
        fig.update_traces(marker_line_width=0)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown(f"<div class='summary-box'>{recommendation}</div>", unsafe_allow_html=True)
