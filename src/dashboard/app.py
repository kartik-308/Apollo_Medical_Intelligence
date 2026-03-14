"""
Main Streamlit dashboard application.
"""

import streamlit as st
import requests
import logging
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

    st.markdown("---")
    render_credibility(insights.get("credibility_summary"))

    st.markdown("---")
    render_treatment_comparison(treatments)

    st.markdown("---")
    render_sentiment_analysis(treatments)

    st.markdown("---")
    render_side_effects(overall_side_effects, treatments)

    st.markdown("---")
    render_timelines(treatments)

    st.markdown("---")
    render_sources(treatments)


if __name__ == "__main__":
    main()
