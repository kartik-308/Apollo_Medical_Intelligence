#!/usr/bin/env python3
"""
Apollo Dashboard launcher.

Starts the Streamlit dashboard for the Apollo treatment intelligence platform.
"""

import sys
import os
import subprocess
import yaml

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def load_config(config_path: str = "config/development.yaml") -> dict:
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"Configuration file {config_path} not found. Using defaults.")
        return {
            "dashboard": {"host": "localhost", "port": 8501}
        }


def main():
    """Main entry point for dashboard."""
    # Load configuration
    config = load_config()
    
    # Get dashboard configuration
    dashboard_config = config.get("dashboard", {})
    host = dashboard_config.get("host", "localhost")
    port = dashboard_config.get("port", 8501)
    
    print(f"🎯 Starting Apollo Dashboard...")
    print(f"📍 Dashboard will be available at: http://{host}:{port}")
    print(f"⚠️  Make sure the API server is running at http://localhost:8000")
    
    # Start Streamlit from the dashboard directory
    dashboard_dir = os.path.join(os.path.dirname(__file__), 'src', 'dashboard')
    
    cmd = [
        "streamlit", "run", 
        "app.py",
        "--server.address", host,
        "--server.port", str(port),
        "--browser.gatherUsageStats", "false"
    ]
    
    try:
        subprocess.run(cmd, cwd=dashboard_dir, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to start dashboard: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n👋 Dashboard stopped by user")
    except FileNotFoundError:
        print("❌ Streamlit not found. Please install requirements: pip install -r requirements.txt")
        sys.exit(1)


if __name__ == "__main__":
    main()