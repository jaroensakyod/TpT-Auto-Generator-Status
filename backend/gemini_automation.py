#!/usr/bin/env python3
# backend/gemini_automation.py - Gemini Web Automation (REAL IMPLEMENTATION)
# Automates Gemini Web to generate worksheet content

import asyncio
from datetime import datetime
from typing import Optional, Dict
from dataclasses import dataclass


@dataclass
class GeminiResult:
    """Result from Gemini generation"""
    success: bool
    response_text: str = ""
    questions: list = None
    answers: list = None
    error: Optional[str] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.questions is None:
            self.questions = []
        if self.answers is None:
            self.answers = []
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class GeminiWebAutomation:
    """
    Automates Gemini Web (gemini.google.com)
    Uses Playwright for browser automation
    No API key needed - uses free web interface!
    """
    
    def __init__(self, config=None, headless=False):
        self.config = config or {}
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
            viewport={'width': 1280, 'height': 900},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        self.page = await self.context.new_page()
        self.page.set_default_timeout(120000)  # 2 minutes for generation
        
        print("[Gemini] Browser initialized")
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
            print("[Gemini] Browser closed")
    
    async def generate(self, prompt: str) -> GeminiResult:
        """
        Generate content using Gemini Web
        
        Args:
            prompt: The prompt to send to Gemini
        
        Returns:
            GeminiResult with generated content
        """
        print("[Gemini] Starting generation...")
        
        try:
            # Step 1: Open Gemini
            await self._open_gemini()
            
            # Step 2: Check login status
            await self._check_login()
            
            # Step 3: Start new chat
            await self._start_new_chat()
            
            # Step 4: Enter prompt
            await self._enter_prompt(prompt)
            
            # Step 5: Wait for generation
            await self._wait_for_generation()
            
            # Step 6: Extract response
            response_text = await self._extract_response()
            
            # Step 7: Parse questions and answers
            questions, answers = self._parse_response(response_text)
            
            print(f"[Gemini] Generated {len(questions)} questions")
            
            return GeminiResult(
                success=True,
                response_text=response_text,
                questions=questions,
                answers=answers
            )
            
        except Exception as e:
            error_msg = str(e)
            print(f"[Gemini] Error: {error_msg}")
            
            return GeminiResult(
                success=False,
                error=error_msg
            )
    
    async def _open_gemini(self):
        """Open Gemini Web"""
        print("[Gemini] Opening Gemini...")
        await self.page.goto("https://gemini.google.com")
        await self.page.wait_for_load_state("networkidle")
    
    async def _check_login(self):
        """Check if user is logged in"""
        # Check for login button
        try:
            login_btn = await self.page.query_selector(".sign-in-button, [data-test='login']")
            if login_btn:
                print("[Gemini] Please log in to Gemini manually!")
                print("[Gemini] Waiting for login confirmation...")
                
                # Wait for login (user manually logs in)
                await self.page.wait_for_selector(
                    ".chat-container, [data-test='chat-input']",
                    timeout=120000  # 2 minutes
                )
                
                print("[Gemini] Logged in successfully")
        except Exception as e:
            # Already logged in, continue
            pass
    
    async def _start_new_chat(self):
        """Start a new chat"""
        try:
            # Check for new chat button
            new_chat_btn = await self.page.query_selector(
                ".new-chat-button, [data-test='new-chat'], button:has-text('New chat')"
            )
            if new_chat_btn:
                await new_chat_btn.click()
                await asyncio.sleep(500)
        except:
            # Chat might already be fresh
            pass
    
    async def _enter_prompt(self, prompt: str):
        """Enter the prompt in the chat input"""
        print("[Gemini] Entering prompt...")
        
        # Find textarea
        textarea = await self.page.query_selector(
            "textarea, [data-test='prompt-input'], .prompt-textarea, [contenteditable='true']"
        )
        
        if textarea:
            await textarea.fill(prompt)
            
            # Click send button
            send_btn = await self.page.query_selector(
                ".send-button, [data-test='send'], button[type='submit']"
            )
            
            if send_btn:
                await send_btn.click()
                print("[Gemini] Prompt sent")
        else:
            raise Exception("Could not find chat input")
    
    async def _wait_for_generation(self):
        """Wait for Gemini to finish generating"""
        print("[Gemini] Waiting for generation...")
        
        # Wait for thinking to start
        try:
            await self.page.wait_for_selector(
                ".thinking-indicator, [data-test='generating']",
                timeout=10000
            )
        except:
            pass  # Might have already finished
        
        # Wait for generation to complete
        try:
            await self.page.wait_for_selector(
                ".response-complete, [data-test='response-complete']",
                timeout=300000  # 5 minutes
            )
        except:
            # Check if response is already there
            response = await self.page.query_selector(".response-text, [data-test='response']")
            if not response:
                raise Exception("Generation timed out")
        
        print("[Gemini] Generation complete")
    
    async def _extract_response(self) -> str:
        """Extract the generated response text"""
        # Try different selectors
        selectors = [
            ".response-text",
            "[data-test='response']",
            ".markdown-content",
            "[data-test='generated-text']"
        ]
        
        for selector in selectors:
            try:
                response_elem = await self.page.query_selector(selector)
                if response_elem:
                    text = await response_elem.inner_text()
                    if text and len(text.strip()) > 10:
                        return text.strip()
            except:
                continue
        
        # Fallback: get all text content
        try:
            # Try to get the main content area
            content = await self.page.evaluate("""
                const main = document.querySelector('.main-content, .chat-content');
                if (main) return main.innerText;
                return document.body.innerText.substring(0, 10000);
            """)
            return content
        except:
            raise Exception("Could not extract response")
    
    def _parse_response(self, response_text: str):
        """Parse questions and answers from response"""
        import re
        
        questions = []
        answers = []
        
        # Split into sections
        lines = response_text.split('\n')
        
        current_q = None
        current_options = []
        
        for line in lines:
            line = line.strip()
            
            # Question patterns
            q_match = re.match(r'(?:\*\*)?Question\s*(\d+)[\.:\)]\s*(.+)', line, re.IGNORECASE)
            if q_match:
                # Save previous question if exists
                if current_q:
                    questions.append({
                        'number': current_q['number'],
                        'text': current_q['text'],
                        'options': current_options
                    })
                
                current_q = {
                    'number': q_match.group(1),
                    'text': q_match.group(2)
                }
                current_options = []
                continue
            
            # Option patterns
            opt_match = re.match(r'([a-d])[\.\)]\s*(.+)', line, re.IGNORECASE)
            if opt_match and current_q:
                current_options.append({
                    'letter': opt_match.group(1),
                    'text': opt_match.group(2)
                })
                continue
            
            # Answer line
            if 'answer' in line.lower() and ':' in line:
                ans_match = re.search(r'[:\-]?\s*([a-d])[\.\)]?\s*$', line, re.IGNORECASE)
                if ans_match:
                    answers.append({
                        'question': current_q['number'] if current_q else '?',
                        'answer': ans_match.group(1)
                    })
                continue
        
        # Save last question
        if current_q:
            questions.append({
                'number': current_q['number'],
                'text': current_q['text'],
                'options': current_options
            })
        
        return questions, answers
    
    async def generate_multiple(self, prompts: list, delay: int = 2) -> list:
        """
        Generate content from multiple prompts
        Useful for generating variations
        """
        results = []
        
        for i, prompt in enumerate(prompts):
            print(f"[Gemini] Generating {i+1}/{len(prompts)}...")
            
            result = await self.generate(prompt)
            results.append(result)
            
            # Delay between generations
            if i < len(prompts) - 1:
                print(f"[Gemini] Waiting {delay} seconds...")
                await asyncio.sleep(delay)
        
        return results


# Convenience function
async def generate_with_gemini(prompt: str, headless: bool = False) -> GeminiResult:
    """
    Quick function to generate content with Gemini Web
    """
    gemini = GeminiWebAutomation(headless=headless)
    
    try:
        await gemini.init_browser()
        result = await gemini.generate(prompt)
        return result
    finally:
        await gemini.close()


if __name__ == "__main__":
    # Test Gemini automation
    import sys
    
    print("=" * 60)
    print("Gemini Web Automation - Test Mode")
    print("=" * 60)
    
    # Test prompt
    test_prompt = """Create a simple math worksheet about addition for 1st Grade.
    
Requirements:
- 5 multiple choice questions
- Numbers up to 20
- Include answer key

Format:
Question 1: What is 5 + 3?
a) 6
b) 7
c) 8
d) 9
Answer: c)

Continue for all questions...

Answer Key:
1. c)
2. a)
etc.
"""
    
    print("\nTo test with real Gemini automation:")
    print("1. Run: python -c \"from backend.gemini_automation import *; asyncio.run(generate_with_gemini('test'))\"")
    print("2. Gemini will open in browser")
    print("3. Log in if needed")
    print("4. Automation will run automatically\n")
    
    print("Sample prompt:")
    print(test_prompt[:200] + "...")
