"""
Product Processor.
Orchestrates fetching, filtering, content generation, and updating.
"""

import time
import random
from typing import Optional
from config import Config
from woo_client import WooCommerceClient
from gemini_client import GeminiClient


class ProductProcessor:
    """Main processor for WooCommerce SEO automation."""
    
    def __init__(self):
        self.woo_client = WooCommerceClient()
        self.gemini_client = GeminiClient()
        
        # Statistics
        self.stats = {
            "total_fetched": 0,
            "skipped_has_seo": 0,
            "skipped_no_sku": 0,
            "processed_success": 0,
            "processed_failed": 0,
            "gemini_failed": 0,
            "update_failed": 0
        }
    
    def should_process_product(self, product: dict) -> tuple[bool, str]:
        """
        Determine if product should be processed.
        Returns (should_process, reason).
        """
        product_id = product.get("id", "N/A")
        product_name = product.get("name", "Unknown")
        
        # Check if SKU exists
        sku = product.get("sku", "")
        if not sku or sku.strip() == "":
            return False, f"No SKU (ID: {product_id}, Name: {product_name})"
        
        # Check if already has Rank Math SEO title
        existing_seo_title = self.woo_client.get_product_meta(
            product, 
            Config.RANK_MATH_TITLE_KEY
        )
        if existing_seo_title and existing_seo_title.strip():
            return False, f"Already has SEO title (ID: {product_id}, SKU: {sku})"
        
        return True, ""
    
    def process_single_product(self, product: dict) -> bool:
        """
        Process a single product: generate content and update.
        Returns True on success, False on failure.
        """
        product_id = product.get("id")
        product_name = product.get("name", "Unknown")
        product_sku = product.get("sku", "N/A")
        
        print(f"[PROCESS] Generating content for: {product_name} (SKU: {product_sku})")
        
        # Generate SEO content via Gemini
        content = self.gemini_client.generate_seo_content(product)
        
        if not content:
            print(f"[FAILED] Content generation failed for product ID: {product_id}")
            self.stats["gemini_failed"] += 1
            return False
        
        # Build update payload
        payload = self.woo_client.build_update_payload(
            description=content.get("description", ""),
            short_description=content.get("short_description", ""),
            seo_title=content.get("seo_title", ""),
            meta_description=content.get("meta_description", "")
        )
        
        # Update product in WooCommerce
        success = self.woo_client.update_product(product_id, payload)
        
        if success:
            print(f"[SUCCESS] Updated product ID: {product_id}")
            print(f"  - SEO Title: {content.get('seo_title', '')[:50]}...")
            return True
        else:
            print(f"[FAILED] Update failed for product ID: {product_id}")
            self.stats["update_failed"] += 1
            return False
    
    def run(self, dry_run: bool = False, limit: Optional[int] = None):
        """
        Main processing loop.
        
        Args:
            dry_run: If True, only fetch and filter, don't update.
            limit: Maximum number of products to process (None for all).
        """
        print("=" * 60)
        print("WooCommerce SEO Automation - Starting")
        print("=" * 60)
        
        if dry_run:
            print("[MODE] Dry run - no updates will be made")
        
        if limit:
            print(f"[MODE] Processing limit: {limit} products")
        
        print()
        
        processed_count = 0
        
        for product in self.woo_client.get_products_paginated():
            self.stats["total_fetched"] += 1
            
            # Check processing limit
            if limit and processed_count >= limit:
                print(f"[INFO] Reached processing limit of {limit}")
                break
            
            # Check if should process
            should_process, reason = self.should_process_product(product)
            
            if not should_process:
                if "No SKU" in reason:
                    self.stats["skipped_no_sku"] += 1
                else:
                    self.stats["skipped_has_seo"] += 1
                print(f"[SKIP] {reason}")
                continue
            
            # Process product
            if dry_run:
                print(f"[DRY-RUN] Would process: {product.get('name')} (ID: {product.get('id')})")
                processed_count += 1
                continue
            
            success = self.process_single_product(product)
            
            if success:
                self.stats["processed_success"] += 1
            else:
                self.stats["processed_failed"] += 1
            
            processed_count += 1
            
            # Rate limiting delay
            delay = random.uniform(Config.UPDATE_DELAY_MIN, Config.UPDATE_DELAY_MAX)
            print(f"[DELAY] Waiting {delay:.1f} seconds before next product...")
            time.sleep(delay)
        
        self._print_summary()
    
    def _print_summary(self):
        """Print processing summary."""
        print()
        print("=" * 60)
        print("PROCESSING SUMMARY")
        print("=" * 60)
        print(f"Total products fetched:     {self.stats['total_fetched']}")
        print(f"Skipped (already has SEO):  {self.stats['skipped_has_seo']}")
        print(f"Skipped (no SKU):           {self.stats['skipped_no_sku']}")
        print(f"Successfully processed:     {self.stats['processed_success']}")
        print(f"Failed to process:          {self.stats['processed_failed']}")
        print(f"  - Gemini failures:        {self.stats['gemini_failed']}")
        print(f"  - Update failures:        {self.stats['update_failed']}")
        print("=" * 60)

