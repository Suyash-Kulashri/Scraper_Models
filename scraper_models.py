from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import requests
import os
import re
import time
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import shutil


class PartstownModelsScraper:
    def __init__(self, base_url="https://www.partstown.com", unique_pdfs=True):
        self.base_url = base_url
        self.output_dir = "trane_models_fixed"
        self.driver = None
        self.session = requests.Session()
        self.unique_pdfs = unique_pdfs
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        # Track scraped parts to avoid duplicates (key: part_url, value: part_folder_path)
        self.scraped_parts_cache = {}
        self.cache_lock = threading.Lock()  # Thread-safe access to cache
        
    def _create_driver(self):
        """Create a new Selenium WebDriver instance (for parallel processing)"""
        chrome_options = Options()
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Try to find Chrome or Brave browser
        chrome_path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        brave_path = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
        
        if os.path.exists(chrome_path):
            chrome_options.binary_location = chrome_path
        elif os.path.exists(brave_path):
            chrome_options.binary_location = brave_path
        
        try:
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
            })
            return driver
        except Exception as e:
            print(f"Error initializing Chrome driver: {e}")
            raise
    
    def init_driver(self):
        """Initialize Selenium WebDriver"""
        driver = self._create_driver()
        self.driver = driver
        print("Selenium WebDriver initialized successfully")
    
    def sanitize_filename(self, filename):
        """Remove invalid characters from filename"""
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        filename = filename.strip()
        return filename[:100]
    
    def handle_popups(self, driver=None):
        """Handle country selection, cookie consent, and other popups"""
        driver_to_use = driver if driver is not None else self.driver
        try:
            time.sleep(2)
            
            # Handle Country & Currency popup
            try:
                start_shopping_buttons = driver_to_use.find_elements(By.XPATH, 
                    "//button[contains(text(), 'START SHOPPING') or contains(text(), 'Start Shopping')]")
                if not start_shopping_buttons:
                    start_shopping_buttons = driver_to_use.find_elements(By.XPATH,
                        "//a[contains(text(), 'START SHOPPING')]")
                
                for button in start_shopping_buttons:
                    if button.is_displayed():
                        button.click()
                        time.sleep(2)
                        break
            except Exception:
                pass
            
            # Handle cookie consent
            try:
                cookie_buttons = driver_to_use.find_elements(By.XPATH,
                    "//button[contains(text(), 'Accept') or contains(text(), 'Accept All') or contains(text(), 'Ok')]")
                
                for button in cookie_buttons:
                    if button.is_displayed():
                        button.click()
                        time.sleep(1)
                        break
            except Exception:
                pass
            
            # Close any notifications
            try:
                close_buttons = driver_to_use.find_elements(By.XPATH,
                    "//button[@aria-label='Close' or contains(@class, 'close') or contains(@class, 'notification-close')]")
                
                for button in close_buttons:
                    if button.is_displayed():
                        button.click()
                        time.sleep(0.5)
            except Exception:
                pass
                
        except Exception:
            pass
    
    def get_page_selenium(self, url, wait_time=10, driver=None):
        """Load a page with Selenium and wait for content"""
        driver_to_use = driver if driver is not None else self.driver
        try:
            driver_to_use.get(url)
            time.sleep(3)
            self.handle_popups(driver=driver_to_use)
            return True
        except Exception as e:
            print(f"Error loading page {url}: {e}")
            return False
    
    def debug_page_structure(self, url):
        """Debug function to inspect page structure and find model card classes"""
        print("=" * 60)
        print("DEBUGGING PAGE STRUCTURE")
        print("=" * 60)
        
        if not self.get_page_selenium(url):
            print("Failed to load page")
            return
        
        # Find all elements with Parts button
        print("\nLooking for Parts buttons...")
        parts_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Parts')] | //a[contains(text(), 'Parts')]")
        print(f"Found {len(parts_buttons)} Parts buttons")
        
        if parts_buttons:
            # Inspect first few Parts buttons
            for i, btn in enumerate(parts_buttons[:3]):
                print(f"\nParts Button {i+1}:")
                print(f"  Tag: {btn.tag_name}")
                print(f"  Classes: {btn.get_attribute('class')}")
                print(f"  Text: {btn.text}")
                
                # Find parent elements
                try:
                    parent = btn.find_element(By.XPATH, "./..")
                    print(f"  Parent tag: {parent.tag_name}")
                    print(f"  Parent classes: {parent.get_attribute('class')}")
                    print(f"  Parent ID: {parent.get_attribute('id')}")
                except:
                    pass
                
                # Try to find ancestor card
                try:
                    ancestors = btn.find_elements(By.XPATH, "./ancestor::*")
                    print(f"  Ancestor tags: {[a.tag_name for a in ancestors[:5]]}")
                    print(f"  Ancestor classes: {[a.get_attribute('class') for a in ancestors[:5] if a.get_attribute('class')]}")
                except:
                    pass
        
        # Look for common list item patterns
        print("\n\nLooking for list items...")
        list_items = self.driver.find_elements(By.CSS_SELECTOR, "li")
        print(f"Found {len(list_items)} list items")
        
        for i, li in enumerate(list_items[:5]):
            classes = li.get_attribute('class')
            data_name = li.get_attribute('data-name')
            if classes or data_name:
                print(f"  LI {i+1}: classes='{classes}', data-name='{data_name}'")
        
        # Look for divs with product/model classes
        print("\n\nLooking for divs with product/model classes...")
        divs = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'product') or contains(@class, 'model') or contains(@class, 'card')]")
        print(f"Found {len(divs)} relevant divs")
        
        for i, div in enumerate(divs[:5]):
            classes = div.get_attribute('class')
            data_name = div.get_attribute('data-name')
            if classes:
                print(f"  DIV {i+1}: classes='{classes}', data-name='{data_name}'")
        
        print("\n" + "=" * 60)
        print("Please provide the correct CSS selector for model cards")
        print("=" * 60)
    
    def extract_models(self, url, max_pages=None):
        """Extract all Trane models from the models page with pagination"""
        print(f"Fetching Trane models from: {url}")
        
        if not self.get_page_selenium(url):
            return []
        
        models = []
        page_num = 1  # Start from page 1
        seen_model_urls = set()  # Track by URL to avoid duplicates
        
        while True:
            print(f"\nExtracting models from page {page_num}...")
            
            # Wait for model cards to load
            try:
                WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".model-item"))
                )
            except TimeoutException:
                print("  No model cards found on this page")
                break
            
            # Scroll to ensure all models are loaded
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            # Find all model cards using the correct class
            model_cards = self.driver.find_elements(By.CSS_SELECTOR, '.model-item')
            
            if not model_cards:
                print("  No model cards found with class 'model-item'")
                break
            
            print(f"  Found {len(model_cards)} model cards on page {page_num}")
            
            page_models_count = 0
            
            for card in model_cards:
                try:
                    # Find the model link inside this card
                    model_link = card.find_element(By.CSS_SELECTOR, '.model-item-description__link')
                    
                    # Extract the URL
                    model_url = model_link.get_attribute('href')
                    
                    if not model_url:
                        continue
                    
                    # Skip if we've already seen this URL
                    if model_url in seen_model_urls:
                        continue
                    
                    # Extract model name from the link text or data attribute
                    model_name = None
                    
                    # Try data-name attribute on the link
                    model_name = model_link.get_attribute('data-name')
                    
                    # If not found, try text content of the link
                    if not model_name:
                        model_name = model_link.text.strip()
                    
                    # If still not found, try finding model name in the card
                    if not model_name:
                        try:
                            # Look for text that matches model name pattern (e.g., "1-10A", "1-9A")
                            import re
                            card_text = card.text
                            if card_text:
                                pattern = r'\b[A-Z0-9]+[-]?[A-Z0-9]+\b'
                                matches = re.findall(pattern, card_text)
                                if matches:
                                    # Filter out common non-model words
                                    filtered = [m for m in matches if m not in ['ADD', 'MY', 'EQUIPMENT', 'PARTS', 'TRANE', 'MANUFACTURER'] and 2 <= len(m) <= 30]
                                    if filtered:
                                        model_name = filtered[0]
                        except:
                            pass
                    
                    # If we still don't have a name, try to extract from URL
                    if not model_name:
                        try:
                            # Extract model name from URL if possible
                            import re
                            url_match = re.search(r'/([^/]+)/?$', model_url)
                            if url_match:
                                model_name = url_match.group(1)
                        except:
                            pass
                    
                    # If we have a URL, add the model (even if name extraction failed, we'll use URL as fallback)
                    if model_url:
                        if not model_name:
                            model_name = f"Model_{len(models)+1}"  # Fallback name
                        
                        model_name = self.sanitize_filename(model_name.strip())
                        
                        models.append({
                            'name': model_name,
                            'url': model_url
                        })
                        seen_model_urls.add(model_url)
                        page_models_count += 1
                        
                except Exception as e:
                    # Skip this card if we can't extract info
                    continue
            
            print(f"  Extracted {page_models_count} models on page {page_num} (Total so far: {len(models)})")
            
            # Check for pagination - look for next page button
            try:
                # Look for next page button (could be arrow, number, or text)
                next_button = None
                
                # Try finding next page button by various methods
                try:
                    # Look for next arrow or button with number
                    next_button = self.driver.find_element(By.XPATH,
                        "//button[contains(@class, 'next')] | " +
                        "//a[contains(@class, 'next')] | " +
                        "//button[@aria-label='Next'] | " +
                        "//a[@aria-label='Next'] | " +
                        "//button[contains(text(), 'Next')] | " +
                        "//a[contains(text(), 'Next')]")
                except:
                    pass
                
                # Try finding by pagination number buttons
                if not next_button:
                    try:
                        # Try to find the next numbered button
                        next_page_num = page_num + 1
                        next_button = self.driver.find_element(By.XPATH,
                            "//button[text()='{}'] | //a[text()='{}']".format(next_page_num, next_page_num))
                    except:
                        pass
                
                # Try finding arrow buttons (>, >>, etc.)
                if not next_button:
                    try:
                        # Look for single right arrow
                        arrows = self.driver.find_elements(By.XPATH,
                            "//button[contains(text(), '>')] | " +
                            "//a[contains(text(), '>')] | " +
                            "//button[contains(@class, 'arrow')] | " +
                            "//a[contains(@class, 'arrow')]")
                        
                        if arrows:
                            # Filter to find next arrow (not last)
                            for arrow in arrows:
                                text = arrow.text.strip()
                                if text == '>' or (len(text) == 1 and text in ['>', '→']):
                                    next_button = arrow
                                    break
                    except:
                        pass
                
                if next_button:
                    try:
                        # Check if button is enabled and visible
                        if next_button.is_displayed():
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                            time.sleep(1)
                            next_button.click()
                            time.sleep(3)  # Wait for new page to load
                            page_num += 1
                            
                            if max_pages and page_num > max_pages:
                                print(f"Reached max pages limit: {max_pages}")
                                break
                            continue
                        else:
                            print("  Next button found but not visible")
                            break
                    except Exception as e:
                        print(f"  Error clicking next button: {e}")
                        break
                else:
                    print("  No next page button found - pagination complete")
                    break
                    
            except Exception as e:
                print(f"  Error checking pagination: {e}")
                break
        
        print(f"\n{'='*60}")
        print(f"Total: Found {len(models)} unique models across {page_num} page(s)")
        print(f"{'='*60}")
        return models
    
    def is_product_page(self, driver):
        """Check if the current page is a product page (not a model page)"""
        try:
            # Check for product info section (indicates product page)
            product_info = driver.find_elements(By.CSS_SELECTOR, ".product-info, .product-block")
            if product_info:
                return True
            
            # Check for product-item list (indicates model page with multiple products)
            product_items = driver.find_elements(By.CSS_SELECTOR, "li.js-product-item, .product-item")
            if product_items:
                return False
            
            # Default: assume it's a product page if we can't determine
            return True
        except:
            return True
    
    def extract_parts_from_model_page(self, model_name, model_url, driver=None):
        """Extract parts from a model's parts page and model details"""
        driver_to_use = driver if driver is not None else self.driver
        
        parts = []
        # Keep model_details for compatibility, but don't extract anything
        model_details = {}
        
        # Navigate to the model URL
        if not model_url:
            print(f"  Error: No URL provided for model {model_name}")
            return [], model_details
        
        if not self.get_page_selenium(model_url, driver=driver_to_use):
            return [], model_details
        
        # Wait a moment for page to load
        time.sleep(2)
        
        # NEW: Check for parts list FIRST before assuming single product
        # This fixes the issue where pages with product-info AND parts list below were treated as single product
        product_elements = driver_to_use.find_elements(By.CSS_SELECTOR, 
            'li.js-product-item, .product-item')
        
        if product_elements:
            # Scenario 2: Parts listing page - multiple parts under this model
            print(f"  Detected: Parts listing page for model {model_name}")
            try:
                # Wait for products to load (already found, but wait for full render)
                WebDriverWait(driver_to_use, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "li.js-product-item, .product-item"))
                )
            except TimeoutException:
                print("  Warning: Products not found on model page - might be empty or loading")
            
            # Extract parts with pagination support
            page_num = 0
            seen_urls = set()
            
            while True:
                product_elements = driver_to_use.find_elements(By.CSS_SELECTOR, 
                    'li.js-product-item, .product-item')
                
                page_parts_count = 0
                for element in product_elements:
                    try:
                        product_name = element.get_attribute('data-name')
                        link = element.find_element(By.TAG_NAME, 'a')
                        product_url = link.get_attribute('href')
                        
                        if not product_name:
                            product_name = link.text.strip()
                        
                        if product_url and product_name and product_url not in seen_urls:
                            seen_urls.add(product_url)
                            parts.append({
                                'name': product_name,
                                'url': product_url
                            })
                            page_parts_count += 1
                    except:
                        continue
                
                print(f"    Page {page_num + 1}: Found {page_parts_count} parts")
                
                # Try to find and click "Load More" or next page button
                try:
                    next_button = None
                    try:
                        next_button = driver_to_use.find_element(By.XPATH, 
                            "//button[contains(@class, 'js-link-paging')] | //a[contains(@class, 'next')]")
                    except:
                        pass
                    
                    if not next_button:
                        try:
                            next_button = driver_to_use.find_element(By.XPATH,
                                "//button[contains(text(), 'Load More') or contains(text(), 'Next')]")
                        except:
                            pass
                    
                    if next_button and next_button.is_displayed():
                        try:
                            driver_to_use.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                            time.sleep(1)
                            next_button.click()
                            time.sleep(3)
                            page_num += 1
                            continue
                        except Exception as e:
                            print(f"    Could not click next button: {e}")
                            break
                    else:
                        break
                except:
                    break
            
            print(f"  Total: Found {len(parts)} parts for model {model_name}")
        else:
            # Scenario 1: Single product page - only one product under this model
            print(f"  Detected: Single product page for model {model_name}")
            try:
                # Get the product name from the page
                product_name_elem = driver_to_use.find_elements(By.CSS_SELECTOR, 
                    "h1.product-title, h1.product__title, .product-name, [data-name], h1")
                product_name = None
                if product_name_elem:
                    product_name = product_name_elem[0].text.strip()
                
                if not product_name:
                    # Try getting from URL or page title
                    product_name = driver_to_use.title.split('|')[0].strip()
                
                if not product_name:
                    product_name = model_name  # Fallback to model name
                
                if product_name:
                    parts.append({
                        'name': product_name,
                        'url': model_url
                    })
                    print(f"  Found single product: {product_name}")
            except Exception as e:
                print(f"  Error extracting single product: {e}")
                # Still add the URL as a part
                parts.append({
                    'name': model_name,
                    'url': model_url
                })
        
        return parts, model_details
    
    def get_part_details(self, part_url, driver=None):
        """Fetch detailed information about a specific part using Selenium"""
        driver_to_use = driver if driver is not None else self.driver
        print(f"Fetching details from: {part_url}")
        
        if not self.get_page_selenium(part_url, wait_time=15, driver=driver_to_use):
            return None, [], part_url
        
        details = {}
        pdf_urls = []
        product_page_url = part_url
        
        # Wait for product info section to load
        try:
            WebDriverWait(driver_to_use, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".product-info, .product-block"))
            )
        except TimeoutException:
            print("  Warning: Product info section not found")
        
        # Extract only the required fields
        details_fields = {
            'List Price': None,
            'Quantity Available': None,
            'Manufacturer': None,
            'Manufacturer #': None,
            'Units': None
        }
        
        # Method 1: Use product__row structure (primary method)
        try:
            rows = driver_to_use.find_elements(By.CSS_SELECTOR, ".product-info .product__row")
            for row in rows:
                try:
                    label_elem = row.find_element(By.CSS_SELECTOR, ".product__label")
                    val_elem = row.find_element(By.CSS_SELECTOR, ".product__val")
                    label = label_elem.text.strip().rstrip(':')
                    value = val_elem.text.strip()
                    
                    if label and value:
                        # Map labels to our fields
                        if 'Quantity' in label or ('Available' in label and 'Quantity' in label):
                            details_fields['Quantity Available'] = value
                        elif 'Manufacturer' in label and '#' not in label:
                            details_fields['Manufacturer'] = value
                        elif 'Manufacturer #' in label or ('Mfr' in label and '#' in label):
                            details_fields['Manufacturer #'] = value
                        elif 'Units' in label:
                            details_fields['Units'] = value
                except:
                    continue
        except Exception as e:
            print(f"  Error extracting from product__row: {e}")
        
        # Get List Price (special handling)
        try:
            price_elem = driver_to_use.find_element(By.CSS_SELECTOR, "[data-listprice]")
            data_price = price_elem.get_attribute('data-listprice')
            if data_price:
                try:
                    price_val = float(data_price)
                    details_fields['List Price'] = f"$ {price_val:.2f}"
                except:
                    details_fields['List Price'] = f"$ {data_price}"
            else:
                price_text = price_elem.text.strip()
                if price_text and '$' in price_text and 'My Price' not in price_text:
                    details_fields['List Price'] = price_text
        except:
            try:
                price_row = driver_to_use.find_element(By.XPATH,
                    "//div[contains(@class, 'product__row')]//div[contains(@class, 'product__label') and contains(text(), 'List Price')]/following-sibling::div[@class='product__cell product__val']")
                price_text = price_row.text.strip()
                if price_text:
                    details_fields['List Price'] = price_text
            except:
                try:
                    price_elem = driver_to_use.find_element(By.CSS_SELECTOR, ".js-product-listPrice, .price-vat")
                    price_text = price_elem.text.strip()
                    if price_text and '$' in price_text and 'My Price' not in price_text:
                        details_fields['List Price'] = price_text
                except:
                    pass
        
        details = details_fields
        
        # Find PDF links (same logic as original scraper)
        def add_pdf_url(url):
            if not url or '.pdf' not in url.lower():
                return
            if url.startswith('/'):
                url = f"https://www.partstown.com{url}"
            elif not url.startswith('http'):
                url = f"https://www.partstown.com/modelManual/{url}"
            if url not in pdf_urls:
                pdf_urls.append(url)
        
        try:
            # Step 1: Extract PDFs from data attributes
            try:
                pdf_data_elems = driver_to_use.find_elements(By.XPATH, "//*[@data-manual-name]")
                for elem in pdf_data_elems:
                    try:
                        href = elem.get_attribute('href')
                        if href:
                            add_pdf_url(href)
                        
                        manual_name = elem.get_attribute('data-manual-name')
                        if manual_name and '.pdf' in manual_name.lower():
                            if not href:
                                add_pdf_url(manual_name)
                    except:
                        continue
            except Exception as e:
                print(f"  Error checking data attributes: {e}")
            
            # Step 2: Find PDFs on main page
            try:
                pdf_links = driver_to_use.find_elements(By.XPATH, "//a[contains(@href, '.pdf')]")
                for link in pdf_links:
                    try:
                        href = link.get_attribute('href')
                        if href:
                            add_pdf_url(href)
                    except:
                        continue
            except Exception as e:
                print(f"  Error finding direct PDF links: {e}")
            
            # Step 3: Click "MANUALS & DIAGRAMS" tab
            try:
                manual_tab = driver_to_use.find_element(By.XPATH,
                    "//a[@href='#manualsDiagrams'] | //a[contains(@href, '#manualsDiagrams')] | " +
                    "//li[@role='tab']//a[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'manuals') and contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'diagrams')]")
                
                if manual_tab and manual_tab.is_displayed():
                    driver_to_use.execute_script("arguments[0].scrollIntoView({block: 'center'});", manual_tab)
                    time.sleep(0.5)
                    manual_tab.click()
                    time.sleep(4)
                    
                    tab_pdfs = driver_to_use.find_elements(By.XPATH, "//a[contains(@href, '.pdf')]")
                    for link in tab_pdfs:
                        try:
                            href = link.get_attribute('href')
                            if href:
                                add_pdf_url(href)
                        except:
                            continue
                    
                    try:
                        pdf_data_elems_after = driver_to_use.find_elements(By.XPATH, "//*[@data-manual-name]")
                        for elem in pdf_data_elems_after:
                            try:
                                href = elem.get_attribute('href')
                                if href:
                                    add_pdf_url(href)
                                manual_name = elem.get_attribute('data-manual-name')
                                if manual_name and '.pdf' in manual_name.lower() and not href:
                                    add_pdf_url(manual_name)
                            except:
                                continue
                    except:
                        pass
                    
                    try:
                        section = driver_to_use.find_element(By.XPATH,
                            "//div[@id='manualsDiagrams'] | //div[contains(@class, 'manuals')] | //section[@id='manualsDiagrams']")
                        if section:
                            for i in range(3):
                                driver_to_use.execute_script("arguments[0].scrollTop += 300;", section)
                                time.sleep(1)
                                
                                scroll_pdfs = section.find_elements(By.XPATH, ".//a[contains(@href, '.pdf')]")
                                for link in scroll_pdfs:
                                    try:
                                        href = link.get_attribute('href')
                                        if href:
                                            add_pdf_url(href)
                                    except:
                                        continue
                    except:
                        pass
            except:
                pass
            
            # Step 4: Check popup menus
            try:
                popup_items = driver_to_use.find_elements(By.XPATH,
                    "//ul[contains(@class, 'data-sheet__popup__list')]//a | " +
                    "//div[contains(@class, 'popup')]//a[contains(@href, '.pdf')] | " +
                    "//div[contains(@class, 'data-sheet__popup')]//a")
                
                for item in popup_items:
                    try:
                        href = item.get_attribute('href')
                        if href:
                            add_pdf_url(href)
                        
                        manual_name = item.get_attribute('data-manual-name')
                        if manual_name and '.pdf' in manual_name.lower():
                            add_pdf_url(manual_name)
                    except:
                        continue
            except:
                pass
            
            # Step 5: Scroll entire page
            for i in range(3):
                driver_to_use.execute_script("window.scrollBy(0, 500);")
                time.sleep(1)
                
                scroll_pdfs = driver_to_use.find_elements(By.XPATH, "//a[contains(@href, '.pdf')]")
                for link in scroll_pdfs:
                    try:
                        href = link.get_attribute('href')
                        if href:
                            add_pdf_url(href)
                    except:
                        continue
        except Exception as e:
            print(f"  Error finding PDF links: {e}")
        
        # Remove duplicates if unique_pdfs is True
        if self.unique_pdfs:
            from urllib.parse import urlparse
            seen_bases = set()
            unique_pdfs = []
            for pdf_url in pdf_urls:
                parsed = urlparse(pdf_url)
                base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                if base_url not in seen_bases:
                    seen_bases.add(base_url)
                    unique_pdfs.append(pdf_url)
            pdf_urls = unique_pdfs
        
        if pdf_urls:
            print(f"  Found {len(pdf_urls)} PDF(s)")
        else:
            print(f"  No PDFs found for this product")
        
        return details, pdf_urls, product_page_url
    
    def download_pdf(self, pdf_url, filepath, session=None):
        """Download a PDF file"""
        session_to_use = session if session is not None else self.session
        try:
            response = session_to_use.get(pdf_url, timeout=60, stream=True)
            response.raise_for_status()
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"Downloaded: {os.path.basename(filepath)}")
            return True
        except Exception as e:
            print(f"Failed to download PDF {pdf_url}: {e}")
            return False
    
    def save_part_info(self, details, pdf_urls, product_page_url, filepath):
        """Save part information to a text file with only specified fields"""
        content = []
        
        # First section: Product Page Link
        content.append("=" * 60)
        content.append("PRODUCT PAGE - WEB LINK")
        content.append("=" * 60)
        content.append(f"Product Page: {product_page_url}")
        
        # Add separator
        content.append("")
        content.append("=" * 60)
        content.append("PRODUCT DETAILS")
        content.append("=" * 60)
        
        # Second section: Product Details (only specified fields)
        fields_to_include = ['List Price', 'Quantity Available', 'Manufacturer', 'Manufacturer #', 'Units']
        for key in fields_to_include:
            value = details.get(key)
            value_str = str(value) if value else "N/A"
            content.append(f"{key}: {value_str}")
        
        # Add separator
        content.append("")
        content.append("=" * 60)
        if self.unique_pdfs:
            content.append("PDF MANUALS - WEB LINKS (UNIQUE)")
        else:
            content.append("PDF MANUALS - WEB LINKS (ALL)")
        content.append("=" * 60)
        
        # Third section: PDF Links
        if pdf_urls:
            for idx, pdf_url in enumerate(pdf_urls, 1):
                content.append(f"PDF {idx}: {pdf_url}")
        else:
            content.append("No PDF manuals available for this product")
        
        # Create directory if needed
        dir_path = os.path.dirname(filepath)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        print(f"Saved info: {os.path.basename(filepath)}")
    
    def duplicate_part_folder(self, source_folder, dest_folder):
        """Duplicate a part folder if it was already scraped"""
        try:
            if os.path.exists(source_folder):
                if os.path.exists(dest_folder):
                    # Remove existing destination folder
                    shutil.rmtree(dest_folder)
                
                # Copy the entire folder
                shutil.copytree(source_folder, dest_folder)
                print(f"  Duplicated part folder from cache")
                return True
        except Exception as e:
            print(f"  Error duplicating folder: {e}")
        return False
    
    def scrape_part(self, part, model_name, driver=None, session=None):
        """Scrape a single part"""
        part_name = self.sanitize_filename(part['name'])
        part_url = part['url']
        
        # Thread-safe check if part was already scraped
        source_folder = None
        with self.cache_lock:
            if part_url in self.scraped_parts_cache:
                source_folder = self.scraped_parts_cache[part_url]
        
        if source_folder:
            # Duplicate the existing folder
            model_folder = os.path.join(self.output_dir, self.sanitize_filename(model_name))
            part_folder = os.path.join(model_folder, part_name)
            
            if self.duplicate_part_folder(source_folder, part_folder):
                print(f"Scraped (duplicated): {part_name} under model {model_name}")
                return
        
        # Create folder structure: trane_models/{model_name}/{part_name}/
        model_folder = os.path.join(self.output_dir, self.sanitize_filename(model_name))
        part_folder = os.path.join(model_folder, part_name)
        
        # Get part details
        details, pdf_urls, product_page_url = self.get_part_details(part_url, driver=driver)
        
        if details:
            # Save product information
            info_file = os.path.join(part_folder, 'product_info.txt')
            self.save_part_info(details, pdf_urls, product_page_url, info_file)
        
        # Download PDFs
        pdf_count = 0
        session_to_use = session if session is not None else self.session
        for idx, pdf_url in enumerate(pdf_urls):
            pdf_filename = f"manual_{idx + 1}.pdf"
            pdf_path = os.path.join(part_folder, pdf_filename)
            if self.download_pdf(pdf_url, pdf_path, session=session_to_use):
                pdf_count += 1
        
        # Thread-safe cache update
        with self.cache_lock:
            self.scraped_parts_cache[part_url] = part_folder
        
        print(f"Scraped: {part_name} ({pdf_count} PDFs downloaded) under model {model_name}")
        time.sleep(2)
    
    def save_model_info(self, model_name, model_details, parts, filepath):
        """Save model information to Models.txt file"""
        content = []
        
        # Model name section
        content.append("=" * 60)
        content.append("MODEL NAME")
        content.append("=" * 60)
        content.append(model_name)
        
        # Add separator
        content.append("")
        content.append("=" * 60)
        content.append("PARTS")
        content.append("=" * 60)
        
        # Parts section - list all parts page links
        if parts:
            for idx, part in enumerate(parts, 1):
                part_name = part.get('name', 'Unknown')
                part_url = part.get('url', '')
                content.append(f"Part {idx}: {part_name}")
                content.append(f"  Link: {part_url}")
                content.append("")  # Empty line between parts
        else:
            content.append("No parts found for this model")
        
        # Create directory if needed
        dir_path = os.path.dirname(filepath)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        print(f"Saved Models.txt for model: {model_name}")
    
    def _scrape_model_worker(self, model, model_index, total_models):
        """Worker function for parallel processing of models"""
        driver = None
        session = None
        try:
            print(f"\n[Thread {threading.current_thread().name}] Processing model {model_index}/{total_models}: {model['name']}")
            
            # Create driver and session for this thread
            driver = self._create_driver()
            session = requests.Session()
            session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            })
            
            # Extract parts from this model (returns parts list and model details)
            parts, model_details = self.extract_parts_from_model_page(model['name'], model_url=model.get('url'), driver=driver)
            
            if not parts:
                print(f"  No parts found for model: {model['name']}")
                # Still save Models.txt even if no parts found
                model_folder = os.path.join(self.output_dir, self.sanitize_filename(model['name']))
                models_file = os.path.join(model_folder, 'Models.txt')
                self.save_model_info(model['name'], model_details, parts, models_file)
                return True
            
            print(f"  Extracted {len(parts)} part(s) for model: {model['name']}")
            
            # Save Models.txt file with model details and parts links
            model_folder = os.path.join(self.output_dir, self.sanitize_filename(model['name']))
            models_file = os.path.join(model_folder, 'Models.txt')
            self.save_model_info(model['name'], model_details, parts, models_file)
            
            # Scrape each part
            for part in parts:
                try:
                    self.scrape_part(part, model['name'], driver=driver, session=session)
                except Exception as e:
                    print(f"  Error scraping part {part.get('name', 'Unknown')}: {e}")
            
            return True
        except Exception as e:
            print(f"Error processing model {model.get('name', 'Unknown')}: {e}")
            return False
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            if session:
                try:
                    session.close()
                except:
                    pass
    
    def run(self, url, max_workers=6):
        """Main scraping function with parallel processing"""
        print("Starting Partstown Trane Models Scraper (Selenium)")
        print("=" * 50)
        print(f"Parallel processing enabled with {max_workers} workers")
        print("=" * 50)
        
        try:
            # Initialize driver for extracting models list
            self.init_driver()
            
            # Create output directory
            os.makedirs(self.output_dir, exist_ok=True)
            
            # Get all models
            models = self.extract_models(url)
            
            if not models:
                print("No models found. The page might need authentication or has a different structure.")
                return
            
            # Close the main driver since we'll create new ones for parallel processing
            if self.driver:
                self.driver.quit()
                self.driver = None
            
            # Process models in parallel
            total = len(models)
            print(f"\nProcessing {total} models in parallel with {max_workers} workers...")
            
            # Use ThreadPoolExecutor for parallel processing
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # Submit all tasks
                futures = []
                for idx, model in enumerate(models, 1):
                    future = executor.submit(self._scrape_model_worker, model, idx, total)
                    futures.append(future)
                
                # Wait for all tasks to complete and track progress
                completed = 0
                for future in as_completed(futures):
                    try:
                        future.result()
                        completed += 1
                        print(f"\nProgress: {completed}/{total} models completed")
                    except Exception as e:
                        print(f"\nError in parallel processing: {e}")
                        completed += 1
            
            print("\n" + "=" * 50)
            print(f"Scraping complete! {total} models processed.")
            print(f"Total unique parts scraped: {len(self.scraped_parts_cache)}")
            
        finally:
            if self.driver:
                self.driver.quit()
                print("Browser closed")


def main():
    url = "https://www.partstown.com/trane/parts#id=mdptabmodels"
    
    # Ask user for PDF extraction preference
    print("\n" + "=" * 60)
    print("PDF EXTRACTION OPTION")
    print("=" * 60)
    print("Choose how to extract PDFs:")
    print("1. Unique PDFs only (remove duplicates)")
    print("2. All PDFs (including duplicates)")
    
    try:
        pdf_choice = input("\nEnter your choice (1 or 2, default: 1): ").strip()
        unique_pdfs = pdf_choice != '2'
        if unique_pdfs:
            print("Selected: Unique PDFs only")
        else:
            print("Selected: All PDFs (including duplicates)")
    except (EOFError, KeyboardInterrupt):
        unique_pdfs = True
        print("\nNon-interactive mode: Using unique PDFs (default)")
    
    scraper = PartstownModelsScraper(unique_pdfs=unique_pdfs)
    scraper.run(url)


if __name__ == "__main__":
    main()

