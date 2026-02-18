#!/usr/bin/env python3
# backend/scraper.py - TpT Product Scraper (REAL IMPLEMENTATION)
# Scrapes and extracts data from TpT products using Playwright

import asyncio
from pathlib import Path
from datetime import datetime
import json

class TptScraper:
    """
    Scrapes product data from Teachers Pay Teachers
    Uses Playwright for reliable browser automation
    """
    
    def __init__(self, config, headless=True):
        self.config = config
        self.headless = headless
        self.browser = None
        self.page = None
        self.playwright = None
    
    async def init_browser(self):
        """Initialize Playwright browser"""
        from playwright.async_api import async_playwright
        
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless
        )
        self.context = await self.browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        self.page = await self.context.new_page()
        
        # Set timeout
        self.page.set_default_timeout(30000)  # 30 seconds
        
        print("[Scraper] Browser initialized")
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
            print("[Scraper] Browser closed")
    
    async def extract_product_data(self, url):
        """
        Extract all data from a TpT product page
        
        Returns dict with:
        - title, subject, grade, price, description
        - tags, page_count, file_type, downloads
        - preview_images (if available)
        """
        print(f"[Scraper] Extracting: {url}")
        
        await self.page.goto(url)
        await self.page.wait_for_load_state("networkidle")
        
        # Handle anti-bot check if needed
        await self._handle_antibot()
        
        product_data = {
            "url": url,
            "scraped_at": datetime.now().isoformat(),
            "title": await self._extract_title(),
            "subject": await self._extract_subject(),
            "grade": await self._extract_grade(),
            "price": await self._extract_price(),
            "description": await self._extract_description(),
            "tags": await self._extract_tags(),
            "page_count": await self._extract_page_count(),
            "file_type": await self._extract_file_type(),
            "downloads": await self._extract_downloads(),
            "seller": await self._extract_seller(),
            "preview_images": await self._download_preview_images()
        }
        
        print(f"[Scraper] Extracted: {product_data['title'][:50]}...")
        return product_data
    
    async def _extract_title(self):
        """Extract product title from h1 element"""
        selectors = [
            "h1.product-title",
            "h1[class*='title']",
            "h1[data-test='product-title']",
            ".product-header h1",
            "h1"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text and len(text.strip()) > 5:
                        return text.strip()
            except:
                continue
        
        return "Unknown Title"
    
    async def _extract_subject(self):
        """Extract subject from breadcrumb or tags"""
        selectors = [
            ".subject-tag",
            ".breadcrumb a[data-test='subject-link']",
            ".product-meta [class*='subject']",
            "[data-test='subject']",
            ".breadcrumbs a:first-child"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text and len(text.strip()) > 0:
                        return text.strip()
            except:
                continue
        
        return "General"
    
    async def _extract_grade(self):
        """Extract grade level"""
        selectors = [
            ".grade-tag",
            "[data-test='grade-level']",
            ".product-meta [class*='grade']",
            ".breadcrumbs span"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text and len(text.strip()) > 0:
                        return text.strip()
            except:
                continue
        
        return "3rd Grade"
    
    async def _extract_price(self):
        """Extract product price"""
        selectors = [
            ".price-amount",
            "[data-test='price']",
            ".product-price .amount",
            ".offer-price",
            ".price span"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text and ('$' in text or text.replace('.', '').replace(',', '').isdigit()):
                        # Clean price
                        import re
                        match = re.search(r'[\d,]+\.?\d*', text.replace(',', ''))
                        if match:
                            return f"${float(match.group().replace(',', '')):.2f}"
            except:
                continue
        
        return "$0.00"
    
    async def _extract_description(self):
        """Extract product description"""
        selectors = [
            ".product-description",
            "[data-test='description']",
            ".description-content",
            ".product-details-description"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text and len(text.strip()) > 10:
                        return text.strip()
            except:
                continue
        
        return ""
    
    async def _extract_tags(self):
        """Extract product tags"""
        tags = []
        selectors = [
            ".product-tag",
            ".tag-list a",
            "[data-test='tag']",
            ".keywords a"
        ]
        
        for selector in selectors:
            try:
                elems = await self.page.query_selector_all(selector)
                for elem in elems:
                    text = await elem.inner_text()
                    if text and len(text.strip()) > 0:
                        tags.append(text.strip())
                if tags:
                    break
            except:
                continue
        
        return tags[:15]  # Limit to 15 tags
    
    async def _extract_page_count(self):
        """Extract page count"""
        selectors = [
            ".page-count",
            "[data-test='page-count']",
            ".product-meta span:has-text('page')"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    import re
                    match = re.search(r'(\d+)\s*pages?', text.lower())
                    if match:
                        return int(match.group(1))
            except:
                continue
        
        return 0
    
    async def _extract_file_type(self):
        """Extract file type (PDF, etc)"""
        selectors = [
            ".file-format",
            "[data-test='file-type']",
            ".product-meta span:has-text('PDF')"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text:
                        return text.strip()
            except:
                continue
        
        return "PDF"
    
    async def _extract_downloads(self):
        """Extract download count"""
        selectors = [
            ".download-count",
            "[data-test='download-count']",
            ".product-stats span:has-text('download')"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    import re
                    match = re.search(r'([\d,]+)\s*downloads?', text.lower())
                    if match:
                        return int(match.group(1).replace(',', ''))
            except:
                continue
        
        return 0
    
    async def _extract_seller(self):
        """Extract seller name"""
        selectors = [
            ".seller-name a",
            "[data-test='seller-link']",
            ".product-by a"
        ]
        
        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    text = await elem.inner_text()
                    if text and len(text.strip()) > 0:
                        return text.strip()
            except:
                continue
        
        return "Unknown Seller"
    
    async def _download_preview_images(self):
        """Download preview images if available"""
        images = []
        
        try:
            # Click preview button if exists
            preview_btn = await self.page.query_selector("[data-test='preview-button']")
            if preview_btn:
                await preview_btn.click()
                await self.page.wait_for_timeout(1000)
                
                # Get preview images
                preview_elems = await self.page.query_selector_all(".preview-modal img")
                for i, elem in enumerate(preview_elems[:5]):  # Max 5 pages
                    src = await elem.get_attribute("src")
                    if src:
                        images.append(src)
        except:
            pass
        
        return images
    
    async def _handle_antibot(self):
        """Handle anti-bot protection if detected"""
        try:
            # Check for CAPTCHA or rate limit
            captcha = await self.page.query_selector(".captcha-container")
            if captcha:
                print("[Scraper] CAPTCHA detected - waiting for manual solve...")
                await self.page.wait_for_selector(".captcha-container", state="hidden", timeout=120000)
            
            # Check for rate limit
            rate_limit = await self.page.query_selector(".rate-limit-exceeded")
            if rate_limit:
                print("[Scraper] Rate limit - waiting 60 seconds...")
                await asyncio.sleep(60)
        except:
            pass
    
    async def get_search_results(self, query, subject=None, grade=None, limit=20):
        """
        Search TpT for products matching criteria
        Returns list of product URLs
        """
        # Build search URL
        base_url = "https://www.teacherspayteachers.com/browse"
        params = [f"search={query.replace(' ', '+')}"]
        
        if subject:
            params.append(f"subject={subject}")
        if grade:
            params.append(f"grade={grade}")
        
        search_url = f"{base_url}?{'&'.join(params)}"
        
        print(f"[Scraper] Searching: {search_url}")
        
        await self.page.goto(search_url)
        await self.page.wait_for_load_state("networkidle")
        
        products = []
        
        # Extract product cards
        selectors = [
            ".product-card",
            ".search-result-item",
            "[data-test='product-card']",
            ".product-grid-item"
        ]
        
        for selector in selectors:
            try:
                cards = await self.page.query_selector_all(selector)
                for card in cards[:limit]:
                    try:
                        link = await card.query_selector("a")
                        if link:
                            href = await link.get_attribute("href")
                            if href and "/Product/" in href:
                                products.append(href)
                    except:
                        continue
                
                if products:
                    break
            except:
                continue
        
        print(f"[Scraper] Found {len(products)} products")
        return products


# Convenience function for quick extraction
async def quick_extract(url, headless=True):
    """Quick function to extract product data from a URL"""
    config = {"browser": {"headless": headless}}
    scraper = TptScraper(config, headless=headless)
    
    try:
        await scraper.init_browser()
        data = await scraper.extract_product_data(url)
        return data
    finally:
        await scraper.close()


if __name__ == "__main__":
    # Test extraction
    test_url = input("Enter TpT product URL (or press Enter to test): ").strip()
    
    if not test_url:
        print("No URL provided - running demo...")
    else:
        import asyncio
        data = asyncio.run(quick_extract(test_url))
        print(f"\nExtracted: {json.dumps(data, indent=2, ensure_ascii=False)}")
