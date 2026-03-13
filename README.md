# Apollo Treatment Intelligence

A crowdsourced treatment intelligence platform that analyzes patient discussions from Reddit to provide structured treatment insights using NLP.

## 🚀 Quick Start

### Option 1: Demo Mode (No Reddit API Required)
```bash
# Terminal 1: Start demo API
python demo_mode.py

# Terminal 2: Start dashboard
python dashboard_launcher.py

# Browser: Go to http://localhost:8501
```

### Option 2: Full Mode (Requires Reddit API)
```bash
# 1. Set up Reddit API credentials
cp config/development.yaml.template config/development.yaml
# Edit config/development.yaml with your Reddit API credentials

# 2. Start API server
python run_api.py

# 3. Start dashboard
python run_dashboard.py

# 4. Open browser to http://localhost:8501
```

## 📋 Prerequisites

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

## 🎯 Features

- **Data Collection**: Fetches patient discussions from Reddit
- **NLP Processing**: Extracts treatments, sentiment, side effects, and timelines
- **Insight Aggregation**: Combines results into statistical summaries
- **Interactive Dashboard**: Visualizes insights through charts and tables
- **Source Traceability**: Links back to original Reddit posts

## 🏗️ Architecture

```
├── src/
│   ├── scraper/          # Reddit data collection
│   ├── nlp/              # Treatment, sentiment, side effect extraction
│   ├── insights/         # Statistical aggregation
│   ├── api/              # FastAPI backend
│   ├── dashboard/        # Streamlit frontend
│   └── resources/        # Keyword lists and configurations
├── config/               # Configuration files
├── data/                 # Sample data
├── run_api.py           # API server launcher
├── run_dashboard.py     # Dashboard launcher
├── dashboard_launcher.py # Simple dashboard launcher
└── demo_mode.py         # Demo API with mock data
```

## 🔧 Usage

1. **Enter a medical condition** (e.g., "PCOS", "diabetes", "acne")
2. **Click "Analyze Treatment Insights"**
3. **Explore the results**:
   - Treatment comparison rankings
   - Sentiment analysis distribution
   - Side effects frequency tables
   - Recovery timeline comparisons
   - Source links to Reddit posts

## 🎭 Demo Mode

Demo mode provides realistic mock data without requiring Reddit API access:
- 3 sample treatments (Metformin, Inositol, Birth Control)
- Realistic sentiment distributions
- Common side effects and timelines
- Mock source links

Perfect for demonstrations and testing the dashboard functionality.

## 🛠️ Reddit API Setup (Optional)

1. Go to https://www.reddit.com/prefs/apps
2. Create a new "script" app
3. Copy `config/development.yaml.template` to `config/development.yaml`
4. Add your client ID, secret, and user agent

## 📊 Example Analysis

Try analyzing these conditions:
- **PCOS** - Polycystic Ovary Syndrome
- **Diabetes** - Type 1 or Type 2 diabetes
- **Acne** - Skin condition treatments
- **Depression** - Mental health treatments
- **Migraine** - Headache and migraine treatments

## 🏆 Hackathon Ready

This prototype is optimized for hackathon demonstrations:
- Quick setup with demo mode
- Clean, intuitive interface
- Comprehensive visualizations
- Real-time analysis pipeline
- Source traceability for credibility

Built with FastAPI, Streamlit, spaCy, and Plotly for a modern, responsive experience.