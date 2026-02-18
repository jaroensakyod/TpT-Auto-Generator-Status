#!/usr/bin/env python3
# backend/file_generator.py - File Generator (PDF/Word)
# Generates worksheet files from AI content

import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.platypus.tables import Table, TableStyle
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE


@dataclass
class WorksheetFile:
    """Generated worksheet file"""
    pdf_path: str
    docx_path: str = None
    questions: list = None
    answers: list = None
    metadata: dict = None


class FileGenerator:
    """
    Generates PDF and Word files from worksheet content
    """
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Create worksheets subdirectory
        self.worksheets_dir = self.output_dir / "worksheets"
        self.worksheets_dir.mkdir(exist_ok=True)
    
    def generate_worksheet(self, title: str, subject: str, grade: str,
                           questions: list, answers: list,
                           cover_image: str = None,
                           include_cover: bool = True,
                           tone: str = "formal") -> WorksheetFile:
        """
        Generate both PDF and Word files from questions
        
        Args:
            title: Worksheet title
            subject: Subject (Math, Reading, etc.)
            grade: Grade level
            questions: List of question dicts
            answers: List of answer dicts
            cover_image: Path to cover image (optional)
            include_cover: Whether to include cover page
        
        Returns:
            WorksheetFile with paths
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = self._slugify(title)[:30]
        
        # Generate PDF
        pdf_path = self.worksheets_dir / f"{safe_title}_{timestamp}.pdf"
        self._generate_pdf(pdf_path, title, subject, grade, questions, answers,
                         include_cover, tone)
        
        # Generate Word
        docx_path = self.worksheets_dir / f"{safe_title}_{timestamp}.docx"
        self._generate_docx(docx_path, title, subject, grade, questions, answers,
                           tone)
        
        return WorksheetFile(
            pdf_path=str(pdf_path),
            docx_path=str(docx_path),
            questions=questions,
            answers=answers,
            metadata={
                "title": title,
                "subject": subject,
                "grade": grade,
                "generated_at": timestamp,
                "question_count": len(questions),
                "answer_count": len(answers)
            }
        )
    
    def _generate_pdf(self, path: Path, title: str, subject: str, grade: str,
                     questions: list, answers: list, include_cover: bool, tone: str):
        """Generate PDF worksheet"""
        
        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            rightMargin=72, leftMargin=72,
            topMargin=72, bottomMargin=72
        )
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=HexColor('#1a1a2e')
        )
        
        question_style = ParagraphStyle(
            'Question',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=12,
            leftIndent=20
        )
        
        option_style = ParagraphStyle(
            'Option',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=6,
            leftIndent=40
        )
        
        answer_style = ParagraphStyle(
            'Answer',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=30,
            leftIndent=40,
            textColor=HexColor('#666666')
        )
        
        story = []
        
        # Cover page
        if include_cover:
            # Title
            story.append(Spacer(1, 2*inch))
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 0.5*inch))
            story.append(Paragraph(f"Subject: {subject}", styles['Heading2']))
            story.append(Paragraph(f"Grade: {grade}", styles['Heading2']))
            story.append(Spacer(1, 0.5*inch))
            story.append(Paragraph("Name: __________________________", styles['Normal']))
            story.append(Paragraph("Date: __________________________", styles['Normal']))
            story.append(PageBreak())
        
        # Questions
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 0.2*inch))
        
        for i, q in enumerate(questions, 1):
            # Question text
            story.append(Paragraph(f"{i}. {q.get('text', '')}", question_style))
            
            # Options if multiple choice
            options = q.get('options', [])
            if options:
                for opt in options:
                    letter = opt.get('letter', '').upper()
                    text = opt.get('text', '')
                    story.append(Paragraph(f"   {letter}) {text}", option_style))
            
            story.append(Spacer(1, 0.1*inch))
        
        # Answer key
        story.append(PageBreak())
        story.append(Paragraph("Answer Key", title_style))
        story.append(Spacer(1, 0.3*inch))
        
        for ans in answers:
            q_num = ans.get('question', '?')
            answer = ans.get('answer', '')
            story.append(Paragraph(f"{q_num}. {answer}", answer_style))
        
        # Build PDF
        doc.build(story)
        print(f"[Generator] PDF created: {path}")
    
    def _generate_docx(self, path: Path, title: str, subject: str, grade: str,
                      questions: list, answers: list, tone: str):
        """Generate Word document"""
        
        doc = Document()
        
        # Title
        title_heading = doc.add_heading(title, 0)
        title_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Subtitle
        doc.add_paragraph(f"Subject: {subject}").alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph(f"Grade: {grade}").alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Name and date
        doc.add_paragraph()
        doc.add_paragraph("Name: __________________________")
        doc.add_paragraph("Date: __________________________")
        
        doc.add_paragraph()
        
        # Questions
        for i, q in enumerate(questions, 1):
            # Question
            p = doc.add_paragraph()
            p.add_run(f"{i}. ").bold = True
            p.add_run(q.get('text', ''))
            
            # Options
            options = q.get('options', [])
            for opt in options:
                letter = opt.get('letter', '').upper()
                text = opt.get('text', '')
                option_p = doc.add_paragraph()
                option_p.style = 'List Bullet'
                option_p.add_run(f"{letter}) {text}")
            
            doc.add_paragraph()
        
        # Answer Key
        doc.add_page_break()
        doc.add_heading("Answer Key", level=0)
        
        for ans in answers:
            q_num = ans.get('question', '?')
            answer = ans.get('answer', '')
            doc.add_paragraph(f"{q_num}. {answer}")
        
        # Save
        doc.save(str(path))
        print(f"[Generator] Word created: {path}")
    
    def _slugify(self, text: str) -> str:
        """Convert text to slug format"""
        import re
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s-]', '', text)
        text = re.sub(r'[\s_-]+', '-', text)
        text = text.strip('-')
        return text
    
    def generate_from_text(self, title: str, content: str,
                          output_format: str = "both") -> WorksheetFile:
        """
        Generate worksheet from plain text content
        Useful when Gemini returns formatted text
        """
        import re
        
        # Parse questions and answers from text
        questions = []
        answers = []
        
        lines = content.split('\n')
        current_q = None
        
        for line in lines:
            line = line.strip()
            
            # Question
            q_match = re.match(r'(?:\*\*)?Question\s*(\d+)[\.:\)]\s*(.+)', line, re.IGNORECASE)
            if q_match:
                current_q = {
                    'number': q_match.group(1),
                    'text': q_match.group(2),
                    'options': []
                }
                questions.append(current_q)
                continue
            
            # Option
            opt_match = re.match(r'([a-d])[\.\)]\s*(.+)', line, re.IGNORECASE)
            if opt_match and current_q:
                current_q['options'].append({
                    'letter': opt_match.group(1),
                    'text': opt_match.group(2)
                })
                continue
            
            # Answer
            ans_match = re.match(r'(\d+)[\.\)]\s*([a-d])', line, re.IGNORECASE)
            if ans_match:
                answers.append({
                    'question': ans_match.group(1),
                    'answer': ans_match.group(2)
                })
                continue
        
        # Extract subject and grade from title (simple heuristic)
        subject = "General"
        grade = "K-5"
        
        grade_match = re.search(r'(\d+)(?:st|nd|rd|th)\s*Grade', title, re.IGNORECASE)
        if grade_match:
            grade = f"{grade_match.group(1)}th Grade"
        
        if 'math' in title.lower():
            subject = "Math"
        elif 'reading' in title.lower() or 'comprehension' in title.lower():
            subject = "Reading"
        elif 'science' in title.lower():
            subject = "Science"
        
        # Generate files
        return self.generate_worksheet(
            title=title,
            subject=subject,
            grade=grade,
            questions=questions,
            answers=answers,
            include_cover=True
        )


# Convenience function
def create_worksheet(title: str, questions: list, answers: list,
                    output_dir: str = "output") -> WorksheetFile:
    """Quick function to create worksheet"""
    generator = FileGenerator(output_dir)
    return generator.generate_worksheet(
        title=title,
        subject="General",
        grade="K-5",
        questions=questions,
        answers=answers
    )


if __name__ == "__main__":
    # Test file generation
    print("=" * 60)
    print("File Generator - Test Mode")
    print("=" * 60)
    
    # Sample data
    sample_questions = [
        {
            'number': '1',
            'text': 'What is 5 + 7?',
            'options': [
                {'letter': 'a', 'text': '10'},
                {'letter': 'b', 'text': '11'},
                {'letter': 'c', 'text': '12'},
                {'letter': 'd', 'text': '13'}
            ]
        },
        {
            'number': '2',
            'text': 'What is 15 - 8?',
            'options': [
                {'letter': 'a', 'text': '5'},
                {'letter': 'b', 'text': '6'},
                {'letter': 'c', 'text': '7'},
                {'letter': 'd', 'text': '8'}
            ]
        }
    ]
    
    sample_answers = [
        {'question': '1', 'answer': 'c'},
        {'question': '2', 'answer': 'c'}
    ]
    
    print("\nSample questions:", len(sample_questions))
    print("Sample answers:", len(sample_answers))
    
    print("\nGenerating worksheet files...")
    
    generator = FileGenerator()
    result = generator.generate_worksheet(
        title="Simple Math Worksheet",
        subject="Math",
        grade="2nd Grade",
        questions=sample_questions,
        answers=sample_answers
    )
    
    print(f"\nGenerated files:")
    print(f"  PDF: {result.pdf_path}")
    print(f"  Word: {result.docx_path}")
