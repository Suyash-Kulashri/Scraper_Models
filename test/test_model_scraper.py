#!/usr/bin/env python3
"""
Test script for testing a single model scraping
This script uses the exact same logic as the main scraper, just for a single model
"""

import os
import sys
import pandas as pd

# Add parent directory to path to import scraper
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper_models import PartstownModelsScraper


def test_single_model(model_url, max_parts=None):
    """
    Test scraping a single model using the same logic as main scraper
    
    Args:
        model_url: URL of the model to scrape
        max_parts: Maximum number of parts to scrape (None = scrape all)
    """
    print("=" * 70)
    print("TESTING SINGLE MODEL SCRAPER")
    print("=" * 70)
    
    # Get model name from URL
    model_name = model_url.split('/')[-1].split('?')[0]
    if not model_name or model_name == 'parts':
        model_name = model_url.split('/')[-2]
    
    print(f"\nModel URL: {model_url}")
    print(f"Extracted Model Name: {model_name}")
    if max_parts:
        print(f"Limiting to first {max_parts} parts")
    print("\n" + "=" * 70)
    
    # Initialize scraper (same as main code)
    scraper = PartstownModelsScraper(unique_pdfs=True)
    
    # Create test output directory
    test_output_dir = os.path.join(os.path.dirname(__file__), "test_output")
    scraper.output_dir = test_output_dir
    scraper.csv_file_path = os.path.join(os.path.dirname(__file__), "test_model.csv")
    
    # Initialize driver
    scraper.init_driver()
    
    try:
        # Extract parts from model page (same logic as main scraper)
        print(f"\nExtracting parts from model: {model_name}")
        parts, model_details = scraper.extract_parts_from_model_page(
            model_name, 
            model_url=model_url, 
            driver=scraper.driver
        )
        
        if not parts:
            print(f"  No parts found for model: {model_name}")
            return
        
        print(f"  Found {len(parts)} part(s) for model: {model_name}")
        
        # Limit parts if max_parts is specified
        if max_parts and max_parts > 0:
            original_count = len(parts)
            parts = parts[:max_parts]
            print(f"  Limited to first {len(parts)} part(s) (out of {original_count} total)")
        
        # Initialize CSV file (same logic as main scraper)
        scraper.initialize_csv()
        
        # Scrape each part and collect CSV rows (same logic as main scraper)
        csv_rows = []
        session = scraper.session
        
        for idx, part in enumerate(parts, 1):
            print(f"\n  [{idx}/{len(parts)}] Scraping part: {part.get('name', 'Unknown')}")
            try:
                # Use the same scrape_part method that returns CSV row data
                csv_row = scraper.scrape_part(
                    part, 
                    model_name, 
                    driver=scraper.driver, 
                    session=session
                )
                
                if csv_row:  # Only add if not None (not duplicated)
                    csv_rows.append(csv_row)
                    print(f"    ✓ Collected data for CSV")
            except Exception as e:
                print(f"    ✗ Error scraping part: {e}")
                import traceback
                traceback.print_exc()
        
        # Write all rows for this model together (same logic as main scraper)
        if csv_rows:
            try:
                scraper.write_csv_rows(csv_rows)
                print(f"\n✓ Successfully wrote {len(csv_rows)} row(s) to test_model.csv")
                print(f"  CSV file location: {scraper.csv_file_path}")
            except Exception as e:
                print(f"\n✗ Error writing CSV rows: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("\n⚠ No CSV rows collected")
        
        print("\n" + "=" * 70)
        print("TEST COMPLETE")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n✗ Error during testing: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Clean up driver
        if scraper.driver:
            scraper.driver.quit()
            print("\nBrowser closed")


def main():
    """Main function to get model URL from user"""
    print("\n" + "=" * 70)
    print("SINGLE MODEL TEST SCRAPER")
    print("=" * 70)
    print("\nThis script tests scraping a single model using the same logic")
    print("as the main scraper. It will extract all parts and their details,")
    print("including PDFs, and save them to test_model.csv\n")
    
    # Get model URL from user
    if len(sys.argv) > 1:
        model_url = sys.argv[1]
        print(f"Using model URL from command line: {model_url}")
    else:
        model_url = input("Enter the model URL to test: ").strip()
    
    if not model_url:
        print("Error: No model URL provided")
        return
    
    # Validate URL
    if not model_url.startswith('http'):
        print("Warning: URL doesn't start with http/https, adding https://")
        if not model_url.startswith('www.'):
            model_url = f"https://www.partstown.com/trane/{model_url}"
        else:
            model_url = f"https://{model_url}"
    
    # Get number of parts to scrape (optional)
    max_parts = None
    if len(sys.argv) > 2:
        try:
            max_parts = int(sys.argv[2])
            print(f"Limiting to first {max_parts} parts")
        except ValueError:
            print(f"Warning: Invalid number '{sys.argv[2]}', will scrape all parts")
    else:
        parts_input = input("Enter number of parts to scrape (press Enter to scrape all): ").strip()
        if parts_input:
            try:
                max_parts = int(parts_input)
                if max_parts <= 0:
                    print("Warning: Number must be positive, will scrape all parts")
                    max_parts = None
            except ValueError:
                print("Warning: Invalid number, will scrape all parts")
                max_parts = None
    
    # Run test
    test_single_model(model_url, max_parts)


if __name__ == "__main__":
    main()

