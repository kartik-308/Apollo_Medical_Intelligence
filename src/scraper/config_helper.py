"""
Configuration helper for Reddit scraper.
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class ConfigHelper:
    """Helper class for loading Reddit API configuration."""
    
    @staticmethod
    def load_reddit_config(config_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Load Reddit API configuration from YAML file.
        
        Args:
            config_path: Path to configuration file (optional)
            
        Returns:
            Dictionary containing Reddit API configuration
        """
        if config_path is None:
            # Default to development config
            config_path = os.path.join(
                os.path.dirname(__file__), '..', '..', 'config', 'development.yaml'
            )
        
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            reddit_config = config.get('reddit', {})
            
            # Validate required fields
            required_fields = ['client_id', 'client_secret', 'user_agent']
            for field in required_fields:
                if not reddit_config.get(field):
                    logger.warning(f"Missing or empty Reddit config field: {field}")
            
            return reddit_config
            
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {config_path}")
            return {}
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML configuration: {e}")
            return {}
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return {}
    
    @staticmethod
    def create_scraper_from_config(config_path: Optional[str] = None) -> 'RedditScraper':
        """
        Create RedditScraper instance from configuration file.
        
        Args:
            config_path: Path to configuration file (optional)
            
        Returns:
            Configured RedditScraper instance
        """
        from .reddit_scraper import RedditScraper
        
        config = ConfigHelper.load_reddit_config(config_path)
        
        return RedditScraper(
            client_id=config.get('client_id', 'your_client_id'),
            client_secret=config.get('client_secret', 'your_client_secret'),
            user_agent=config.get('user_agent', 'apollo-prototype:v1.0')
        )