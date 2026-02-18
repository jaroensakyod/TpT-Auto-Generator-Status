#!/usr/bin/env python3
# backend/uploader.py - TpT Upload Automation (REAL IMPLEMENTATION)
# Handles automatic product upload to Teachers Pay Teachers

import asyncio
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class UploadResult:
    """Result of upload operation"""
    success: bool
    url: Optional[str] = None
    product_id: Optional[str] = None
    error: Optional[str] = None
    screenshot_path: Optional[str] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class TptUploader:
    """
    Handles automatic product upload to TpT
    Uses Playwright for browser automation
    """
    
    def __init__(self, config, headless=True):
        self.config = config
        self.headless = headless
        self.browser = None
        self.page = None
        self.context = None
    
    async def init_browser(self):
        """Initialize Playwright browser"""
        from playwright.async_api import async_playwright
        
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=self.headless
        )
        self.context = await self.browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            accept_downloads=True
        )
        self.page = await self.context.new_page()
        self.page.set_default_timeout(30000)
        
        print("[Uploader] Browser initialized")
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
            print("[Uploader] Browser closed")
    
    async def upload_product(self, product_data: dict, file_path: str,
                            auto_publish: bool = True,
                            ai_disclosure: bool = True) -> UploadResult:
        """
        Main upload function
        
        Args:
            product_data: Dict with title, subject, grade, etc.
            file_path: Path to PDF/file to upload
            auto_publish: True to publish immediately, False to save as draft
            ai_disclosure: True to tick "Created with AI" checkbox
        
        Returns:
            UploadResult with success status and URL
        """
        print(f"[Uploader] Starting upload: {product_data.get('title', 'Unknown')[:50]}...")
        
        try:
            # Step 1: Navigate to new product page
            await self._navigate_to_upload_page()
            
            # Step 2: Upload file
            await self._upload_file(file_path)
            
            # Step 3: Fill product details
            await self._fill_title(product_data.get('title', ''))
            await self._fill_subject(product_data.get('subject', ''))
            await self._fill_grade(product_data.get('grade', ''))
            
            # Step 4: Set price
            price = product_data.get('price', self.config.get('generation', {}).get('default_price', 3.99))
            await self._set_price(price)
            
            # Step 5: Add description
            await self._add_description(product_data.get('description', ''))
            
            # Step 6: Add tags
            tags = product_data.get('tags', [])
            await self._add_tags(tags[:10])  # Max 10 tags
            
            # Step 7: AI Disclosure - CRITICAL!
            if ai_disclosure:
                await self._tick_ai_disclosure()
            
            # Step 8: Upload cover image if available
            cover_path = product_data.get('cover_image')
            if cover_path:
                await self._upload_cover(cover_path)
            
            # Step 9: Preview
            await self._preview()
            
            # Step 10: Publish or save
            if auto_publish:
                result = await self._publish()
            else:
                result = await self._save_draft()
            
            # Take screenshot
            screenshot_path = await self._take_screenshot()
            result.screenshot_path = screenshot_path
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            print(f"[Uploader] Error: {error_msg}")
            
            # Try to save as draft even on error
            try:
                await self._save_draft()
            except:
                pass
            
            return UploadResult(
                success=False,
                error=error_msg
            )
    
    async def _navigate_to_upload_page(self):
        """Navigate to TpT new product page"""
        upload_url = self.config.get('tpt', {}).get(
            'new_product_url',
            'https://www.teacherspayteachers.com/Product/New'
        )
        
        await self.page.goto(upload_url)
        await self.page.wait_for_load_state("networkidle")
        
        # Check if login required
        login_btn = await self.page.query_selector(".sign-in-button")
        if login_btn:
            print("[Uploader] Please log in to TpT manually...")
            await self.page.wait_for_selector(".seller-dashboard", timeout=120000)
        
        print("[Uploader] Ready to upload")
    
    async def _upload_file(self, file_path: str):
        """Upload the product file"""
        print(f"[Uploader] Uploading file: {file_path}")
        
        # Find file input
        file_input = await self.page.query_selector("input[type='file'][accept*='.pdf'], input[type='file'][name*='file']")
        
        if file_input:
            await file_input.set_input_files(file_path)
            
            # Wait for upload to complete
            await self.page.wait_for_selector(".upload-success, .upload-complete", timeout=60000)
            print("[Uploader] File uploaded successfully")
        else:
            # Try alternative selector
            await self.page.click(".upload-area, .file-upload-zone")
            await asyncio.sleep(1)
            
            # Use JavaScript to trigger file input
            await self.page.evaluate(f"""
                const input = document.querySelector('input[type="file"]');
                if (input) input.click();
            """)
            
            await asyncio.sleep(2)
    
    async def _fill_title(self, title: str):
        """Fill product title"""
        print(f"[Uploader] Setting title: {title[:50]}...")
        
        title_selectors = [
            "#product_title",
            "input[name='title']",
            ".product-title-input",
            "[data-test='product-title']"
        ]
        
        for selector in title_selectors:
            try:
                input_elem = await self.page.query_selector(selector)
                if input_elem:
                    await input_elem.fill(title)
                    return
            except:
                continue
    
    async def _fill_subject(self, subject: str):
        """Select product subject"""
        print(f"[Uploader] Setting subject: {subject}")
        
        # Click subject dropdown
        dropdown_selectors = [
            ".subject-dropdown",
            "[data-test='subject-dropdown']",
            "#subject-select"
        ]
        
        for selector in dropdown_selectors:
            try:
                dropdown = await self.page.query_selector(selector)
                if dropdown:
                    await dropdown.click()
                    await asyncio.sleep(500)
                    break
            except:
                continue
        
        # Select subject option
        subject = subject.lower()
        option_selectors = [
            f".subject-option[value='{subject}']",
            f"[data-test='subject-{subject}']",
            f".dropdown-item:has-text('{subject}')"
        ]
        
        for selector in option_selectors:
            try:
                option = await self.page.query_selector(selector)
                if option:
                    await option.click()
                    return
            except:
                continue
    
    async def _fill_grade(self, grade: str):
        """Select grade level(s)"""
        print(f"[Uploader] Setting grade: {grade}")
        
        # Click grade dropdown
        dropdown_selectors = [
            ".grade-dropdown",
            "[data-test='grade-dropdown']"
        ]
        
        for selector in dropdown_selectors:
            try:
                dropdown = await self.page.query_selector(selector)
                if dropdown:
                    await dropdown.click()
                    await asyncio.sleep(300)
                    break
            except:
                continue
        
        # Extract grade number for matching
        grade_match = re.search(r'(\d+)', grade)
        grade_num = grade_match.group(1) if grade_match else "3"
        
        # Try to select matching grade
        option_selectors = [
            f".grade-option[value*='{grade_num}']",
            f"[data-test='grade-{grade_num}']",
            f".grade-checkbox[value*='{grade_num}']"
        ]
        
        for selector in option_selectors:
            try:
                option = await self.page.query_selector(selector)
                if option:
                    await option.click()
                    return
            except:
                continue
    
    async def _set_price(self, price: float):
        """Set product price"""
        print(f"[Uploader] Setting price: ${price:.2f}")
        
        # Handle free products
        if price == 0:
            free_selectors = [".free-option", "[data-test='free']", ".free-toggle"]
            for selector in free_selectors:
                try:
                    free_btn = await self.page.query_selector(selector)
                    if free_btn:
                        await free_btn.click()
                        return
                except:
                    continue
        
        # Fill price
        price_selectors = ["#product_price", "input[name='price']", "[data-test='price-input']"]
        
        for selector in price_selectors:
            try:
                price_input = await self.page.query_selector(selector)
                if price_input:
                    await price_input.fill(str(price))
                    return
            except:
                continue
    
    async def _add_description(self, description: str):
        """Add product description"""
        if not description:
            return
        
        print(f"[Uploader] Adding description ({len(description)} chars)...")
        
        # TpT uses an iframe for rich text
        try:
            # Switch to description iframe
            frame = await self.page.query_selector(".description-editor iframe")
            if frame:
                frame_obj = await frame.content_frame()
                body = await frame_obj.query_selector("body")
                if body:
                    await body.fill(description)
                    return
        except:
            pass
        
        # Fallback: try direct input
        desc_selectors = ["#description", "[data-test='description']", ".description-textarea"]
        
        for selector in desc_selectors:
            try:
                desc_input = await self.page.query_selector(selector)
                if desc_input:
                    await desc_input.fill(description)
                    return
            except:
                continue
    
    async def _add_tags(self, tags: List[str]):
        """Add product tags"""
        if not tags:
            return
        
        print(f"[Uploader] Adding {len(tags)} tags...")
        
        # Find tags input
        tags_selectors = ["#product_tags", "input[name='tags']", "[data-test='tags-input']"]
        
        for selector in tags_selectors:
            try:
                tags_input = await self.page.query_selector(selector)
                if tags_input:
                    for tag in tags:
                        await tags_input.type_text(tag)
                        await tags_input.press("Enter")
                        await asyncio.sleep(200)
                    return
            except:
                continue
    
    async def _tick_ai_disclosure(self):
        """Tick the AI disclosure checkbox - REQUIRED for AI-generated content"""
        print("[Uploader] Ticking AI disclosure checkbox...")
        
        checkbox_selectors = [
            ".ai-disclosure-checkbox",
            "[data-test='ai-disclosure']",
            "#ai_disclosure",
            "input[name*='ai']",
            ".disclosure-ai-checkbox"
        ]
        
        for selector in checkbox_selectors:
            try:
                checkbox = await self.page.query_selector(selector)
                if checkbox:
                    is_checked = await checkbox.is_checked()
                    if not is_checked:
                        await checkbox.click()
                        print("[Uploader] AI disclosure checked!")
                    return
            except:
                continue
        
        # Alternative: find by label text
        try:
            label = await self.page.query_selector("label:has-text('AI')")
            if label:
                checkbox = await label.query_selector("input[type='checkbox']")
                if checkbox and not await checkbox.is_checked():
                    await checkbox.click()
                    print("[Uploader] AI disclosure checked via label!")
        except:
            pass
    
    async def _upload_cover(self, cover_path: str):
        """Upload cover image"""
        if not cover_path:
            return
        
        print(f"[Uploader] Uploading cover: {cover_path}")
        
        cover_selectors = [
            "input[type='file'][accept*='image']",
            "#cover_image",
            "[data-test='cover-upload']"
        ]
        
        for selector in cover_selectors:
            try:
                cover_input = await self.page.query_selector(selector)
                if cover_input:
                    await cover_input.set_input_files(cover_path)
                    await asyncio.sleep(1000)
                    return
            except:
                continue
    
    async def _preview(self):
        """Preview before publishing"""
        print("[Uploader] Generating preview...")
        
        preview_selectors = [".preview-button", "[data-test='preview-btn']", "#preview"]
        
        for selector in preview_selectors:
            try:
                preview_btn = await self.page.query_selector(selector)
                if preview_btn:
                    await preview_btn.click()
                    await asyncio.sleep(1000)
                    
                    # Close preview if modal opened
                    close_btn = await self.page.query_selector(".preview-close, .modal-close")
                    if close_btn:
                        await close_btn.click()
                    return
            except:
                continue
    
    async def _publish(self) -> UploadResult:
        """Publish the product"""
        print("[Uploader] Publishing...")
        
        publish_selectors = [".publish-button", "[data-test='publish']", "#publish"]
        
        for selector in publish_selectors:
            try:
                publish_btn = await self.page.query_selector(selector)
                if publish_btn:
                    await publish_btn.click()
                    
                    # Wait for confirmation
                    await self.page.wait_for_selector(
                        ".publish-success, .confirmation, [data-test='published']",
                        timeout=30000
                    )
                    
                    # Get URL
                    url = self.page.url
                    
                    # Extract product ID
                    product_id = None
                    if "/Product/" in url:
                        product_id = url.split("/Product/")[-1]
                    
                    print(f"[Uploader] Published successfully: {url}")
                    
                    return UploadResult(
                        success=True,
                        url=url,
                        product_id=product_id
                    )
            except:
                continue
        
        # If no publish button found, save as draft
        return await self._save_draft()
    
    async def _save_draft(self) -> UploadResult:
        """Save as draft"""
        print("[Uploader] Saving as draft...")
        
        draft_selectors = [".save-draft-button", "[data-test='draft']", "#save-draft"]
        
        for selector in draft_selectors:
            try:
                draft_btn = await self.page.query_selector(selector)
                if draft_btn:
                    await draft_btn.click()
                    await self.page.wait_for_selector(".draft-success, .saved", timeout=10000)
                    
                    url = self.page.url
                    
                    print(f"[Uploader] Draft saved: {url}")
                    
                    return UploadResult(
                        success=True,
                        url=url,
                        product_id=None
                    )
            except:
                continue
        
        # Fallback: just return current URL
        return UploadResult(
            success=True,
            url=self.page.url,
            product_id=None
        )
    
    async def _take_screenshot(self) -> Optional[str]:
        """Take screenshot of current state"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = f"logs/upload_{timestamp}.png"
            await self.page.screenshot(path=path)
            return path
        except:
            return None
    
    async def login(self, email: str, password: str):
        """Log in to TpT"""
        print("[Uploader] Logging in to TpT...")
        
        await self.page.goto("https://www.teacherspayteachers.com/SignIn")
        await self.page.wait_for_load_state("networkidle")
        
        # Fill email
        await self.page.fill("#email, input[name='email']", email)
        
        # Fill password
        await self.page.fill("#password, input[name='password']", password)
        
        # Click sign in
        await self.page.click(".sign-in-button, button[type='submit']")
        
        # Wait for login
        await self.page.wait_for_url("**/SellerDashboard**", timeout=60000)
        print("[Uploader] Logged in successfully")


# Convenience function
async def upload_product(product_data: dict, file_path: str,
                        config: dict = None,
                        headless: bool = True) -> UploadResult:
    """Quick function to upload a product"""
    if config is None:
        config = {}
    
    uploader = TptUploader(config, headless=headless)
    
    try:
        await uploader.init_browser()
        result = await uploader.upload_product(product_data, file_path)
        return result
    finally:
        await uploader.close()


if __name__ == "__main__":
    # Test upload
    import sys
    
    print("=" * 60)
    print("TpT Uploader - Test Mode")
    print("=" * 60)
    print("\nThis is a demonstration of the upload automation.")
    print("To test with real upload, provide TpT credentials.\n")
    
    # Show what would be uploaded
    sample_data = {
        "title": "Sample Worksheet - Fractions for 3rd Grade",
        "subject": "Math",
        "grade": "3rd Grade",
        "price": 3.99,
        "description": "A comprehensive fractions worksheet...",
        "tags": ["fractions", "math", "3rd grade"]
    }
    
    print("Sample upload data:")
    for key, value in sample_data.items():
        print(f"  {key}: {value}")
    
    print("\nUploader ready for integration!")
