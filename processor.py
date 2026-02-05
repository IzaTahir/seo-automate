"""
Product Processor.
Orchestrates BATCHED fetching, filtering, content generation, and updating.
"""

import time
import random
from typing import Optional, List
from config import Config
from woo_client import WooCommerceClient
from gemini_client import GeminiClient


class ProductProcessor:
    """Main processor for WooCommerce SEO automation with batch support."""
    
    def __init__(self):
        self.woo_client = WooCommerceClient()
        self.gemini_client = GeminiClient()
        
        # Statistics
        self.stats = {
            "total_fetched": 0,
            "skipped_has_seo": 0,
            "skipped_has_focus_keyword": 0,
            "skipped_no_sku": 0,
            "processed_success": 0,
            "processed_failed": 0,
            "gemini_failed": 0,
            "update_failed": 0,
            "batches_processed": 0
        }
        
        # Logging for skipped/failed products
        self.skipped_products = []
        self.failed_products = []
    
    def should_process_product(self, product: dict) -> tuple[bool, str]:
        """
        Determine if product should be processed.
        Returns (should_process, skip_reason_type).
        Skip if: no SKU, has rank_math_title, OR has rank_math_focus_keyword.
        """
        product_id = product.get("id", "N/A")
        product_name = product.get("name", "Unknown")
        sku = product.get("sku", "")
        
        # Check if SKU exists
        if not sku or sku.strip() == "":
            self.skipped_products.append({
                "id": product_id, 
                "name": product_name, 
                "reason": "no_sku"
            })
            return False, "no_sku"
        
        # Check if already has Rank Math SEO title
        existing_seo_title = self.woo_client.get_product_meta(
            product, 
            Config.RANK_MATH_TITLE_KEY
        )
        if existing_seo_title and existing_seo_title.strip():
            self.skipped_products.append({
                "id": product_id, 
                "name": product_name, 
                "sku": sku,
                "reason": "has_seo_title"
            })
            return False, "has_seo"
        
        # Check if already has Rank Math Focus Keyword
        existing_focus_keyword = self.woo_client.get_product_meta(
            product, 
            Config.RANK_MATH_FOCUS_KEY
        )
        if existing_focus_keyword and existing_focus_keyword.strip():
            self.skipped_products.append({
                "id": product_id, 
                "name": product_name, 
                "sku": sku,
                "reason": "has_focus_keyword"
            })
            return False, "has_focus_keyword"
        
        return True, ""
    
    def process_batch(self, products: List[dict], dry_run: bool = False) -> int:
        """
        Process a BATCH of products: generate content for all in ONE API call, then update each.
        Returns count of successfully processed products.
        """
        if not products:
            return 0
        
        product_ids = [p.get("id") for p in products]
        print(f"\n[BATCH] Processing batch of {len(products)} products: {product_ids}")
        
        if dry_run:
            for product in products:
                print(f"  [DRY-RUN] Would process: {product.get('name')} (ID: {product.get('id')})")
            return len(products)
        
        # Generate SEO content for entire batch via Gemini (ONE API call)
        batch_results = self.gemini_client.generate_batch_seo_content(products)
        
        if not batch_results:
            print(f"[FAILED] Batch content generation failed for {len(products)} products")
            self.stats["gemini_failed"] += len(products)
            for product in products:
                self.failed_products.append({
                    "id": product.get("id"),
                    "name": product.get("name"),
                    "reason": "gemini_batch_failed"
                })
            return 0
        
        print(f"[BATCH] Gemini returned {len(batch_results)} results")
        
        # Create lookup map for results by product_id
        results_map = {r.get("product_id"): r for r in batch_results}
        
        success_count = 0
        
        # Update each product in WooCommerce
        for product in products:
            product_id = product.get("id")
            product_name = product.get("name", "Unknown")
            product_sku = product.get("sku", "N/A")
            
            content = results_map.get(product_id)
            
            if not content:
                print(f"  [WARN] No result for product ID: {product_id}, skipping update")
                self.stats["gemini_failed"] += 1
                self.failed_products.append({
                    "id": product_id,
                    "name": product_name,
                    "reason": "no_gemini_result"
                })
                continue
            
            try:
                # Build update payload including focus keyword
                payload = self.woo_client.build_update_payload(
                    description=content.get("description", ""),
                    short_description=content.get("short_description", ""),
                    seo_title=content.get("seo_title", ""),
                    meta_description=content.get("meta_description", ""),
                    focus_keyword=content.get("focus_keyword", "")
                )
                
                # Update product in WooCommerce
                success = self.woo_client.update_product(product_id, payload)
                
                if success:
                    focus_kw = content.get("focus_keyword", "N/A")
                    print(f"  [SUCCESS] ID: {product_id} | SEO: {content.get('seo_title', '')[:40]}... | Focus: {focus_kw}")
                    success_count += 1
                else:
                    print(f"  [FAILED] Update failed for product ID: {product_id}")
                    self.stats["update_failed"] += 1
                    self.failed_products.append({
                        "id": product_id,
                        "name": product_name,
                        "reason": "woo_update_failed"
                    })
                    
            except Exception as e:
                print(f"  [ERROR] Exception updating product ID {product_id}: {e}")
                self.stats["update_failed"] += 1
                self.failed_products.append({
                    "id": product_id,
                    "name": product_name,
                    "reason": f"exception: {str(e)}"
                })
                continue
            
            # Small delay between WooCommerce updates
            time.sleep(random.uniform(0.5, 1.0))
        
        return success_count
    
    def run(self, dry_run: bool = False, limit: Optional[int] = None):
        """
        Main processing loop with BATCH support.
        
        Args:
            dry_run: If True, only fetch and filter, don't update.
            limit: Maximum number of products to process (None for all).
        """
        print("=" * 60)
        print("WooCommerce SEO Automation - BATCH MODE")
        print("=" * 60)
        print(f"[CONFIG] Gemini Model: {Config.GEMINI_MODEL}")
        print(f"[CONFIG] Batch Size: {Config.BATCH_SIZE} products per API call")
        
        if dry_run:
            print("[MODE] Dry run - no updates will be made")
        
        if limit:
            print(f"[MODE] Processing limit: {limit} products")
        
        print()
        
        processed_count = 0
        current_batch: List[dict] = []
        
        for product in self.woo_client.get_products_paginated():
            self.stats["total_fetched"] += 1
            
            # Check processing limit
            if limit and processed_count >= limit:
                print(f"[INFO] Reached processing limit of {limit}")
                break
            
            # Check if should process
            should_process, skip_reason = self.should_process_product(product)
            
            if not should_process:
                if skip_reason == "no_sku":
                    self.stats["skipped_no_sku"] += 1
                    print(f"[SKIP] No SKU - ID: {product.get('id')}, Name: {product.get('name', 'Unknown')[:30]}")
                elif skip_reason == "has_focus_keyword":
                    self.stats["skipped_has_focus_keyword"] += 1
                    print(f"[SKIP] Has focus keyword - ID: {product.get('id')}, SKU: {product.get('sku', 'N/A')}")
                else:
                    self.stats["skipped_has_seo"] += 1
                    print(f"[SKIP] Has SEO title - ID: {product.get('id')}, SKU: {product.get('sku', 'N/A')}")
                continue
            
            # Add to current batch
            current_batch.append(product)
            
            # Process batch when full
            if len(current_batch) >= Config.BATCH_SIZE:
                success_count = self.process_batch(current_batch, dry_run)
                self.stats["processed_success"] += success_count
                self.stats["processed_failed"] += len(current_batch) - success_count
                self.stats["batches_processed"] += 1
                processed_count += len(current_batch)
                current_batch = []
                
                # Delay between batches to respect rate limits
                if not dry_run:
                    delay = Config.GEMINI_BATCH_DELAY
                    print(f"[DELAY] Waiting {delay}s before next batch...")
                    time.sleep(delay)
        
        # Process remaining products in final batch
        if current_batch:
            if not (limit and processed_count >= limit):
                success_count = self.process_batch(current_batch, dry_run)
                self.stats["processed_success"] += success_count
                self.stats["processed_failed"] += len(current_batch) - success_count
                self.stats["batches_processed"] += 1
                processed_count += len(current_batch)
        
        self._print_summary()
    
    def _print_summary(self):
        """Print processing summary with batch stats."""
        print()
        print("=" * 60)
        print("PROCESSING SUMMARY (BATCH MODE)")
        print("=" * 60)
        print(f"Total products fetched:        {self.stats['total_fetched']}")
        print(f"Batches processed:             {self.stats['batches_processed']}")
        print()
        print("SKIPPED:")
        print(f"  - Already has SEO title:     {self.stats['skipped_has_seo']}")
        print(f"  - Already has focus keyword: {self.stats['skipped_has_focus_keyword']}")
        print(f"  - No SKU:                    {self.stats['skipped_no_sku']}")
        print()
        print("PROCESSED:")
        print(f"  - Successfully processed:    {self.stats['processed_success']}")
        print(f"  - Failed to process:         {self.stats['processed_failed']}")
        print(f"    - Gemini failures:         {self.stats['gemini_failed']}")
        print(f"    - WooCommerce failures:    {self.stats['update_failed']}")
        print("=" * 60)
        
        # Log failed products if any
        if self.failed_products:
            print()
            print(f"[LOG] {len(self.failed_products)} failed products:")
            for fp in self.failed_products[:20]:  # Show first 20
                print(f"  - ID: {fp.get('id')}, Name: {fp.get('name', 'Unknown')[:30]}, Reason: {fp.get('reason')}")
            if len(self.failed_products) > 20:
                print(f"  ... and {len(self.failed_products) - 20} more")

