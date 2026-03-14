"""
Apollo Treatment Intelligence — Redesigned Dashboard
Turquoise Harmony theme, tabbed layout, professional UI.
"""

import streamlit as st
import requests
import logging
import math
from typing import Dict, Any

from components import (
    render_treatment_comparison,
    render_sentiment_analysis,
    render_side_effects,
    render_timelines,
    render_sources,
    render_credibility,
    render_best_treatment_summary
)

logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Apollo — Treatment Intelligence",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Turquoise Harmony palette ──────────────────────────────────────────────
# Primary:   #00B4D8  (vivid turquoise)
# Secondary: #0077B6  (deep ocean blue)
# Accent:    #90E0EF  (light sky)
# BG:        #03045E  (midnight navy) / #f0f9ff (light bg)
# Surface:   #ffffff
# Text:      #03045E
# ---------------------------------------------------------------------------

CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
  /* ── Base ── */
  html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
    background-color: #f0f9ff !important;
    color: #03045E !important;
  }

  /* ── Hide default Streamlit chrome ── */
  #MainMenu, footer, header { visibility: hidden; }
  .block-container { padding: 0 2rem 2rem 2rem !important; max-width: 1200px; }

  /* ── Top nav bar ── */
  .apollo-nav {
    background: linear-gradient(135deg, #0077B6 0%, #00B4D8 100%);
    padding: 1rem 2rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: -1rem -2rem 2rem -2rem;
    box-shadow: 0 2px 12px rgba(0,119,182,0.18);
  }
  .apollo-logo {
    font-size: 1.5rem;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -0.03em;
  }
  .apollo-logo span { color: #90E0EF; }
  .apollo-tagline { font-size: 0.78rem; color: rgba(255,255,255,0.75); margin-top: 2px; }

  /* ── Hero section ── */
  .hero {
    background: linear-gradient(135deg, #0077B6 0%, #00B4D8 100%);
    border-radius: 16px;
    padding: 2.5rem 2rem;
    text-align: center;
    margin-bottom: 2rem;
    box-shadow: 0 4px 24px rgba(0,180,216,0.2);
  }
  .hero h1 {
    font-size: 2.2rem;
    font-weight: 800;
    color: #ffffff;
    margin: 0 0 0.5rem 0;
    letter-spacing: -0.03em;
  }
  .hero p { font-size: 1rem; color: rgba(255,255,255,0.85); margin: 0; }

  /* ── Search card ── */
  .search-card {
    background: #ffffff;
    border-radius: 14px;
    padding: 2rem;
    box-shadow: 0 2px 16px rgba(0,119,182,0.1);
    margin-bottom: 2rem;
  }
  .search-card h3 {
    font-size: 1.1rem;
    font-weight: 700;
    color: #0077B6;
    margin: 0 0 1rem 0;
  }

  /* ── Input override ── */
  .stTextInput > div > div > input {
    border: 2px solid #90E0EF !important;
    border-radius: 8px !important;
    font-size: 1rem !important;
    padding: 0.6rem 1rem !important;
    color: #03045E !important;
    background: #f0f9ff !important;
  }
  .stTextInput > div > div > input:focus {
    border-color: #00B4D8 !important;
    box-shadow: 0 0 0 3px rgba(0,180,216,0.15) !important;
  }

  /* ── Primary button ── */
  .stButton > button {
    background: linear-gradient(135deg, #0077B6, #00B4D8) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    padding: 0.6rem 1.6rem !important;
    transition: opacity 0.2s;
    box-shadow: 0 2px 8px rgba(0,119,182,0.25) !important;
  }
  .stButton > button:hover { opacity: 0.88 !important; }
  .stButton > button:disabled { opacity: 0.45 !important; }

  /* ── Quick-pick condition pills ── */
  .pill-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1rem; }
  .pill {
    background: #e0f7fa;
    color: #0077B6;
    border: 1.5px solid #90E0EF;
    border-radius: 20px;
    padding: 0.3rem 0.9rem;
    font-size: 0.82rem;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.15s;
  }
  .pill:hover { background: #b2ebf2; }

  /* ── Metric cards ── */
  div[data-testid="metric-container"] {
    background: #ffffff !important;
    border: 1.5px solid #90E0EF !important;
    border-radius: 12px !important;
    padding: 1.2rem !important;
    box-shadow: 0 2px 8px rgba(0,119,182,0.07) !important;
  }
  div[data-testid="metric-container"] label {
    color: #0077B6 !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    color: #03045E !important;
    font-size: 1.8rem !important;
    font-weight: 800 !important;
  }

  /* ── Section header ── */
  .section-header {
    font-size: 0.72rem;
    font-weight: 700;
    color: #0077B6;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    padding: 0.5rem 0 0.4rem 0;
    border-bottom: 2px solid #90E0EF;
    margin-bottom: 1.2rem;
  }

  /* ── Rank cards ── */
  .rank-card {
    background: #ffffff;
    border: 1.5px solid #e0f7fa;
    border-radius: 12px;
    padding: 1.3rem 1.5rem;
    margin-bottom: 0.5rem;
    box-shadow: 0 2px 8px rgba(0,119,182,0.06);
  }
  .rank-card.gold   { border-left: 4px solid #FFB703; }
  .rank-card.silver { border-left: 4px solid #90E0EF; }
  .rank-card.bronze { border-left: 4px solid #48CAE4; }
  .rank-label { font-size: 0.68rem; color: #0077B6; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 600; }
  .rank-name  { font-size: 1.2rem; font-weight: 800; color: #03045E; margin: 0.25rem 0 0.7rem 0; }
  .rank-stat  { font-size: 0.82rem; color: #5a7a8a; margin: 0.18rem 0; }
  .rank-stat span { color: #0077B6; font-weight: 600; }

  /* ── Summary / insight box ── */
  .summary-box {
    background: #e0f7fa;
    border: 1px solid #90E0EF;
    border-left: 4px solid #00B4D8;
    border-radius: 8px;
    padding: 0.9rem 1.2rem;
    color: #03045E;
    font-size: 0.88rem;
    line-height: 1.7;
    margin: 0.8rem 0;
  }

  /* ── Tabs ── */
  .stTabs [data-baseweb="tab-list"] {
    gap: 0.5rem;
    background: transparent;
    border-bottom: 2px solid #90E0EF;
    padding-bottom: 0;
  }
  .stTabs [data-baseweb="tab"] {
    background: #e0f7fa;
    border-radius: 8px 8px 0 0;
    color: #0077B6 !important;
    font-weight: 600;
    font-size: 0.88rem;
    padding: 0.5rem 1.2rem;
    border: 1.5px solid #90E0EF;
    border-bottom: none;
  }
  .stTabs [aria-selected="true"] {
    background: #ffffff !important;
    color: #03045E !important;
    border-color: #00B4D8 !important;
  }
  .stTabs [data-baseweb="tab-panel"] {
    background: #ffffff;
    border: 1.5px solid #90E0EF;
    border-top: none;
    border-radius: 0 0 12px 12px;
    padding: 1.5rem;
  }

  /* ── Expander ── */
  details {
    border: 1.5px solid #90E0EF !important;
    border-radius: 8px !important;
    background: #ffffff !important;
  }
  details summary { color: #0077B6 !important; font-weight: 600; }

  /* ── Dataframe ── */
  .stDataFrame { border: 1.5px solid #90E0EF; border-radius: 8px; }

  /* ── Divider ── */
  hr { border-color: #90E0EF; margin: 1.5rem 0; }

  /* ── Success / error ── */
  .success-badge {
    display: inline-block;
    background: #d1fae5;
    color: #065f46;
    border-radius: 20px;
    padding: 0.2rem 0.8rem;
    font-size: 0.78rem;
    font-weight: 600;
    margin-bottom: 1rem;
  }
</style>
"""


# ── API call ────────────────────────────────────────────────────────────────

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
        return {"success": False, "error_message": "Cannot connect to API server at http://localhost:8000. Make sure `python run_api.py` is running."}
    except requests.exceptions.Timeout:
        return {"success": False, "error_message": "Request timed out. Try reducing the number of posts."}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "error_message": f"API error: {e}"}
    except Exception as e:
        return {"success": False, "error_message": str(e)}


# ── Helpers ─────────────────────────────────────────────────────────────────

def _insight(html: str):
    st.markdown(f"<div class='summary-box'>{html}</div>", unsafe_allow_html=True)


def _top_treatment(treatments: dict) -> str:
    if not treatments:
        return "N/A"
    min_mentions = 3
    eligible = {k: v for k, v in treatments.items() if v.get("mentions", 0) >= min_mentions} or treatments
    max_mentions = max(t.get("mentions", 0) for t in eligible.values()) or 1
    max_side_effects = max(len(t.get("common_side_effects", [])) for t in eligible.values()) or 1
    best_name, best_score = None, -1.0
    for name, data in eligible.items():
        mentions = data.get("mentions", 0)
        pos_pct = data.get("positive_sentiment_percentage", 0)
        neg_pct = data.get("negative_sentiment_percentage", 0)
        composite = (
            math.log1p(mentions) / math.log1p(max_mentions) * 0.35 +
            pos_pct / 100 * 0.30 +
            (pos_pct - neg_pct + 100) / 200 * 0.20 +
            (1 - len(data.get("common_side_effects", [])) / max_side_effects) * 0.15
        )
        if composite > best_score:
            best_score, best_name = composite, name
    return best_name.title() if best_name else "N/A"


def _normalize_treatments(raw):
    if isinstance(raw, list):
        return {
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
            for t in raw
        }
    return raw


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    st.markdown(CSS, unsafe_allow_html=True)

    # Nav bar
    st.markdown("""
    <div class="apollo-nav">
      <div>
        <div class="apollo-logo">Apollo<span>.</span></div>
        <div class="apollo-tagline">Treatment Intelligence Platform</div>
      </div>
      <div style="font-size:0.8rem; color:rgba(255,255,255,0.7);">Powered by Reddit · PubMed · NLP</div>
    </div>
    """, unsafe_allow_html=True)

    # Hero
    st.markdown("""
    <div class="hero">
      <h1>💊 AI-Powered Treatment Insights</h1>
      <p>Crowdsourced from thousands of patient experiences · Analyzed with NLP · Backed by PubMed</p>
    </div>
    """, unsafe_allow_html=True)

    # Search card
    st.markdown("<div class='search-card'>", unsafe_allow_html=True)
    st.markdown("<h3>🔍 Analyze a Medical Condition</h3>", unsafe_allow_html=True)

    col_input, col_btn, col_opts = st.columns([4, 1.5, 1.5])
    with col_input:
        condition = st.text_input(
            "condition",
            placeholder="e.g. PCOS, diabetes, acne, eczema...",
            label_visibility="collapsed"
        )
    with col_btn:
        analyze = st.button("Analyze", use_container_width=True, disabled=not (condition and condition.strip()))
    with col_opts:
        with st.expander("⚙️ Options"):
            max_posts = st.slider("Max posts", 50, 500, 200, 50)
            refresh_cache = st.checkbox("Refresh cache")

    # Quick-pick pills (purely visual — user can type the condition)
    st.markdown("""
    <div style="margin-top:0.8rem;">
      <div style="font-size:0.78rem; color:#0077B6; font-weight:600; margin-bottom:0.4rem;">POPULAR CONDITIONS</div>
      <div class="pill-row">
        <span class="pill">PCOS</span>
        <span class="pill">Diabetes</span>
        <span class="pill">Acne</span>
        <span class="pill">Eczema</span>
        <span class="pill">Hypothyroidism</span>
        <span class="pill">Endometriosis</span>
        <span class="pill">Migraine</span>
        <span class="pill">Depression</span>
      </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # ── Analysis ──
    if analyze and condition:
        condition = condition.strip()
        with st.spinner(f"Analyzing '{condition}' — this may take 30–60 seconds..."):
            result = call_analysis_api(condition, max_posts, refresh_cache)

        if result.get("success"):
            insights = result.get("insights", {})
            processing_time = result.get("processing_time", 0)
            treatments = _normalize_treatments(insights.get("treatments", {}))

            if treatments:
                st.markdown(f"<div class='success-badge'>✓ Analysis completed in {processing_time:.1f}s</div>", unsafe_allow_html=True)
                display_results(insights, treatments, condition)
            else:
                st.warning(f"No treatments found for '{condition}'. Try a different or more specific term.")
        else:
            st.error(result.get("error_message", "Unknown error occurred."))
            with st.expander("Troubleshooting"):
                st.markdown("""
- Ensure the API is running: `python run_api.py`
- Try a more common medical term
- Reduce max posts and retry
""")
    elif not analyze:
        st.markdown("""
        <div style="text-align:center; padding:2rem; color:#5a7a8a; font-size:0.95rem;">
          Enter a condition above and click <strong style="color:#0077B6;">Analyze</strong> to get started.
        </div>
        """, unsafe_allow_html=True)


def display_results(insights: Dict[str, Any], treatments: dict, condition: str):
    total_posts = insights.get("total_posts_analyzed", 0)
    overall_side_effects = insights.get("overall_side_effects", [])

    # Overview metrics
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Documents Analyzed", total_posts)
    with c2:
        st.metric("Treatments Found", len(treatments))
    with c3:
        st.metric("Total Mentions", sum(t.get("mentions", 0) for t in treatments.values()))
    with c4:
        st.metric("Top Treatment", _top_treatment(treatments))

    st.markdown("<br>", unsafe_allow_html=True)

    # Tabbed layout
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏆 Rankings",
        "📊 Insights",
        "😊 Sentiment",
        "⚠️ Side Effects & Timelines",
        "🔗 Sources"
    ])

    with tab1:
        render_best_treatment_summary(treatments, condition)
        _insight(
            f"Top-ranked treatment for <strong>{condition.title()}</strong>: "
            f"<strong>{_top_treatment(treatments)}</strong>. "
            f"Ranking uses a weighted composite of evidence volume, sentiment, and side-effect burden."
        )

    with tab2:
        render_credibility(insights.get("credibility_summary"))
        st.markdown("---")
        render_treatment_comparison(treatments)
        _insight(
            f"<strong>{len(treatments)}</strong> treatments identified for <strong>{condition.title()}</strong>. "
            f"Bar color reflects positive sentiment — greener bars are both frequently discussed and well-received."
        )

    with tab3:
        render_sentiment_analysis(treatments)
        total_mentions = sum(d.get("mentions", 0) for d in treatments.values()) or 1
        overall_pos = sum(d.get("positive_sentiment_percentage", 0) * d.get("mentions", 0) for d in treatments.values()) / total_mentions
        most_positive = max(treatments.items(), key=lambda x: x[1].get("positive_sentiment_percentage", 0))
        _insight(
            f"Overall <strong>{overall_pos:.0f}%</strong> positive sentiment across all treatments. "
            f"<strong>{most_positive[0].title()}</strong> leads with "
            f"{most_positive[1].get('positive_sentiment_percentage', 0):.0f}% positive mentions."
        )

    with tab4:
        render_side_effects(overall_side_effects, treatments)
        st.markdown("---")
        render_timelines(treatments)

    with tab5:
        render_sources(treatments)
        all_sources = set(s for d in treatments.values() for s in d.get("sources", []))
        _insight(
            f"All <strong>{len(all_sources)}</strong> insights are traceable to their original source. "
            f"Reddit links open the exact post; PubMed links open the clinical abstract."
        )


if __name__ == "__main__":
    main()
