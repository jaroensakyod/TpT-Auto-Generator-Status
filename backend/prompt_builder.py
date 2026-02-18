#!/usr/bin/env python3
# backend/prompt_builder.py - Gemini Prompt Generator (REAL IMPLEMENTATION)
# Creates optimized prompts for Gemini Web based on product analysis

import random
from datetime import datetime
from typing import List, Dict
from dataclasses import dataclass
from backend.analyzer import ProductAnalysis, QuestionType


@dataclass
class GeminiPrompt:
    """Structured prompt for Gemini"""
    main_prompt: str
    system_prompt: str = ""
    expected_format: str = ""
    examples: List[str] = None
    
    def __post_init__(self):
        if self.examples is None:
            self.examples = []


class PromptBuilder:
    """
    Builds optimized prompts for Gemini Web
    Based on product analysis to create similar content
    """
    
    def __init__(self):
        self.system_context = """You are an expert educational content creator specializing in creating worksheets for K-12 teachers. You create clear, engaging, and pedagogically sound educational materials."""
    
    def build_worksheet_prompt(self, analysis: ProductAnalysis, 
                               num_questions: int = None,
                               include_cover: bool = False) -> GeminiPrompt:
        """
        Build a comprehensive prompt for generating worksheets
        
        Args:
            analysis: ProductAnalysis from analyzer
            num_questions: Override number of questions (auto if None)
            include_cover: Whether to include cover page design
        
        Returns:
            GeminiPrompt object with optimized prompts
        """
        if num_questions is None:
            num_questions = analysis.estimated_questions
        
        # Build topic context
        topic_context = f"""
TOPIC: {analysis.topic}
SUBJECT: {analysis.subject}
GRADE: {analysis.grade_level}
DIFFICULTY: {analysis.difficulty.value.upper()}
"""
        
        # Build question type instructions
        q_type_instructions = self._build_question_type_instructions(analysis.question_types)
        
        # Build format instructions
        format_instructions = self._build_format_instructions(analysis)
        
        # Build content requirements
        content_req = f"""
REQUIRED QUESTIONS: {num_questions}
TOPICS TO COVER: {', '.join(analysis.topics_covered[:5])}
KEYWORDS: {', '.join(analysis.keywords[:5])}
"""
        
        # Combine everything
        main_prompt = f"""# Create an Educational Worksheet

## Task Description
Create a printable worksheet for {analysis.grade_level} students on the topic of {analysis.topic}.

{topic_context}
{q_type_instructions}
{format_instructions}
{content_req}

## Required Elements:
1. Clear title at the top
2. Space for student name and date
3. {num_questions} questions covering {analysis.topic}
4. Clear instructions for each question
5. Adequate space for student answers
6. Answer key at the end

## Question Guidelines:
- Use age-appropriate language for {analysis.grade_level}
- Vary difficulty within the worksheet
- Include real-world examples when possible
- Make questions engaging and clear
- Ensure accurate content and answers

## Answer Key Format:
Provide complete answers with brief explanations where helpful.
"""
        
        return GeminiPrompt(
            main_prompt=main_prompt,
            system_prompt=self.system_context,
            expected_format="plain_text_with_sections"
        )
    
    def build_quick_prompt(self, topic: str, subject: str, grade: str,
                          question_count: int = 10) -> str:
        """
        Quick prompt for simple worksheet generation
        Useful for MVP and testing
        """
        return f"""Create a {subject} worksheet for {grade} students about {topic}.

Requirements:
- {question_count} questions
- Multiple choice format with 4 options each
- Answer key at the end
- Clear instructions
- Space for student name and date

Format:
**Question 1:** [Question text]
a) [Option]
b) [Option]
c) [Option]
d) [Option]

**Answer:** a)

[Continue for all questions...]

---
**Answer Key:**
1. a)
2. b)
etc.
"""
    
    def build_description_prompt(self, analysis: ProductAnalysis,
                               original_title: str) -> str:
        """
        Build a prompt for generating TpT product description
        """
        return f"""Write a compelling TpT product description for:

Original Title: {original_title}
Topic: {analysis.topic}
Subject: {analysis.subject}
Grade: {analysis.grade_level}
Includes: Answer key, {analysis.estimated_pages} pages, {analysis.estimated_questions} questions

## Required Sections:

1. **Engaging Introduction** (2-3 sentences)
   - Hook the buyer
   - Mention what problem this solves

2. **What's Included** (bullet points)
   - {analysis.estimated_pages} printable pages
   - {analysis.estimated_questions} questions
   - Answer key included
   - PDF format, ready to print

3. **How to Use** (bullet points)
   - Morning work / warm-up
   - Independent practice
   - Homework
   - Test review

4. **Keywords for Tags** (comma separated)
   {', '.join(analysis.keywords[:8])}

## Style:
- Professional but warm
- Teacher-to-teacher tone
- Highlight quality and time-saving
- Use 1-2 relevant emojis
"""
    
    def build_cover_prompt(self, analysis: ProductAnalysis) -> str:
        """
        Build a prompt for generating cover page design description
        (Note: For actual image generation, use DALL-E or similar)
        """
        return f"""Describe a worksheet cover page design for:

Title: {analysis.topic}
Subject: {analysis.subject}
Grade: {analysis.grade_level}

## Design Requirements:
- Educational theme appropriate for {analysis.grade_level}
- Clean, professional look
- Space for title (large text)
- Space for "Grade {analysis.grade_level}"
- Subject area indicator
- School/education motif

## Style Suggestions:
- {analysis.tone.upper()} tone
- Include relevant {analysis.subject} imagery
- Color scheme: Blue/Green (professional, educational)
- Easy to read fonts

Describe the complete cover design.
"""
    
    def _build_question_type_instructions(self, question_types: List[QuestionType]) -> str:
        """Build detailed instructions for each question type"""
        instructions = "\n## Question Type Guidelines:\n"
        
        type_guide = {
            QuestionType.MULTIPLE_CHOICE: """
**Multiple Choice:**
- 4 options (a, b, c, d)
- Only ONE correct answer
- Plausible distractors
- Clear question wording""",
            
            QuestionType.FILL_BLANK: """
**Fill in the Blank:**
- 1-2 blanks per question
- Clear context clues
- Grade-appropriate vocabulary""",
            
            QuestionType.MATCHING: """
**Matching:**
- 5-7 items on each side
- Clear categories
- Logical pairings""",
            
            QuestionType.TRUE_FALSE: """
**True/False:**
- Clear, unambiguous statements
- Mix of true and false (60/40 split)
- Statement should be definitively true or false""",
            
            QuestionType.SHORT_ANSWER: """
**Short Answer:**
- Require 1-2 sentences
- Specific, focused question
- Clear what is expected""",
            
            QuestionType.ESSAY: """
**Essay/Writing:**
- Clear writing prompt
- Include criteria/rubric hints
- Writing space provided""",
            
            QuestionType.ORDERING: """
**Ordering/Sequencing:**
- 4-5 items to order
- Logical sequence
- Clear starting point indicated""",
            
            QuestionType.SORTING: """
**Sorting/Categorizing:**
- Clear categories
- 3-4 items per category
- Visual organization helpful""",
            
            QuestionType.DRAWING: """
**Drawing:**
- Clear instructions
- Space for drawing
- Specific elements to include""",
            
            QuestionType.COLORING: """
**Coloring:**
- Simple outlines
- Clear coloring instructions
- Age-appropriate details"""
        }
        
        for q_type in question_types:
            if q_type in type_guide:
                instructions += type_guide[q_type]
        
        return instructions
    
    def _build_format_instructions(self, analysis: ProductAnalysis) -> str:
        """Build formatting instructions based on analysis"""
        instructions = "\n## Formatting:\n"
        
        # Tone-based formatting
        if analysis.tone == "formal":
            instructions += "- Use formal, academic language\n"
        elif analysis.tone == "casual":
            instructions += "- Use friendly, encouraging language\n"
        else:
            instructions += "- Mix formal instructions with friendly tone\n"
        
        # Answer key format
        instructions += "\n## Answer Key Format:\n"
        if analysis.has_answer_key:
            instructions += "- Include full answer key\n"
            instructions += "- Brief explanations for complex questions\n"
        
        # Layout
        instructions += "\n## Layout:\n"
        instructions += "- Clear question numbers\n"
        instructions += "- Adequate white space\n"
        instructions += "- Professional, clean appearance\n"
        
        return instructions
    
    def build_followup_prompt(self, original_prompt: str, 
                             feedback: str) -> str:
        """
        Build a follow-up prompt for revisions
        """
        return f"""# Revision Request

Based on the original request:
---
{original_prompt}
---

Please make these adjustments:
---
{feedback}
---

Generate the updated worksheet.
"""
    
    def parse_response_format(self, response_text: str) -> dict:
        """
        Parse Gemini's response into structured data
        Returns dict with 'questions', 'answers', 'raw'
        """
        result = {
            "questions": [],
            "answers": [],
            "raw": response_text
        }
        
        # Split by question markers
        # Try different patterns
        patterns = [
            r'\*\*Question\s*(\d+)\*\*[:\s]*(.+?)(?=\*\*Question|\*\*Answer\s*Key|\Z)',
            r'(\d+)\.\s*(.+?)(?=\d+\.|\n\n|\Z)',
            r'Question\s*(\d+)[:\s]*(.+?)(?=Question|\n\n|\Z)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, response_text, re.DOTALL | re.IGNORECASE)
            if matches:
                for match in matches:
                    if len(match) >= 2:
                        q_num = match[0]
                        q_text = match[1].strip()
                        result["questions"].append({
                            "number": q_num,
                            "text": q_text
                        })
                break
        
        # Extract answers
        answer_section = re.search(r'\*\*Answer\s*Key[:\s]*\*(.+?)$',
                                   response_text, re.DOTALL | re.IGNORECASE)
        if answer_section:
            answers_text = answer_section.group(1)
            # Parse individual answers
            answer_patterns = [
                r'(\d+)[\.\)]\s*(.+)',
                r'(a|b|c|d)[\)\.]\s*(.+)',
            ]
            for pattern in answer_patterns:
                answers = re.findall(pattern, answers_text, re.IGNORECASE)
                if answers:
                    result["answers"] = [{"number": a[0], "answer": a[1]} for a in answers]
                    break
        
        return result


# Convenience function
def create_worksheet_prompt(analysis: ProductAnalysis, 
                           num_questions: int = None) -> GeminiPrompt:
    """Quick function to create worksheet prompt"""
    builder = PromptBuilder()
    return builder.build_worksheet_prompt(analysis, num_questions)


if __name__ == "__main__":
    # Test prompt building
    from backend.analyzer import ProductAnalyzer, ProductAnalysis, Difficulty, QuestionType
    
    # Create sample analysis
    sample_analysis = ProductAnalysis(
        topic="Fractions",
        subject="Math",
        grade_level="3rd Grade",
        question_types=[QuestionType.MULTIPLE_CHOICE, QuestionType.FILL_BLANK],
        difficulty=Difficulty.MEDIUM,
        estimated_questions=10,
        estimated_pages=2,
        tone="mixed",
        has_answer_key=True,
        has_examples=True,
        has_visuals=True,
        keywords=["fraction", "numerator", "denominator", "simplify", "compare"],
        topics_covered=["Fractions", "Number Sense"],
        prompt_tips=["Include visual models", "Use real-world examples"],
        pricing_suggestion=3.49,
        raw_confidence=0.85
    )
    
    # Build prompt
    builder = PromptBuilder()
    prompt = builder.build_worksheet_prompt(sample_analysis, num_questions=15)
    
    print("=== Generated Prompt ===")
    print(prompt.main_prompt[:1500] + "...")
    print("\n[Prompt length:", len(prompt.main_prompt), "characters]")
