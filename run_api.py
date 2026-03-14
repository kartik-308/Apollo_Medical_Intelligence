#!/usr/bin/env python3
"""
Apollo API server launcher.

Starts the FastAPI backend server for the Apollo treatment intelligence platform.
"""

import sys
import os
import logging
import yaml
import uvicorn

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.api.main import app


def load_config(config_path: str = "config/development.yaml") -> dict:
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"Configuration file {config_path} not found. Using defaults.")
        return {
            "api": {"host": "localhost", "port": 8000, "debug": True},
            "logging": {"level": "INFO"}
        }


def setup_logging(config: dict):
    """Setup logging configuration."""
    log_level = config.get("logging", {}).get("level", "INFO")
    logging.basicConfig(
        level=getattr(logging, log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


def main():
    """Main entry point for API server."""
    # Load configuration
    config = load_config()
    setup_logging(config)
    
    # Get API configuration
    api_config = config.get("api", {})
    host = api_config.get("host", "localhost")
    port = api_config.get("port", 8000)
    debug = api_config.get("debug", True)
    
    print(f"🚀 Starting Apollo API server...")
    print(f"📍 Server will be available at: http://{host}:{port}")
    print(f"📖 API documentation: http://{host}:{port}/docs")
    print(f"🔧 Debug mode: {'enabled' if debug else 'disabled'}")
    
    # Start the server (reload disabled to avoid venv file-watch conflicts)
    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info" if debug else "warning"
    )


if __name__ == "__main__":
    main()