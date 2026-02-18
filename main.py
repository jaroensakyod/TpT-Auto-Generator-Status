#!/usr/bin/env python3
# main.py - TpT Auto-Generator Main Runner
# Complete workflow: Scrape -> Analyze -> Generate -> Upload

import asyncio
import sys
from pathlib import Path
from datetime import datetime
import yaml
import json

# Import backend modules
from backend.scraper import TptScraper
from backend.analyzer import ProductAnalyzer
from backend.prompt_builder import PromptBuilder, create_worksheet_prompt
from backend.gemini_automation import GeminiWebAutomation
from backend.file_generator import FileGenerator
from backend.uploader import TptUploader


class TptAutoGenerator:
    """
    Main orchestrator for TpT automation
    Complete workflow in one class
    """
    
    def __init__(self, config_path="config.yaml"):
        # Load config
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Setup paths
        self.base_path = Path(config_path).parent
        self.output_path = self.base_path / "output"
        self.output_path.mkdir(exist_ok=True)
        
        # Initialize components
        self.scraper = TptScraper(self.config)
        self.analyzer = ProductAnalyzer()
        self.prompt_builder = PromptBuilder()
        self.gemini = GeminiWebAutomation(self.config)
        self.file_gen = FileGenerator(str(self.output_path))
        self.uploader = TptUploader(self.config)
        
        # Stats
        self.stats = {
            "products_created": 0,
            "start_time": None,
            "errors": []
        }
    
    async def run_full_workflow(self, product_url: str = None,
                                auto_upload: bool = False,
                                headless: bool = False):
        """
        Run the complete automation workflow
        
        Args:
            product_url: TpT product URL (None for manual)
            auto_upload: Whether to auto-upload to TpT
            headless: Run browser in headless mode
        """
        self.stats["start_time"] = datetime.now()
        
        print("=" * 60)
        print("TpT Auto-Generator - Full Workflow")
        print("=" * 60)
        
        try:
            # Step 1: Scrape Product
            print("\n[STEP 1] Scraping product data...")
            if product_url:
                await self.scraper.init_browser()
                product_data = await self.scraper.extract_product_data(product_url)
            else:
                print("No URL provided - using manual mode")
                product_data = await self._manual_input()
            
            # Step 2: Analyze Pattern
            print("\n[STEP 2] Analyzing product pattern...")
            analysis = self.analyzer.analyze(product_data)
            self._print_analysis(analysis)
            
            # Step 3: Build Prompt
            print("\n[STEP 3] Building Gemini prompt...")
            prompt = self.prompt_builder.build_worksheet_prompt(analysis)
            print(f"Prompt created ({len(prompt.main_prompt)} chars)")
            
            # Step 4: Generate with Gemini
            print("\n[STEP 4] Generating with Gemini Web...")
            self.gemini.headless = headless
            await self.gemini.init_browser()
            gemini_result = await self.gemini.generate(prompt.main_prompt)
            
            if not gemini_result.success:
                print(f"Gemini failed: {gemini_result.error}")
                return
            
            print(f"Generated {len(gemini_result.questions)} questions")
            
            # Step 5: Generate Files
            print("\n[STEP 5] Generating worksheet files...")
            worksheet = self.file_gen.generate_from_text(
                title=product_data.get("title", "Generated Worksheet"),
                content=gemini_result.response_text
            )
            print(f"Files created: {worksheet.pdf_path}")
            
            # Step 6: Upload to TpT
            if auto_upload:
                print("\n[STEP 6] Uploading to TpT...")
                await self.uploader.init_browser()
                result = await self.uploader.upload_product(
                    product_data={
                        **product_data,
                        "description": self._generate_description(analysis),
                        "tags": analysis.keywords
                    },
                    file_path=worksheet.pdf_path,
                    ai_disclosure=True
                )
                
                if result.success:
                    print(f"Uploaded: {result.url}")
                else:
                    print(f"Upload failed: {result.error}")
            
            # Update stats
            self.stats["products_created"] += 1
            self._print_stats()
            
        except Exception as e:
            error_msg = str(e)
            print(f"\nError: {error_msg}")
            self.stats["errors"].append({
                "time": datetime.now().isoformat(),
                "error": error_msg
            })
        
        finally:
            # Cleanup
            await self.scraper.close()
            await self.gemini.close()
            await self.uploader.close()
    
    async def _manual_input(self) -> dict:
        """Get product data manually"""
        print("\nManual input mode:")
        
        title = input("Title: ").strip() or "Sample Worksheet"
        subject = input("Subject [Math]: ").strip() or "Math"
        grade = input("Grade [3rd Grade]: ").strip() or "3rd Grade"
        price = input("Price [$3.99]: ").strip() or "3.99"
        description = input("Description: ").strip() or "A worksheet generated by AI."
        tags_input = input("Tags (comma separated): ").strip()
        tags = [t.strip() for t in tags_input.split(",")] if tags_input else []
        
        return {
            "title": title,
            "subject": subject,
            "grade": grade,
            "price": f"${price}",
            "description": description,
            "tags": tags,
            "page_count": 2
        }
    
    def _print_analysis(self, analysis):
        """Print analysis results"""
        print(f"\n  Topic: {analysis.topic}")
        print(f"  Subject: {analysis.subject}")
        print(f"  Grade: {analysis.grade_level}")
        print(f"  Difficulty: {analysis.difficulty.value}")
        print(f"  Questions: ~{analysis.estimated_questions}")
        print(f"  Question Types: {[qt.value for qt in analysis.question_types]}")
        print(f"  Suggested Price: ${analysis.pricing_suggestion:.2f}")
    
    def _generate_description(self, analysis) -> str:
        """Generate TpT description"""
        return f"""Looking for a comprehensive worksheet on {analysis.topic}?

This {analysis.grade_level} {analysis.subject} resource covers:
{chr(10).join('- ' + t for t in analysis.topics_covered[:5])}

What's Included:
- {analysis.estimated_questions} questions
- Answer key included
- Printable PDF format
- Ready to use immediately!

Perfect for:
- Morning work / warm-up
- Independent practice
- Homework
- Test review

Grade {analysis.grade_level} appropriate.
"""
    
    def _print_stats(self):
        """Print current stats"""
        elapsed = (datetime.now() - self.stats["start_time"]).total_seconds() / 60
        
        print("\n" + "=" * 60)
        print("STATISTICS")
        print("=" * 60)
        print(f"  Products Created: {self.stats['products_created']}")
        print(f"  Time Elapsed: {elapsed:.1f} minutes")
        print(f"  Errors: {len(self.stats['errors'])}")
        print("=" * 60)


async def demo_mode():
    """Run in demo mode without real automation"""
    print("\n" + "=" * 60)
    print("DEMO MODE - Showing workflow without real automation")
    print("=" * 60)
    
    # Load config
    with open("config.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize components
    analyzer = ProductAnalyzer()
    prompt_builder = PromptBuilder()
    file_gen = FileGenerator("output")
    
    # Sample product data (simulated)
    sample_data = {
        "title": "Fractions Worksheet for 3rd Grade",
        "subject": "Math",
        "grade": "3rd Grade",
        "price": "$3.99",
        "description": "A fractions worksheet with multiple choice and fill-in-the-blank questions.",
        "tags": ["fractions", "math", "3rd grade", "worksheet"],
        "page_count": 3
    }
    
    print("\n[1] Sample product data loaded:")
    print(f"    Title: {sample_data['title']}")
    print(f"    Subject: {sample_data['subject']}")
    print(f"    Grade: {sample_data['grade']}")
    
    # Analyze
    print("\n[2] Analyzing product pattern...")
    analysis = analyzer.analyze(sample_data)
    print(f"    Topic: {analysis.topic}")
    print(f"    Question Types: {[qt.value for qt in analysis.question_types]}")
    print(f"    Estimated Questions: {analysis.estimated_questions}")
    
    # Build prompt
    print("\n[3] Building Gemini prompt...")
    prompt = prompt_builder.build_worksheet_prompt(analysis, num_questions=10)
    print(f"    Prompt length: {len(prompt.main_prompt)} chars")
    print(f"    Preview: {prompt.main_prompt[:200]}...")
    
    # Show what files would be generated
    print("\n[4] Files that would be generated:")
    print("    - PDF worksheet with questions and answer key")
    print("    - Word document for editing")
    
    # Generate sample files
    print("\n[5] Generating sample files...")
    questions = [
        {'number': '1', 'text': 'What is 1/2 + 1/4?', 
         'options': [{'letter': 'a', 'text': '1/4'}, {'letter': 'b', 'text': '1/2'}, 
                    {'letter': 'c', 'text': '3/4'}, {'letter': 'd', 'text': '1'}]},
        {'number': '2', 'text': 'Which fraction is larger: 1/3 or 1/5?', 
         'options': [{'letter': 'a', 'text': '1/3'}, {'letter': 'b', 'text': '1/5'}, 
                    {'letter': 'c', 'text': 'Equal'}, {'letter': 'd', 'text': 'Cannot tell'}]}
    ]
    answers = [{'question': '1', 'answer': 'c'}, {'question': '2', 'answer': 'a'}]
    
    worksheet = file_gen.generate_worksheet(
        title=sample_data['title'],
        subject=sample_data['subject'],
        grade=sample_data['grade'],
        questions=questions,
        answers=answers
    )
    
    print(f"    PDF: {worksheet.pdf_path}")
    print(f"    Word: {worksheet.docx_path}")
    
    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60)
    print("\nTo run real automation:")
    print("1. python main.py --url <TpT_product_url>")
    print("2. Browser will open for Gemini interaction")
    print("3. System will generate and optionally upload")


def main():
    """Main entry point"""
    print("\n" + "=" * 60)
    print("TpT Auto-Generator - Main Runner")
    print("=" * 60)
    
    # Check arguments
    url = None
    auto_upload = False
    headless = False
    demo = True
    
    for arg in sys.argv[1:]:
        if arg.startswith("--url="):
            url = arg.replace("--url=", "")
            demo = False
        elif arg == "--upload":
            auto_upload = True
        elif arg == "--headless":
            headless = True
        elif arg == "--help":
            print("""
Usage: python main.py [options]

Options:
  --url=<url>     TpT product URL to clone
  --upload        Auto-upload to TpT
  --headless      Run in headless mode
  --demo          Run demo mode (default)
  --help          Show this help

Examples:
  python main.py --demo
  python main.py --url="https://www.teacherspayteachers.com/Product/..."
  python main.py --url="..." --upload --headless
            """)
            return
    
    if demo:
        asyncio.run(demo_mode())
    else:
        generator = TptAutoGenerator()
        asyncio.run(generator.run_full_workflow(
            product_url=url,
            auto_upload=auto_upload,
            headless=headless
        ))


if __name__ == "__main__":
    main()
