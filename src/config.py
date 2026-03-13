"""
Configuration management for Apollo system.
"""

import os
import yaml
import logging
from typing import Dict, Any


def load_config(config_path: str = None) -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to configuration file. If None, uses development config.
        
    Returns:
        Configuration dictionary
    """
    if config_path is None:
        # Default to development config
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "development.yaml")
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        logging.warning(f"Configuration file {config_path} not found. Using defaults.")
        return get_default_config()


def get_default_config() -> Dict[str, Any]:
    """Get default configuration when config file is not available."""
    return {
        "reddit": {
            "client_id": "your_reddit_client_id_here",
            "client_secret": "your_reddit_client_secret_here",
            "user_agent": "apollo-prototype:v1.0 (by /u/yourusername)"
        },
        "database": {
            "url": "sqlite:///apollo_dev.db",
            "enable_caching": True,
            "cache_max_age_hours": 24
        },
        "nlp": {
            "spacy_model": "en_core_web_sm",
            "sentiment_threshold": 0.1,
            "context_window_size": 50
        },
        "api": {
            "host": "localhost",
            "port": 8000,
            "debug": True
        },
        "dashboard": {
            "host": "localhost",
            "port": 8501,
            "title": "Apollo - Treatment Intelligence"
        },
        "logging": {
            "level": "INFO"
        }
    }


def setup_logging(config: Dict[str, Any]):
    """
    Setup logging configuration.
    
    Args:
        config: Configuration dictionary
    """
    log_config = config.get("logging", {})
    log_level = log_config.get("level", "INFO")
    log_format = log_config.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format
    )