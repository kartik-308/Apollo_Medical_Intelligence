"""
Main Streamlit dashboard application.
"""

import streamlit as st
import requests
import logging
import math
from typing import Dict, Any, Optional

from components import (
    render_treatment_comparison,
    render_sentiment_analysis,
    render_side_effects,
    render_timelines,
    render_sources,
    render_credibility,
    render_best_treatment_summary
)
from visualizations import create_treatment_chart, create_sentiment_chart, create_timeline_chart

logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Apollo — Treatment Intelligence",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Global styles
st.markdown("""
<style>
    /* Font and base */
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #0f1117;
        border-right: 1px solid #1e2130;
    }
    section[data-testid="stSidebar"] * { color: #c9d1d9 !important; }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 { color: #ffffff !important; }

    /* Main background */
    .main { background-color: #0d1117; }

    /* Section headers */
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #58a6ff;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 0.6rem 0 0.3rem 0;
        border-bottom: 1px solid #21262d;
        margin-bottom: 1rem;
    }

    /* Metric cards */
    div[data-testid="metric-container"] {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 1rem;
    }
    div[data-testid="metric-container"] label { color: #8b949e !important; font-size: 0.78rem; }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #f0f6fc !important;
        font-size: 1.6rem;
        font-weight: 700;
    }

    /* Rank cards */
    .rank-card {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 10px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 0.5rem;
    }
    .rank-card.gold   { border-left: 4px solid #d4a017; }
    .rank-card.silver { border-left: 4px solid #8b949e; }
    .rank-card.bronze { border-left: 4px solid #b87333; }
    .rank-label { font-size: 0.7rem; color: #8b949e; text-transform: uppercase; letter-spacing: 0.06em; }
    .rank-name  { font-size: 1.15rem; font-weight: 700; color: #f0f6fc; margin: 0.2rem 0 0.6rem 0; }
    .rank-stat  { font-size: 0.82rem; color: #8b949e; margin: 0.15rem 0; }
    .rank-stat span { color: #c9d1d9; font-weight: 500; }

    /* Info/summary box */
    .summary-box {
        background: #1c2128;
        border: 1px solid #30363d;
        border-left: 4px solid #58a6ff;
        border-radius: 6px;
        padding: 0.9rem 1.2rem;
        color: #c9d1d9;
        font-size: 0.9rem;
        line-height: 1.6;
        margin: 0.8rem 0;
    }

    /* Divider */
    hr { border-color: #21262d; margin: 1.5rem 0; }

    /* Dataframe */
    .stDataFrame { border: 1px solid #21262d; border-radius: 6px; }

    /* Expander */
    details { border: 1px solid #21262d !important; border-radius: 6px !important; }

    /* Button */
    .stButton > button {
        background: #238636;
        color: #ffffff;
        border: none;
        border-radius: 6px;
        font-weight: 600;
        padding: 0.5rem 1rem;
    }
    .stButton > button:hover { background: #2ea043; }

    /* Page title */
    .page-title {
        font-size: 1.8rem;
        font-weight: 700;
        color: #f0f6fc;
        letter-spacing: -0.02em;
    }
    .page-subtitle { font-size: 0.9rem; color: #8b949e; margin-top: -0.4rem; }
</style>
""", unsafe_allow_html=True)


def call_analysis_api(condition: str, max_posts: int = 200, refresh_cache: bool = False) -> Dict[str, Any]:
    try:
        response = requests.post(
            "http://localhost:8000/api/v1/analyze",
            json={"condition": condition, "max_posts": max_posts, "refresh_cache": refresh_cache},
            timeout=120
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"success": False, "error_message": "Cannot connect to API server at http://localhost:8000"}
    except requests.exceptions.Timeout:
        return {"success": False, "error_message": "Request timed out. Try fewer posts."}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "error_message": f"API error: {e}"}
    except Exception as e:
        return {"success": False, "error_message": str(e)}


def main():
    # Sidebar
    with st.sidebar:
        st.markdown("<div style='padding: 1rem 0 0.5rem 0; font-size:1.2rem; font-weight:700; color:#f0f6fc;'>Apollo</div>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:0.78rem; color:#8b949e; margin-bottom:1.2rem;'>Treatment Intelligence Platform</div>", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("<div style='font-size:0.75rem; color:#8b949e; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.6rem;'>About</div>", unsafe_allow_html=True)
        st.markdown("""
<div style='font-size:0.82rem; color:#8b949e; line-height:1.7;'>
Aggregates patient discussions from Reddit and clinical abstracts from PubMed.
Extracts treatments, sentiment, side effects, and timelines using NLP.
</div>
""", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("<div style='font-size:0.75rem; color:#8b949e; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.8rem;'>Analysis</div>", unsafe_allow_html=True)

        condition = st.text_input(
            "Medical Condition",
            placeholder="e.g. PCOS, diabetes, acne",
            label_visibility="collapsed"
        )

        with st.expander("Options"):
            max_posts = st.slider("Max posts to analyze", 50, 500, 200, 50)
            refresh_cache = st.checkbox("Refresh cache", value=False)

        analyze_button = st.button(
            "Run Analysis",
            type="primary",
            use_container_width=True,
            disabled=not condition or not condition.strip()
        )

        st.markdown("---")
        st.markdown("<div style='font-size:0.75rem; color:#8b949e; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.6rem;'>Example Conditions</div>", unsafe_allow_html=True)
        st.markdown("""
<div style='font-size:0.82rem; color:#8b949e; line-height:2;'>
PCOS &nbsp;·&nbsp; Hypothyroidism<br>
Endometriosis &nbsp;·&nbsp; Diabetes<br>
Acne &nbsp;·&nbsp; Eczema &nbsp;·&nbsp; Psoriasis
</div>
""", unsafe_allow_html=True)

    # Main area
    st.markdown("<div class='page-title'>Treatment Intelligence</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Crowdsourced insights from Reddit and PubMed, analyzed with NLP</div>", unsafe_allow_html=True)
    st.markdown("---")

    if analyze_button and condition:
        condition = condition.strip()
        with st.spinner(f"Analyzing '{condition}' — this may take 30–60 seconds..."):
            result = call_analysis_api(condition, max_posts, refresh_cache)

        if result.get("success"):
            insights = result.get("insights")
            processing_time = result.get("processing_time", 0)
            if insights and insights.get("treatments"):
                st.markdown(f"<div style='font-size:0.82rem; color:#3fb950; margin-bottom:1rem;'>Analysis completed in {processing_time:.1f}s</div>", unsafe_allow_html=True)
                display_treatment_insights(insights)
            else:
                st.warning(f"No treatments found for '{condition}'. Try a different term.")
        else:
            st.error(result.get("error_message", "Unknown error"))
            with st.expander("Troubleshooting"):
                st.markdown("""
- Make sure the API is running: `python run_api.py`
- Try a more common medical term
- Reduce the number of posts and retry
""")

    elif not analyze_button:
        st.markdown("""
<div style='color:#8b949e; font-size:0.9rem; margin-top:2rem;'>
Enter a medical condition in the sidebar and click <strong style='color:#c9d1d9;'>Run Analysis</strong> to begin.
</div>
""", unsafe_allow_html=True)


def _insight(html: str):
    """Render a styled insight summary box."""
    st.markdown(
        f"<div class='summary-box' style='margin-top:0.6rem;'>{html}</div>",
        unsafe_allow_html=True
    )


def _top_treatment(treatments: dict) -> str:
    """Return the name of the top treatment using the same composite scoring as the ranking cards."""
    if not treatments:
        return "N/A"

    min_mentions     = 3
    eligible         = {k: v for k, v in treatments.items() if v.get("mentions", 0) >= min_mentions} or treatments
    max_mentions     = max(t.get("mentions", 0) for t in eligible.values()) or 1
    max_side_effects = max(len(t.get("common_side_effects", [])) for t in eligible.values()) or 1

    best_name, best_score = None, -1.0
    for name, data in eligible.items():
        mentions        = data.get("mentions", 0)
        pos_pct         = data.get("positive_sentiment_percentage", 0)
        neg_pct         = data.get("negative_sentiment_percentage", 0)
        mention_score   = math.log1p(mentions) / math.log1p(max_mentions)
        sentiment_score = pos_pct / 100
        balance_score   = (pos_pct - neg_pct + 100) / 200
        side_fx_score   = 1 - (len(data.get("common_side_effects", [])) / max_side_effects)
        composite       = mention_score * 0.35 + sentiment_score * 0.30 + balance_score * 0.20 + side_fx_score * 0.15
        if composite > best_score:
            best_score, best_name = composite, name

    return best_name.title() if best_name else "N/A"


def _credibility_insight(credibility_summary: dict):
    if not credibility_summary:
        return
    reddit = credibility_summary.get("reddit", {})
    pubmed = credibility_summary.get("pubmed", {})
    r_score = reddit.get("average_score", 0)
    p_score = pubmed.get("average_score", 0)
    r_count = reddit.get("count", 0)
    p_count = pubmed.get("count", 0)
    _insight(
        f"Reddit posts score an average of <strong>{r_score}/100</strong> across {r_count} posts — "
        f"valuable for capturing real patient experiences but inherently anecdotal. "
        f"PubMed abstracts score <strong>{p_score}/100</strong> across {p_count} articles — "
        f"peer-reviewed and clinically grounded. "
        f"Together they provide a more complete picture than either source alone."
    )


def _sentiment_insight(treatments: dict):
    if not treatments:
        return
    total_mentions = sum(d.get("mentions", 0) for d in treatments.values()) or 1
    overall_pos = sum(
        d.get("positive_sentiment_percentage", 0) * d.get("mentions", 0)
        for d in treatments.values()
    ) / total_mentions

    most_positive = max(treatments.items(), key=lambda x: x[1].get("positive_sentiment_percentage", 0))
    most_negative = max(treatments.items(), key=lambda x: x[1].get("negative_sentiment_percentage", 0))

    _insight(
        f"Overall, <strong>{overall_pos:.0f}%</strong> of treatment mentions carry positive sentiment. "
        f"<strong>{most_positive[0].title()}</strong> has the highest positive sentiment at "
        f"{most_positive[1].get('positive_sentiment_percentage', 0):.0f}%, while "
        f"<strong>{most_negative[0].title()}</strong> has the most negative sentiment at "
        f"{most_negative[1].get('negative_sentiment_percentage', 0):.0f}%. "
        f"Sentiment reflects how patients describe their experience — not clinical efficacy."
    )


def _side_effects_insight(overall_side_effects: list, treatments: dict):
    top_fx = None
    if overall_side_effects:
        item = overall_side_effects[0]
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            top_fx = f"{str(item[0]).title()} (reported {item[1]} times)"
        elif isinstance(item, dict):
            top_fx = f"{item.get('side_effect', '').title()} (reported {item.get('frequency', 0)} times)"

    treatments_with_fx = sum(
        1 for d in treatments.values() if d.get("common_side_effects")
    )
    fx_line = f"The most frequently reported side effect is <strong>{top_fx}</strong>. " if top_fx else ""
    _insight(
        f"{fx_line}"
        f"Side effects were identified for <strong>{treatments_with_fx}</strong> out of "
        f"<strong>{len(treatments)}</strong> treatments. "
        f"These are extracted directly from patient descriptions — capturing real-world tolerability "
        f"that clinical trials often underreport."
    )


def _timeline_insight(treatments: dict):
    tl_treatments = [
        (name, d["timeline"]["avg_days"])
        for name, d in treatments.items()
        if d.get("timeline", {}).get("avg_days") is not None
    ]
    if not tl_treatments:
        _insight("Not enough timeline data was found in this analysis to draw conclusions.")
        return

    fastest = min(tl_treatments, key=lambda x: x[1])
    slowest = max(tl_treatments, key=lambda x: x[1])
    _insight(
        f"Timeline data was extracted from {len(tl_treatments)} treatments. "
        f"<strong>{fastest[0].title()}</strong> has the shortest average timeline at "
        f"<strong>{fastest[1]} days</strong>, while "
        f"<strong>{slowest[0].title()}</strong> takes the longest at "
        f"<strong>{slowest[1]} days</strong> on average. "
        f"These figures are derived from patient-reported durations — not prescribed treatment lengths."
    )


def display_treatment_insights(insights: Dict[str, Any]) -> None:
    condition = insights.get("condition", "Unknown")
    total_posts = insights.get("total_posts_analyzed", 0)
    overall_side_effects = insights.get("overall_side_effects", [])

    raw_treatments = insights.get("treatments", [])
    if isinstance(raw_treatments, list):
        treatments = {
            t["treatment_name"]: {
                "mentions": t.get("mention_count", 0),
                "positive_sentiment_percentage": t.get("positive_sentiment_percentage", 0),
                "negative_sentiment_percentage": t.get("negative_sentiment_percentage", 0),
                "neutral_sentiment_percentage": t.get("neutral_sentiment_percentage", 0),
                "average_sentiment_score": t.get("average_sentiment_score", 0),
                "common_side_effects": t.get("common_side_effects", []),
                "timeline": t.get("timeline", {}),
                "sources": t.get("source_posts", []),
            }
            for t in raw_treatments
        }
    else:
        treatments = raw_treatments

    # Overview metrics
    st.markdown(f"<div class='section-header'>Overview — {condition.title()}</div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Documents Analyzed", total_posts)
    with col2:
        st.metric("Treatments Identified", len(treatments))
    with col3:
        st.metric("Total Mentions", sum(t.get("mentions", 0) for t in treatments.values()))

    if not treatments:
        st.info("No treatment data available.")
        return

    st.markdown("---")
    render_best_treatment_summary(treatments, condition)
    _insight(
        f"Based on a weighted composite of evidence volume, sentiment, and side effects, "
        f"the top-ranked treatment for <strong>{condition.title()}</strong> is "
        f"<strong>{_top_treatment(treatments)}</strong>. "
        f"This ranking balances how much data exists with how positively patients respond — "
        f"not just which treatment is mentioned most."
    )

    st.markdown("---")
    render_credibility(insights.get("credibility_summary"))
    _credibility_insight(insights.get("credibility_summary"))

    st.markdown("---")
    render_treatment_comparison(treatments)
    _insight(
        f"Across all analyzed documents, <strong>{len(treatments)}</strong> distinct treatments were identified "
        f"for <strong>{condition.title()}</strong>. "
        f"The chart above shows mention frequency colored by positive sentiment — "
        f"treatments in green are both frequently discussed and positively received."
    )

    st.markdown("---")
    render_sentiment_analysis(treatments)
    _sentiment_insight(treatments)

    st.markdown("---")
    render_side_effects(overall_side_effects, treatments)
    _side_effects_insight(overall_side_effects, treatments)

    st.markdown("---")
    render_timelines(treatments)
    _timeline_insight(treatments)

    st.markdown("---")
    render_sources(treatments)
    all_sources = set(s for d in treatments.values() for s in d.get("sources", []))
    _insight(
        f"All <strong>{len(all_sources)}</strong> insights above are traceable to their original sources. "
        f"Reddit links point to the exact post; PubMed links open the clinical abstract. "
        f"This transparency allows you to verify any claim directly."
    )


if __name__ == "__main__":
    main()
