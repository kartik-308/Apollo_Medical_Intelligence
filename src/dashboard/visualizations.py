"""
Chart generation utilities for dashboard visualizations.
"""

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import List, Dict, Any, Optional


def create_treatment_chart(treatments: Dict[str, Any]) -> go.Figure:
    """
    Create bar chart for treatment mention counts.
    
    Args:
        treatments: Dictionary of treatment insights
        
    Returns:
        Plotly figure object
    """
    if not treatments:
        fig = go.Figure()
        fig.add_annotation(
            text="No treatment data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Prepare data
    treatment_names = []
    mention_counts = []
    positive_sentiment = []
    
    for name, data in treatments.items():
        treatment_names.append(name.title())
        mention_counts.append(data.get('mentions', 0))
        positive_sentiment.append(data.get('positive_sentiment_percentage', 0))
    
    # Create bar chart
    fig = px.bar(
        x=treatment_names,
        y=mention_counts,
        color=positive_sentiment,
        color_continuous_scale='RdYlGn',
        title='Treatment Mentions with Sentiment Coloring',
        labels={'x': 'Treatment', 'y': 'Number of Mentions', 'color': 'Positive Sentiment %'}
    )
    
    fig.update_layout(
        xaxis_title="Treatment",
        yaxis_title="Number of Mentions",
        height=400,
        showlegend=False
    )
    
    return fig


def create_sentiment_chart(treatments: Dict[str, Any]) -> go.Figure:
    """
    Create pie chart for overall sentiment distribution.
    
    Args:
        treatments: Dictionary of treatment insights
        
    Returns:
        Plotly figure object
    """
    if not treatments:
        fig = go.Figure()
        fig.add_annotation(
            text="No sentiment data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Calculate overall sentiment distribution
    total_positive = sum(data.get('positive_sentiment_percentage', 0) * data.get('mentions', 0) for data in treatments.values())
    total_negative = sum(data.get('negative_sentiment_percentage', 0) * data.get('mentions', 0) for data in treatments.values())
    total_neutral = sum(data.get('neutral_sentiment_percentage', 0) * data.get('mentions', 0) for data in treatments.values())
    total_mentions = sum(data.get('mentions', 0) for data in treatments.values())
    
    if total_mentions == 0:
        fig = go.Figure()
        fig.add_annotation(
            text="No sentiment data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Normalize percentages
    overall_positive = (total_positive / total_mentions) if total_mentions > 0 else 0
    overall_negative = (total_negative / total_mentions) if total_mentions > 0 else 0
    overall_neutral = (total_neutral / total_mentions) if total_mentions > 0 else 0
    
    # Create pie chart
    fig = px.pie(
        values=[overall_positive, overall_negative, overall_neutral],
        names=['Positive', 'Negative', 'Neutral'],
        title='Overall Sentiment Distribution',
        color_discrete_sequence=['#2E8B57', '#DC143C', '#808080']
    )
    
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(height=400)
    
    return fig


def create_timeline_chart(treatments: Dict[str, Any]) -> go.Figure:
    """
    Create bar chart for recovery timeline comparison.
    
    Args:
        treatments: Dictionary of treatment insights
        
    Returns:
        Plotly figure object
    """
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
        fig = go.Figure()
        fig.add_annotation(
            text="No timeline data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Create bar chart
    df = pd.DataFrame(timeline_data)
    df = df.sort_values('Average Days')
    
    fig = px.bar(
        df,
        x='Treatment',
        y='Average Days',
        color='Recovery Mentions',
        color_continuous_scale='Blues',
        title='Average Recovery Timeline by Treatment',
        hover_data=['Min Days', 'Max Days', 'Recovery Mentions']
    )
    
    fig.update_layout(
        xaxis_title="Treatment",
        yaxis_title="Average Recovery Time (Days)",
        height=400
    )
    
    return fig


def create_side_effects_chart(overall_side_effects: List[Dict[str, Any]]) -> go.Figure:
    """
    Create horizontal bar chart for side effects frequency.
    
    Args:
        overall_side_effects: List of side effect frequency data
        
    Returns:
        Plotly figure object
    """
    if not overall_side_effects:
        fig = go.Figure()
        fig.add_annotation(
            text="No side effects data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Prepare data
    side_effects = []
    frequencies = []
    
    for item in overall_side_effects:
        if isinstance(item, dict):
            side_effects.append(item.get('side_effect', '').title())
            frequencies.append(item.get('frequency', 0))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            side_effects.append(str(item[0]).title())
            frequencies.append(item[1])
    
    if not side_effects:
        fig = go.Figure()
        fig.add_annotation(
            text="No valid side effects data",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Create horizontal bar chart
    fig = px.bar(
        x=frequencies,
        y=side_effects,
        orientation='h',
        title='Most Common Side Effects',
        color=frequencies,
        color_continuous_scale='Reds'
    )
    
    fig.update_layout(
        xaxis_title="Frequency",
        yaxis_title="Side Effect",
        height=max(300, len(side_effects) * 30),
        showlegend=False
    )
    
    return fig


def create_treatment_sentiment_comparison(treatments: Dict[str, Any]) -> go.Figure:
    """
    Create grouped bar chart comparing sentiment across treatments.
    
    Args:
        treatments: Dictionary of treatment insights
        
    Returns:
        Plotly figure object
    """
    if not treatments:
        fig = go.Figure()
        fig.add_annotation(
            text="No treatment data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Prepare data
    treatment_names = []
    positive_pct = []
    negative_pct = []
    neutral_pct = []
    
    for name, data in treatments.items():
        treatment_names.append(name.title())
        positive_pct.append(data.get('positive_sentiment_percentage', 0))
        negative_pct.append(data.get('negative_sentiment_percentage', 0))
        neutral_pct.append(data.get('neutral_sentiment_percentage', 0))
    
    # Create grouped bar chart
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Positive',
        x=treatment_names,
        y=positive_pct,
        marker_color='#2E8B57'
    ))
    
    fig.add_trace(go.Bar(
        name='Negative',
        x=treatment_names,
        y=negative_pct,
        marker_color='#DC143C'
    ))
    
    fig.add_trace(go.Bar(
        name='Neutral',
        x=treatment_names,
        y=neutral_pct,
        marker_color='#808080'
    ))
    
    fig.update_layout(
        title='Sentiment Distribution by Treatment',
        xaxis_title='Treatment',
        yaxis_title='Percentage',
        barmode='group',
        height=400
    )
    
    return fig