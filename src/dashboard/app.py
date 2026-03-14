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
    render_credibility
)
from visualizations import create_treatment_chart, create_sentiment_chart, create_timeline_chart

logger = logging.getLogger(__name__)

# Configure Streamlit page
st.set_page_config(
    page_title="Apollo Treatment Intelligence",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)


def call_analysis_api(condition: str, max_posts: int = 200, refresh_cache: bool = False) -> Dict[str, Any]:
    """
    Call the Apollo API to analyze a medical condition.
    
    Args:
        condition: Medical condition to analyze
        max_posts: Maximum number of posts to analyze
        refresh_cache: Whether to refresh cached data
        
    Returns:
        API response dictionary
    """
    try:
        response = requests.post(
            "http://localhost:8000/api/v1/analyze",
            json={
                "condition": condition,
                "max_posts": max_posts,
                "refresh_cache": refresh_cache
            },
            timeout=120  # Increased timeout for processing
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        logger.error("Failed to connect to API server")
        return {
            "success": False, 
            "error_message": "Cannot connect to Apollo API server. Please ensure the API is running on http://localhost:8000"
        }
    except requests.exceptions.Timeout:
        logger.error("API request timed out")
        return {
            "success": False,
            "error_message": "Analysis request timed out. Please try with fewer posts or a simpler condition."
        }
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP error: {e}")
        return {
            "success": False,
            "error_message": f"API request failed: {e}"
        }
    except Exception as e:
        logger.error(f"API call failed: {e}")
        return {"success": False, "error_message": str(e)}


def main():
    """Main dashboard application."""
    st.title("🏥 Apollo Treatment Intelligence")
    st.markdown("*Crowdsourced treatment insights from patient discussions*")
    
    # Sidebar with system description and input form
    with st.sidebar:
        st.header("📋 System Description")
        st.markdown("""
        Apollo analyzes patient discussions from Reddit to provide treatment insights:
        
        • **Data Collection**: Fetches relevant posts from medical subreddits
        • **NLP Processing**: Extracts treatments, sentiment, side effects, and timelines  
        • **Insight Aggregation**: Combines results into statistical summaries
        • **Visualization**: Presents insights through interactive charts
        
        All insights are traceable back to original Reddit posts.
        """)
        
        st.divider()
        
        st.header("🔍 Analysis Parameters")
        
        # Input form for medical condition
        condition = st.text_input(
            "Medical Condition",
            placeholder="Examples: PCOS, diabetes, acne",
            help="Enter the medical condition you want to analyze",
            key="condition_input"
        )
        
        # Advanced options in expander
        with st.expander("⚙️ Advanced Options"):
            max_posts = st.slider(
                "Maximum Posts to Analyze",
                min_value=50,
                max_value=500,
                value=200,
                step=50,
                help="More posts = more comprehensive analysis but longer processing time"
            )
            
            refresh_cache = st.checkbox(
                "Refresh Cache",
                value=False,
                help="Force fresh data collection (slower but most up-to-date)"
            )
        
        # Analyze button
        analyze_button = st.button(
            "🔍 Analyze Treatment Insights", 
            type="primary",
            use_container_width=True,
            disabled=not condition or not condition.strip()
        )
    
    # Main content area
    if analyze_button and condition:
        condition = condition.strip()
        
        # Show loading spinner with progress message
        with st.spinner(f"🔄 Analyzing discussions about **{condition}**..."):
            st.info("⏳ This may take 30-60 seconds depending on the number of posts...")
            
            # Call API
            result = call_analysis_api(condition, max_posts, refresh_cache)
            
        # Handle results
        if result.get("success"):
            insights = result.get("insights")
            processing_time = result.get("processing_time", 0)
            
            if insights and insights.get("treatments"):
                # Success message
                st.success(f"✅ Analysis completed in {processing_time:.1f} seconds")
                
                # Display insights
                display_treatment_insights(insights)
                
            else:
                st.warning(f"⚠️ No treatments found for '{condition}'. Try a different condition or check the spelling.")
                
        else:
            error_msg = result.get("error_message", "Unknown error occurred")
            st.error(f"❌ Analysis failed: {error_msg}")
            
            # Show troubleshooting tips
            with st.expander("🛠️ Troubleshooting Tips"):
                st.markdown("""
                **Common issues:**
                - API server not running: Start with `python run_api.py`
                - Reddit API limits: Try fewer posts or wait a few minutes
                - Condition not found: Try more common medical terms
                - Network issues: Check internet connection
                """)
    
    elif analyze_button and not condition:
        st.warning("⚠️ Please enter a medical condition to analyze")
    
    # Show example conditions when no analysis is running
    if not analyze_button:
        st.markdown("### 💡 Example Conditions to Try")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            **Hormonal Conditions:**
            - PCOS
            - Hypothyroidism
            - Endometriosis
            """)
            
        with col2:
            st.markdown("""
            **Metabolic Conditions:**
            - Diabetes
            - Insulin resistance
            - Metabolic syndrome
            """)
            
        with col3:
            st.markdown("""
            **Skin Conditions:**
            - Acne
            - Eczema
            - Psoriasis
            """)


def display_treatment_insights(insights: Dict[str, Any]) -> None:
    """
    Display the complete treatment insights with all visualizations.
    
    Args:
        insights: Treatment insights data from API
    """
    condition = insights.get("condition", "Unknown")
    total_posts = insights.get("total_posts_analyzed", 0)
    overall_side_effects = insights.get("overall_side_effects", [])

    # API returns treatments as a list — convert to dict keyed by treatment_name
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
    st.markdown(f"### 📊 Analysis Overview for **{condition}**")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Posts Analyzed", total_posts)
    with col2:
        st.metric("Treatments Found", len(treatments))
    with col3:
        total_mentions = sum(t.get("mentions", 0) for t in treatments.values())
        st.metric("Total Mentions", total_mentions)
    
    if not treatments:
        st.info("No treatment data available to display")
        return
    
    # Credibility comparison
    render_credibility(insights.get("credibility_summary"))

    # Treatment comparison (Task 10.2)
    render_treatment_comparison(treatments)
    
    # Sentiment analysis (Task 10.3)  
    render_sentiment_analysis(treatments)
    
    # Side effects and timelines (Task 10.4)
    render_side_effects(overall_side_effects, treatments)
    render_timelines(treatments)
    
    # Source links (Task 10.5)
    render_sources(treatments)


if __name__ == "__main__":
    main()