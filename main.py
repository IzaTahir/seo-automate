"""
WooCommerce SEO Automation - Main Entry Point.

Usage:
    python main.py                  # Process all products
    python main.py --dry-run        # Dry run (no updates)
    python main.py --limit 10       # Process only 10 products
    python main.py --dry-run --limit 5  # Combined
"""

import sys
import argparse
from config import Config
from processor import ProductProcessor


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="WooCommerce SEO Automation with Google Gemini AI"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without making any updates (for testing)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of products to process"
    )
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    
    # Validate configuration
    print("[INIT] Validating configuration...")
    if not Config.validate():
        print("[ERROR] Configuration validation failed. Check your .env file.")
        sys.exit(1)
    
    print(f"[INIT] Store URL: {Config.WOO_STORE_URL}")
    print(f"[INIT] Gemini Model: {Config.GEMINI_MODEL}")
    print()
    
    # Initialize and run processor
    processor = ProductProcessor()
    
    try:
        processor.run(dry_run=args.dry_run, limit=args.limit)
    except KeyboardInterrupt:
        print("\n[INTERRUPTED] Process stopped by user")
        processor._print_summary()
        sys.exit(0)
    except Exception as e:
        print(f"\n[FATAL] Unexpected error: {e}")
        processor._print_summary()
        sys.exit(1)


if __name__ == "__main__":
    main()

