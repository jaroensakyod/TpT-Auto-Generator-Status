#!/usr/bin/env python3
# server.py - Local HTTP Server for Extension Communication
# Extension calls this server to run automation

import asyncio
import json
from datetime import datetime
from pathlib import Path
from aiohttp import web
import yaml

# Import backend modules
from backend.scraper import TptScraper
from backend.analyzer import ProductAnalyzer
from backend.prompt_builder import PromptBuilder
from backend.gemini_automation import GeminiWebAutomation
from backend.file_generator import FileGenerator
from backend.uploader import TptUploader


class AutomationServer:
    """HTTP server for extension communication"""
    
    def __init__(self, config_path="config.yaml"):
        # Load config
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # State
        self.state = {
            "is_running": False,
            "products_found": [],
            "selected_product": None,
            "current_step": 0,
            "stats": {
                "products_created": 0,
                "start_time": None,
                "errors": []
            }
        }
        
        # Components
        self.scraper = None
        self.analyzer = ProductAnalyzer()
        self.gemini = None
        self.uploader = None
        self.file_gen = None
    
    def create_app(self):
        """Create aiohttp app"""
        app = web.Application()
        
        # Routes
        app.router.add_get('/api/status', self.get_status)
        app.router.add_post('/api/start', self.start_automation)
        app.router.add_post('/api/stop', self.stop_automation)
        app.router.add_get('/api/products', self.get_products)
        app.router.add_post('/api/select', self.select_product)
        app.router.add_post('/api/generate', self.generate_product)
        app.router.add_post('/api/upload', self.upload_product)
        app.router.add_get('/api/config', self.get_config)
        
        return app
    
    async def get_status(self, request):
        """Get current status"""
        return web.json_response({
            "running": self.state["is_running"],
            "step": self.state["current_step"],
            "stats": self.state["stats"],
            "products_count": len(self.state["products_found"]),
            "selected_product": self.state["selected_product"]
        })
    
    async def start_automation(self, request):
        """Start automation - find products"""
        data = await request.json()
        
        # Handle both formats: {filters: {...}} or {subject: ..., grade: ...}
        if "filters" in data:
            filters = data.get("filters", {})
        else:
            filters = data  # Direct format from extension
        
        print(f"[Server] Starting automation with data: {filters}")
        
        self.state["is_running"] = True
        self.state["current_step"] = 1
        self.state["start_time"] = datetime.now().isoformat()
        
        # Initialize scraper and find products
        self.scraper = TptScraper(self.config)
        await self.scraper.init_browser()
        
        # Search for products using the scraper's method
        query = filters.get("query") or filters.get("subject", "worksheet")
        subject = filters.get("subject", "Math")
        grade = filters.get("grade", "3rd Grade")
        
        print(f"[Server] Searching TpT: query='{query}', subject='{subject}', grade='{grade}'...")
        
        # Use the scraper's get_search_results method
        product_urls = await self.scraper.get_search_results(
            query=query,
            subject=subject,
            grade=grade,
            limit=10
        )
        
        print(f"[Server] Found {len(product_urls)} product URLs")
        
        # Analyze each product
        product_list = []
        for url in product_urls[:5]:  # Get top 5
            try:
                product_data = await self.scraper.extract_product_data(url)
                analysis = self.analyzer.analyze(product_data)
                
                product_list.append({
                    "url": url,
                    "title": product_data.get("title", "")[:100],
                    "subject": analysis.subject,
                    "grade": analysis.grade_level,
                    "price": product_data.get("price", ""),
                    "downloads": product_data.get("downloads", 0),
                    "topic": analysis.topic,
                    "question_types": [qt.value for qt in analysis.question_types],
                    "difficulty": analysis.difficulty.value,
                    "confidence": analysis.raw_confidence
                })
                print(f"[Server] Analyzed: {product_data.get('title', '')[:50]}...")
            except Exception as e:
                print(f"[Server] Error analyzing {url}: {e}")
        
        self.state["products_found"] = product_list
        self.state["current_step"] = 2
        
        return web.json_response({
            "success": True,
            "products": product_list,
            "message": f"Found {len(product_list)} products"
        })
    
    async def stop_automation(self, request):
        """Stop automation"""
        self.state["is_running"] = False
        if self.scraper:
            await self.scraper.close()
        if self.gemini:
            await self.gemini.close()
        if self.uploader:
            await self.uploader.close()
        
        return web.json_response({
            "success": True,
            "message": "Automation stopped"
        })
    
    async def get_products(self, request):
        """Get found products"""
        return web.json_response({
            "products": self.state["products_found"],
            "count": len(self.state["products_found"])
        })
    
    async def select_product(self, request):
        """User selects a product to clone"""
        data = await request.json()
        product_url = data.get("url")
        
        print(f"[Server] Selected product: {product_url}")
        
        # Find product in list
        for product in self.state["products_found"]:
            if product["url"] == product_url:
                self.state["selected_product"] = product
                break
        
        self.state["current_step"] = 3
        
        return web.json_response({
            "success": True,
            "product": self.state["selected_product"]
        })
    
    async def generate_product(self, request):
        """Generate new product from selected"""
        if not self.state["selected_product"]:
            return web.json_response({
                "success": False,
                "error": "No product selected"
            })
        
        print(f"[Server] Generating from: {self.state['selected_product']['title']}")
        
        # Initialize components
        self.gemini = GeminiWebAutomation(self.config)
        await self.gemini.init_browser()
        
        # Build prompt
        prompt_builder = PromptBuilder()
        
        # Create analysis from selected product
        product = self.state["selected_product"]
        analysis = self.analyzer.analyze({
            "title": product["title"],
            "subject": product["subject"],
            "grade": product["grade"],
            "description": "",
            "tags": [product["topic"]]
        })
        
        prompt = prompt_builder.build_worksheet_prompt(analysis)
        
        # Generate with Gemini
        self.state["current_step"] = 4
        result = await self.gemini.generate(prompt.main_prompt)
        
        if not result.success:
            return web.json_response({
                "success": False,
                "error": result.error
            })
        
        # Generate files
        self.file_gen = FileGenerator("output")
        worksheet = self.file_gen.generate_from_text(
            title=f"Generated - {product['title']}",
            content=result.response_text
        )
        
        self.state["current_step"] = 5
        
        return web.json_response({
            "success": True,
            "questions_count": len(result.questions),
            "files": {
                "pdf": worksheet.pdf_path,
                "docx": worksheet.docx_path
            }
        })
    
    async def upload_product(self, request):
        """Upload generated product to TpT"""
        data = await request.json()
        
        product = self.state["selected_product"]
        file_path = data.get("file_path")
        
        if not file_path:
            return web.json_response({
                "success": False,
                "error": "No file generated"
            })
        
        print(f"[Server] Uploading to TpT...")
        
        # Initialize uploader
        self.uploader = TptUploader(self.config)
        await self.uploader.init_browser()
        
        # Upload
        result = await self.uploader.upload_product(
            product_data={
                "title": f"Generated - {product['title']}",
                "subject": product["subject"],
                "grade": product["grade"],
                "price": product["price"],
                "tags": [product["topic"], product["subject"], product["grade"]]
            },
            file_path=file_path,
            ai_disclosure=True
        )
        
        self.state["current_step"] = 6
        self.state["stats"]["products_created"] += 1
        
        # Cleanup
        await self.uploader.close()
        await self.gemini.close()
        
        return web.json_response({
            "success": result.success,
            "url": result.url,
            "error": result.error
        })
    
    async def get_config(self, request):
        """Get configuration for extension"""
        return web.json_response({
            "subjects": self.config.get("filters", {}).get("subjects", []),
            "grades": self.config.get("filters", {}).get("grades", []),
            "default_wait": self.config.get("automation", {}).get("wait_between_posts", 5),
            "daily_limit": self.config.get("automation", {}).get("daily_limit", 10)
        })


# Create and run server
async def main():
    server = AutomationServer()
    app = server.create_app()
    
    # Add CORS headers
    async def cors_handler(request):
        response = web.Response()
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    
    # Handle OPTIONS requests
    app.router.add_options('/api/{path:.*}', cors_handler)
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, 'localhost', 8765)
    
    print("=" * 60)
    print("TpT Auto-Generator Server")
    print("=" * 60)
    print("Server running at: http://localhost:8765")
    print("Ready for extension connection!")
    print("=" * 60)
    
    await site.start()
    
    # Keep running
    try:
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        print("\nShutting down...")
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
