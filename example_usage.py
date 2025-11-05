#!/usr/bin/env python3
"""
Example usage of the Partstown Trane Models Scraper
"""

from scraper_models import PartstownModelsScraper

def example_scrape_all_models():
    """Example: Scrape all models from the models listing page"""
    print("=" * 70)
    print("EXAMPLE: Scraping All Trane Models")
    print("=" * 70)
    
    # Initialize scraper with unique PDFs only
    scraper = PartstownModelsScraper(unique_pdfs=True)
    
    # URL to Trane models listing page
    url = "https://www.partstown.com/trane/parts#id=mdptabmodels"
    
    # Run scraper (use max_workers=1 for sequential, higher for parallel)
    scraper.run(url, max_workers=1)
    
    print("\n✓ Scraping complete! Check 'trane_models_fixed' folder for results.")


def example_scrape_specific_model():
    """Example: Scrape a specific model"""
    print("=" * 70)
    print("EXAMPLE: Scraping Specific Model")
    print("=" * 70)
    
    scraper = PartstownModelsScraper(unique_pdfs=True)
    scraper.init_driver()
    
    try:
        # Specific model to scrape
        model_name = "DHC092H3RHA01H7E1000600C10000D0000000000"
        model_url = "https://www.partstown.com/trane/dhc092h3rha01h7e1000600c10000d0000000000/parts"
        
        print(f"Scraping model: {model_name}")
        print(f"URL: {model_url}\n")
        
        # Extract parts from model page
        parts, model_details = scraper.extract_parts_from_model_page(model_name, model_url)
        
        print(f"Found {len(parts)} parts\n")
        
        # Save Models.txt
        import os
        model_folder = os.path.join(scraper.output_dir, scraper.sanitize_filename(model_name))
        os.makedirs(model_folder, exist_ok=True)
        models_file = os.path.join(model_folder, 'Models.txt')
        scraper.save_model_info(model_name, model_details, parts, models_file)
        
        # Optionally scrape each part (downloads PDFs and details)
        print("\nScraping individual parts...")
        for i, part in enumerate(parts[:5], 1):  # Scrape first 5 parts as example
            print(f"  [{i}/{min(5, len(parts))}] {part['name']}")
            try:
                scraper.scrape_part(part, model_name)
            except Exception as e:
                print(f"    Error: {e}")
        
        print(f"\n✓ Done! Check '{scraper.output_dir}/{model_name}' folder")
        
    finally:
        scraper.driver.quit()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "specific":
        example_scrape_specific_model()
    else:
        print("Running example: Scrape all models")
        print("To scrape a specific model instead, run: python example_usage.py specific\n")
        example_scrape_all_models()

