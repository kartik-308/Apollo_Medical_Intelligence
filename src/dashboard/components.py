"""
Reusable UI components for the dashboard.
"""

import streamlit as st
import pandas as pd
from typing import List, Dict, Any, Tuple
import plotly.express as px
import plotly.graph_objects as go


def render_treatment_comparison(treatments: Dict[str, Any]) -> None:
    """
    Render treatment comparison visualization with bar chart and ranking table.
    
    Args:
        treatments: Dictionary of treatment insights
    """
    st.markdown("### 💊 Treatment Comparison")
    
    if not treatments:
        st.info("No treatments found in the analysis")
        return
    
    # Prepare data for visualization
    treatment_data = []
    for name, data in treatments.items():
        treatment_data.append({
            'Treatment': name.title(),
            'Mentions': data.get('mentions', 0),
            'Positive Sentiment %': data.get('positive_sentiment_percentage', 0),
            'Average Recovery (days)': data.get('timeline', {}).get('avg_days'),
            'Sources': len(data.get('sources', []))
        })
    
    # Sort by mentions (descending)
    treatment_data.sort(key=lambda x: x['Mentions'], reverse=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Bar chart showing treatment mention counts
        if treatment_data:
            df = pd.DataFrame(treatment_data)
            
            fig = px.bar(
                df, 
                x='Treatment', 
                y='Mentions',
                title='Treatment Mentions Count',
                color='Positive Sentiment %',
                color_continuous_scale='RdYlGn',
                hover_data=['Positive Sentiment %', 'Sources']
            )
            
            fig.update_layout(
                xaxis_title="Treatment",
                yaxis_title="Number of Mentions",
                showlegend=False,
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Ranking table with key metrics
        st.markdown("**Treatment Rankings**")
        
        ranking_df = pd.DataFrame(treatment_data)
        ranking_df['Rank'] = range(1, len(ranking_df) + 1)
        
        # Format the display
        display_df = ranking_df[['Rank', 'Treatment', 'Mentions', 'Positive Sentiment %']].copy()
        display_df['Positive Sentiment %'] = display_df['Positive Sentiment %'].round(1)
        
        st.dataframe(
            display_df,
            hide_index=True,
            use_container_width=True,
            height=400
        )


def render_sentiment_analysis(treatments: Dict[str, Any]) -> None:
    """
    Render sentiment analysis visualization with pie chart and percentage displays.
    
    Args:
        treatments: Dictionary of treatment insights
    """
    st.markdown("### 😊 Sentiment Analysis")
    
    if not treatments:
        st.info("No sentiment data available")
        return
    
    # Calculate overall sentiment distribution
    total_positive = sum(data.get('positive_sentiment_percentage', 0) * data.get('mentions', 0) for data in treatments.values())
    total_negative = sum(data.get('negative_sentiment_percentage', 0) * data.get('mentions', 0) for data in treatments.values())
    total_neutral = sum(data.get('neutral_sentiment_percentage', 0) * data.get('mentions', 0) for data in treatments.values())
    total_mentions = sum(data.get('mentions', 0) for data in treatments.values())
    
    if total_mentions == 0:
        st.info("No sentiment data available")
        return
    
    # Normalize percentages
    overall_positive = (total_positive / total_mentions) if total_mentions > 0 else 0
    overall_negative = (total_negative / total_mentions) if total_mentions > 0 else 0
    overall_neutral = (total_neutral / total_mentions) if total_mentions > 0 else 0
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        # Overall sentiment pie chart
        sentiment_data = {
            'Sentiment': ['Positive', 'Negative', 'Neutral'],
            'Percentage': [overall_positive, overall_negative, overall_neutral],
            'Color': ['#2E8B57', '#DC143C', '#808080']
        }
        
        fig = px.pie(
            values=sentiment_data['Percentage'],
            names=sentiment_data['Sentiment'],
            title='Overall Sentiment Distribution',
            color_discrete_sequence=['#2E8B57', '#DC143C', '#808080']
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=300)
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Sentiment breakdown by treatment
        st.markdown("**Sentiment by Treatment**")
        
        sentiment_by_treatment = []
        for name, data in treatments.items():
            sentiment_by_treatment.append({
                'Treatment': name.title(),
                'Positive %': data.get('positive_sentiment_percentage', 0),
                'Negative %': data.get('negative_sentiment_percentage', 0),
                'Neutral %': data.get('neutral_sentiment_percentage', 0),
                'Avg Score': data.get('average_sentiment_score', 0)
            })
        
        # Sort by positive sentiment
        sentiment_by_treatment.sort(key=lambda x: x['Positive %'], reverse=True)
        
        df = pd.DataFrame(sentiment_by_treatment)
        
        # Format for display
        for col in ['Positive %', 'Negative %', 'Neutral %']:
            df[col] = df[col].round(1)
        df['Avg Score'] = df['Avg Score'].round(2)
        
        st.dataframe(df, hide_index=True, use_container_width=True)


def render_side_effects(overall_side_effects: List[Dict[str, Any]], treatments: Dict[str, Any]) -> None:
    """
    Render side effects frequency table and treatment-specific side effects.
    
    Args:
        overall_side_effects: List of overall side effect frequency data
        treatments: Dictionary of treatment insights
    """
    st.markdown("### ⚠️ Side Effects Analysis")
    
    if not overall_side_effects and not any(data.get('common_side_effects') for data in treatments.values()):
        st.info("No side effects data found in the analysis")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Overall side effects frequency table
        st.markdown("**Most Frequent Side Effects**")
        
        if overall_side_effects:
            # Handle both list of dicts and list of tuples format
            side_effects_data = []
            for item in overall_side_effects:
                if isinstance(item, dict):
                    side_effects_data.append({
                        'Side Effect': item.get('side_effect', '').title(),
                        'Frequency': item.get('frequency', 0)
                    })
                elif isinstance(item, (list, tuple)) and len(item) >= 2:
                    side_effects_data.append({
                        'Side Effect': str(item[0]).title(),
                        'Frequency': item[1]
                    })
            
            if side_effects_data:
                df = pd.DataFrame(side_effects_data)
                df = df.sort_values('Frequency', ascending=False)
                st.dataframe(df, hide_index=True, use_container_width=True)
            else:
                st.info("No side effects frequency data available")
        else:
            st.info("No overall side effects data available")
    
    with col2:
        # Side effects by treatment
        st.markdown("**Side Effects by Treatment**")
        
        treatment_side_effects = []
        for name, data in treatments.items():
            side_effects = data.get('common_side_effects', [])
            if side_effects:
                # Handle both string lists and tuple lists
                effects_str = []
                for effect in side_effects:
                    if isinstance(effect, (list, tuple)):
                        effects_str.append(f"{effect[0]} ({effect[1]})")
                    else:
                        effects_str.append(str(effect))
                
                treatment_side_effects.append({
                    'Treatment': name.title(),
                    'Common Side Effects': ', '.join(effects_str)
                })
        
        if treatment_side_effects:
            df = pd.DataFrame(treatment_side_effects)
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            st.info("No treatment-specific side effects data available")


def render_timelines(treatments: Dict[str, Any]) -> None:
    """
    Render recovery timeline information and comparison.
    
    Args:
        treatments: Dictionary of treatment insights
    """
    st.markdown("### ⏱️ Recovery Timelines")
    
    # Extract timeline data
    timeline_data = []
    for name, data in treatments.items():
        timeline = data.get('timeline', {})
        if timeline and timeline.get('avg_days') is not None:
            timeline_data.append({
                'Treatment': name.title(),
                'Average Days': timeline.get('avg_days'),
                'Min Days': timeline.get('min_days'),
                'Max Days': timeline.get('max_days'),
                'Recovery Mentions': timeline.get('recovery_mentions', 0)
            })
    
    if not timeline_data:
        st.info("No recovery timeline data found in the analysis")
        return
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Timeline comparison bar chart
        df = pd.DataFrame(timeline_data)
        df = df.sort_values('Average Days')
        
        fig = px.bar(
            df,
            x='Treatment',
            y='Average Days',
            title='Average Recovery Timeline by Treatment',
            color='Recovery Mentions',
            color_continuous_scale='Blues',
            hover_data=['Min Days', 'Max Days', 'Recovery Mentions']
        )
        
        fig.update_layout(
            xaxis_title="Treatment",
            yaxis_title="Average Recovery Time (Days)",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Timeline statistics table
        st.markdown("**Timeline Statistics**")
        
        display_df = df[['Treatment', 'Average Days', 'Recovery Mentions']].copy()
        st.dataframe(display_df, hide_index=True, use_container_width=True)


def render_sources(treatments: Dict[str, Any]) -> None:
    """
    Render source links to original Reddit posts with expandable sections.
    
    Args:
        treatments: Dictionary of treatment insights
    """
    st.markdown("### 🔗 Source References")
    
    # Collect all unique sources
    all_sources = set()
    treatment_sources = {}
    
    for name, data in treatments.items():
        sources = data.get('sources', [])
        if sources:
            treatment_sources[name] = sources
            all_sources.update(sources)
    
    if not all_sources:
        st.info("No source links available")
        return
    
    # Summary metrics
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Unique Sources", len(all_sources))
    with col2:
        st.metric("Treatments with Sources", len(treatment_sources))
    
    # Expandable sections for each treatment's sources
    for treatment_name, sources in treatment_sources.items():
        with st.expander(f"📋 {treatment_name.title()} Sources ({len(sources)} posts)"):
            for i, source in enumerate(sources, 1):
                # Make links clickable if they're full URLs
                if source.startswith('http'):
                    st.markdown(f"{i}. [{source}]({source})")
                else:
                    # Assume it's a Reddit path and make it a full URL
                    full_url = f"https://{source}" if not source.startswith('reddit.com') else f"https://{source}"
                    st.markdown(f"{i}. [{source}]({full_url})")
    
    # Option to show all sources in one list
    with st.expander("📑 All Sources Combined"):
        for i, source in enumerate(sorted(all_sources), 1):
            if source.startswith('http'):
                st.markdown(f"{i}. [{source}]({source})")
            else:
                full_url = f"https://{source}" if not source.startswith('reddit.com') else f"https://{source}"
                st.markdown(f"{i}. [{source}]({full_url})")


def render_credibility(credibility_summary: dict) -> None:
    """
    Render a source credibility comparison between Reddit and PubMed.

    Args:
        credibility_summary: Dict with 'reddit', 'pubmed', and 'recommendation' keys
    """
    st.markdown("### 🔬 Source Credibility")

    if not credibility_summary:
        st.info("No credibility data available")
        return

    reddit = credibility_summary.get("reddit", {})
    pubmed = credibility_summary.get("pubmed", {})
    recommendation = credibility_summary.get("recommendation", "")

    col1, col2 = st.columns(2)

    def label_color(label: str) -> str:
        return {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(label, "⚪")

    with col1:
        reddit_label = reddit.get("label", "N/A")
        st.markdown(f"#### {label_color(reddit_label)} Reddit")
        st.metric("Credibility Score", f"{reddit.get('average_score', 0)} / 100")
        st.caption(f"Based on {reddit.get('count', 0)} posts")
        st.info(reddit.get("description", ""))

    with col2:
        pubmed_label = pubmed.get("label", "N/A")
        st.markdown(f"#### {label_color(pubmed_label)} PubMed")
        st.metric("Credibility Score", f"{pubmed.get('average_score', 0)} / 100")
        st.caption(f"Based on {pubmed.get('count', 0)} articles")
        st.info(pubmed.get("description", ""))

    # Visual score comparison bar chart
    import plotly.graph_objects as go
    fig = go.Figure(go.Bar(
        x=["Reddit", "PubMed"],
        y=[reddit.get("average_score", 0), pubmed.get("average_score", 0)],
        marker_color=["#FF6B6B", "#4ECDC4"],
        text=[f"{reddit.get('average_score', 0)}", f"{pubmed.get('average_score', 0)}"],
        textposition="outside"
    ))
    fig.update_layout(
        title="Average Credibility Score by Source",
        yaxis=dict(range=[0, 105], title="Score (0-100)"),
        height=300,
        showlegend=False
    )
    st.plotly_chart(fig, use_container_width=True)

    st.caption(f"💡 {recommendation}")
