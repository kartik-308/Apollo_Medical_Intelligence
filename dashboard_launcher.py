#!/usr/bin/env python3
"""
Simple dashboard launcher that can be run from the project root.
"""

import sys
import os
import subprocess

def main():
    """Launch the Streamlit dashboard."""
    # Add src to Python path
    src_path = os.path.join(os.path.dirname(__file__), 'src')
    if src_path not in sys.path:
        sys.path.insert(0, src_path)
    
    print("🎯 Starting Apollo Dashboard...")
    print("📍 Dashboard will be available at: http://localhost:8501")
    print("⚠️  Make sure the API server is running at http://localhost:8000")
    
    # Change to the dashboard directory
    dashboard_dir = os.path.join(os.path.dirname(__file__), 'src', 'dashboard')
    
    # Start Streamlit from the dashboard directory
    cmd = [
        "streamlit", "run", 
        "app.py",
        "--server.address", "localhost",
        "--server.port", "8501",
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