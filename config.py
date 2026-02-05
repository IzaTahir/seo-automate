"""
Configuration module for WooCommerce SEO Automation.
Loads credentials from environment variables.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # WooCommerce Settings
    WOO_STORE_URL = os.getenv("WOO_STORE_URL", "").rstrip("/")
    WOO_CONSUMER_KEY = os.getenv("WOO_CONSUMER_KEY", "")
    WOO_CONSUMER_SECRET = os.getenv("WOO_CONSUMER_SECRET", "")
    WOO_API_VERSION = "wc/v3"
    
    # Gemini Settings
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = "gemini-2.0-flash"  # Latest free stable model
    
    # Processing Settings
    PRODUCTS_PER_PAGE = 20
    UPDATE_DELAY_MIN = 2
    UPDATE_DELAY_MAX = 4
    REQUEST_TIMEOUT = 60
    MAX_RETRIES = 3
    
    # Batch Processing Settings
    BATCH_SIZE = 5  # Products per Gemini API call (5-10 recommended)
    GEMINI_BATCH_DELAY = 2  # Delay between Gemini batch calls (seconds)
    
    # Rank Math Meta Keys
    RANK_MATH_TITLE_KEY = "rank_math_title"
    RANK_MATH_DESC_KEY = "rank_math_description"
    RANK_MATH_FOCUS_KEY = "rank_math_focus_keyword"
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration values."""
        required = [
            ("WOO_STORE_URL", cls.WOO_STORE_URL),
            ("WOO_CONSUMER_KEY", cls.WOO_CONSUMER_KEY),
            ("WOO_CONSUMER_SECRET", cls.WOO_CONSUMER_SECRET),
            ("GEMINI_API_KEY", cls.GEMINI_API_KEY),
        ]
        
        missing = [name for name, value in required if not value]
        
        if missing:
            print(f"[ERROR] Missing configuration: {', '.join(missing)}")
            return False
        return True

