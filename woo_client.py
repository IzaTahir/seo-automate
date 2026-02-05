"""
WooCommerce REST API Client.
Handles product fetching and updating with pagination support.
"""

import time
import requests
from typing import Generator, Optional
from config import Config


class WooCommerceClient:
    """Client for WooCommerce REST API v3."""
    
    def __init__(self):
        self.base_url = f"{Config.WOO_STORE_URL}/wp-json/{Config.WOO_API_VERSION}"
        self.auth = (Config.WOO_CONSUMER_KEY, Config.WOO_CONSUMER_SECRET)
        self.session = requests.Session()
        self.session.auth = self.auth
    
    def _request(
        self, 
        method: str, 
        endpoint: str, 
        params: Optional[dict] = None,
        json_data: Optional[dict] = None,
        retries: int = Config.MAX_RETRIES
    ) -> Optional[requests.Response]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(retries):
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_data,
                    timeout=Config.REQUEST_TIMEOUT
                )
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                print(f"[WARN] Request failed (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    print(f"[ERROR] All retries exhausted for {endpoint}")
                    return None
        return None
    
    def get_products_paginated(self) -> Generator[dict, None, None]:
        """
        Fetch all products with pagination.
        Yields individual product dictionaries.
        """
        page = 1
        
        while True:
            print(f"[INFO] Fetching products page {page}...")
            
            response = self._request(
                method="GET",
                endpoint="products",
                params={
                    "per_page": Config.PRODUCTS_PER_PAGE,
                    "page": page,
                    "status": "publish"
                }
            )
            
            if not response:
                print(f"[ERROR] Failed to fetch page {page}, stopping pagination")
                break
            
            products = response.json()
            
            if not products:
                print(f"[INFO] No more products found. Total pages: {page - 1}")
                break
            
            for product in products:
                yield product
            
            total_pages = int(response.headers.get("X-WP-TotalPages", 1))
            print(f"[INFO] Page {page}/{total_pages} - Fetched {len(products)} products")
            
            if page >= total_pages:
                break
            
            page += 1
    
    def get_product_meta(self, product: dict, meta_key: str) -> Optional[str]:
        """Extract meta value from product meta_data array."""
        meta_data = product.get("meta_data", [])
        for meta in meta_data:
            if meta.get("key") == meta_key:
                return meta.get("value")
        return None
    
    def update_product(self, product_id: int, data: dict) -> bool:
        """
        Update a product via PUT request.
        Returns True on success, False on failure.
        """
        response = self._request(
            method="PUT",
            endpoint=f"products/{product_id}",
            json_data=data
        )
        
        return response is not None and response.status_code == 200
    
    def build_update_payload(
        self,
        description: str,
        short_description: str,
        seo_title: str,
        meta_description: str,
        focus_keyword: str = ""
    ) -> dict:
        """Build the payload for product update including Rank Math focus keyword."""
        meta_data = [
            {
                "key": Config.RANK_MATH_TITLE_KEY,
                "value": seo_title
            },
            {
                "key": Config.RANK_MATH_DESC_KEY,
                "value": meta_description
            }
        ]
        
        # Only add focus keyword if not empty
        if focus_keyword and focus_keyword.strip():
            meta_data.append({
                "key": Config.RANK_MATH_FOCUS_KEY,
                "value": focus_keyword.strip()
            })
        
        return {
            "description": description,
            "short_description": short_description,
            "meta_data": meta_data
        }

