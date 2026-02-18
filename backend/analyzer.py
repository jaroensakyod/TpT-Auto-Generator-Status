#!/usr/bin/env python3
# backend/analyzer.py - Product Pattern Analyzer (REAL IMPLEMENTATION)
# Analyzes TpT products to extract patterns for AI generation

import re
from typing import List, Dict, Tuple
from dataclasses import dataclass
from enum import Enum


class Difficulty(Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionType(Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    FILL_BLANK = "fill_blank"
    MATCHING = "matching"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    ESSAY = "essay"
    ORDERING = "ordering"
    SORTING = "sorting"
    DRAWING = "drawing"
    COLORING = "coloring"
    CUT_PASTE = "cut_paste"
    CROSSWORD = "crossword"
    WORD_SEARCH = "word_search"


@dataclass
class ProductAnalysis:
    """Structured analysis of a product"""
    # Core info
    topic: str
    subject: str
    grade_level: str
    
    # Pattern info
    question_types: List[QuestionType]
    difficulty: Difficulty
    estimated_questions: int
    estimated_pages: int
    
    # Style info
    tone: str  # formal, casual, mixed
    has_answer_key: bool
    has_examples: bool
    has_visuals: bool
    
    # Keywords for AI
    keywords: List[str]
    topics_covered: List[str]
    
    # Suggestions
    prompt_tips: List[str]
    pricing_suggestion: float
    
    # Raw analysis
    raw_confidence: float  # 0-1 how confident we are in analysis


class ProductAnalyzer:
    """
    Analyzes TpT products to understand their structure and patterns
    Used to generate similar products with AI
    """
    
    def __init__(self):
        # Common educational topics by subject
        self.math_topics = {
            "fractions": ["fraction", "numerator", "denominator", "simplify"],
            "multiplication": ["multiply", "times", "product", "array"],
            "division": ["divide", "quotient", "remainder", "share"],
            "addition": ["add", "plus", "sum", "total"],
            "subtraction": ["subtract", "minus", "difference"],
            "geometry": ["shape", "angle", "line", "polygon", "symmetry"],
            "measurement": ["length", "weight", "volume", "capacity", "metric"],
            "money": ["dollar", "cent", "coin", "change", "cost"],
            "time": ["clock", "hour", "minute", "elapsed", "schedule"],
            "place_value": ["digit", "thousands", "hundreds", "value"],
            "decimals": ["decimal", "tenths", "hundredths", "place"],
            "algebra": ["variable", "equation", "expression", "solve"],
            "patterns": ["sequence", "rule", "continue", "relationship"],
            "statistics": ["graph", "chart", "average", "mean", "median"],
            "probability": ["chance", "likely", "outcome", "random"]
        }
        
        self.reading_topics = {
            "comprehension": ["passage", "main idea", "supporting", "inference"],
            "vocabulary": ["word", "meaning", "synonym", "antonym", "context"],
            "grammar": ["verb", "noun", "adjective", "sentence", "punctuation"],
            "spelling": ["spell", "word study", "phonics"],
            "phonics": ["sound", "letter", "blend", "digraph"],
            "reading": ["story", "text", "reading", "literary"],
            "writing": ["compose", "narrative", "persuasive", "informative"],
            "fluency": ["read aloud", "speed", "accuracy"]
        }
        
        self.science_topics = {
            "life_science": ["plant", "animal", "cell", "ecosystem", "habitat"],
            "earth_science": ["rock", "mineral", "weather", "climate", "fossil"],
            "physical_science": ["matter", "energy", "force", "motion", "magnet"],
            "chemistry": ["atom", "molecule", "reaction", "element"],
            "physics": ["light", "sound", "electricity", "gravity"]
        }
    
    def analyze(self, product_data: dict) -> ProductAnalysis:
        """
        Main analysis function
        Takes product_data dict from scraper
        Returns ProductAnalysis object
        """
        # Extract basic info
        title = product_data.get("title", "")
        description = product_data.get("description", "")
        subject = product_data.get("subject", "General")
        grade = product_data.get("grade", "3rd Grade")
        tags = product_data.get("tags", [])
        
        # Combine text for analysis
        full_text = f"{title} {description} {' '.join(tags)}".lower()
        
        # Analyze components
        analysis = ProductAnalysis(
            topic=self._extract_topic(full_text, subject),
            subject=subject,
            grade_level=self._parse_grade(grade),
            question_types=self._identify_question_types(full_text, description),
            difficulty=self._estimate_difficulty(grade, full_text),
            estimated_questions=self._estimate_question_count(product_data),
            estimated_pages=product_data.get("page_count", 1),
            tone=self._analyze_tone(full_text),
            has_answer_key=self._has_answer_key(full_text, description),
            has_examples=self._has_examples(full_text),
            has_visuals=self._has_visuals(full_text, tags),
            keywords=self._extract_keywords(title, description, tags),
            topics_covered=self._extract_topics(full_text, subject),
            prompt_tips=self._generate_prompt_tips(subject, full_text),
            pricing_suggestion=self._suggest_price(product_data),
            raw_confidence=self._calculate_confidence(product_data)
        )
        
        return analysis
    
    def _extract_topic(self, text: str, subject: str) -> str:
        """Extract main topic from text"""
        # Check subject-specific topics
        topic_dict = self.math_topics.copy()
        topic_dict.update(self.reading_topics)
        topic_dict.update(self.science_topics)
        
        for topic, keywords in topic_dict.items():
            for keyword in keywords:
                if keyword in text:
                    return topic.replace("_", " ").title()
        
        # Fallback: extract from title
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text)
        if words:
            # Remove common words
            stop_words = {'that', 'this', 'with', 'from', 'have', 'were', 'they', 
                         'worksheet', 'grade', 'activity', 'unit', 'packet', 'practice'}
            words = [w for w in words if w.lower() not in stop_words]
            if words:
                return words[0].title()
        
        return "General"
    
    def _identify_question_types(self, text: str, description: str) -> List[QuestionType]:
        """Identify what types of questions this product uses"""
        types = []
        combined = (text + " " + description).lower()
        
        # Pattern matching
        patterns = {
            QuestionType.MULTIPLE_CHOICE: [
                r'multiple choice', r'mcq', r'\ba\)\s*\w', r'\bb\)\s*\w',
                r'choose the (correct|right|best)', r'select the'
            ],
            QuestionType.FILL_BLANK: [
                r'fill in', r'fill the blank', r'complete the', 
                r'填空', r'missing number', r'write the'
            ],
            QuestionType.MATCHING: [
                r'match the', r'matching', r'draw a line to',
                r'connect the', r'pair the'
            ],
            QuestionType.TRUE_FALSE: [
                r'true or false', r'true/false', r'circle (true|false)',
                r'true false'
            ],
            QuestionType.SHORT_ANSWER: [
                r'short answer', r'write your answer', r'explain why',
                r'what is', r'how does'
            ],
            QuestionType.ESSAY: [
                r'essay', r'paragraph writing', r'long writing',
                r'composition', r'narrative'
            ],
            QuestionType.ORDERING: [
                r'put in order', r'arrange the', r'ordering',
                r'sequence', r'first second third'
            ],
            QuestionType.SORTING: [
                r'sort the', r'categorize', r'group the',
                r'classify', r'sort by'
            ],
            QuestionType.DRAWING: [
                r'draw a', r'drawing', r'sketch',
                r'illustrate', r'show your'
            ],
            QuestionType.COLORING: [
                r'color the', r'colour the', r'coloring',
                r'colour in'
            ],
            QuestionType.CUT_PASTE: [
                r'cut out', r'cut and paste', r'glue the',
                r'paste the'
            ],
            QuestionType.CROSSWORD: [
                r'crossword', r'puzzle'
            ],
            QuestionType.WORD_SEARCH: [
                r'word search', r'wordsearch', r'search the'
            ]
        }
        
        for q_type, regex_list in patterns.items():
            for pattern in regex_list:
                if re.search(pattern, combined):
                    types.append(q_type)
                    break
        
        # Default to multiple choice if no type found
        if not types:
            types = [QuestionType.MULTIPLE_CHOICE, QuestionType.FILL_BLANK]
        
        return types
    
    def _parse_grade(self, grade_str: str) -> str:
        """Parse grade string to standard format"""
        grade_str = grade_str.lower()
        
        # Extract number
        num_match = re.search(r'(\d+)', grade_str)
        if num_match:
            grade_num = int(num_match.group(1))
            
            # Convert to ordinal
            if grade_num == 1:
                ordinal = "1st"
            elif grade_num == 2:
                ordinal = "2nd"
            elif grade_num == 3:
                ordinal = "3rd"
            else:
                ordinal = f"{grade_num}th"
            
            # Check for middle school
            if "middle" in grade_str or grade_num in [6, 7, 8]:
                return f"{ordinal} Grade"
            
            # Check for high school
            if "high" in grade_str or grade_num >= 9:
                return f"{ordinal} Grade"
            
            return f"{ordinal} Grade"
        
        # Handle special cases
        if "kinder" in grade_str.lower() or "pre-k" in grade_str.lower():
            return "Kindergarten"
        
        return "3rd Grade"  # Default
    
    def _estimate_difficulty(self, grade: str, text: str) -> Difficulty:
        """Estimate difficulty based on grade and content"""
        # Parse grade number
        grade_num = int(re.search(r'(\d+)', grade).group(1)) if re.search(r'(\d+)', grade) else 3
        
        # Estimate from grade
        if grade_num <= 2:
            return Difficulty.EASY
        elif grade_num <= 4:
            return Difficulty.MEDIUM
        else:
            return Difficulty.HARD
    
    def _estimate_question_count(self, product_data: dict) -> int:
        """Estimate number of questions based on page count and type"""
        pages = product_data.get("page_count", 1)
        description = product_data.get("description", "").lower()
        
        # Look for explicit number
        match = re.search(r'(\d+)\s*questions?', description)
        if match:
            return int(match.group(1))
        
        # Estimate based on pages
        # 1-2 pages = 5-10 questions
        # 3-5 pages = 10-20 questions
        # 6+ pages = 20+ questions
        
        if pages <= 2:
            return 8
        elif pages <= 5:
            return 15
        else:
            return min(pages * 4, 30)
    
    def _analyze_tone(self, text: str) -> str:
        """Analyze the writing tone of the product"""
        formal_words = ['calculate', 'determine', 'evaluate', 'identify', 
                       'explain', 'describe', 'analyze']
        casual_words = ["fun", "cool", "awesome", "amazing", "try this",
                       "have a go", "lets try"]
        
        formal_count = sum(1 for w in formal_words if w in text)
        casual_count = sum(1 for w in casual_words if w in text)
        
        if casual_count > formal_count:
            return "casual"
        elif formal_count > casual_count:
            return "formal"
        else:
            return "mixed"
    
    def _has_answer_key(self, text: str, description: str) -> bool:
        """Check if product includes answer key"""
        combined = (text + " " + description).lower()
        return any(phrase in combined for phrase in [
            'answer key', 'answer key included', 'includes answers',
            'with answer key', 'answer sheet', 'key included'
        ])
    
    def _has_examples(self, text: str) -> bool:
        """Check if product includes examples"""
        return any(phrase in text for phrase in [
            'example', 'sample', 'worked example', 'model',
            'show how', 'demonstration'
        ])
    
    def _has_visuals(self, text: str, tags: List[str]) -> bool:
        """Check if product includes visual elements"""
        visual_tags = ['clipart', 'illustration', 'visual', 'coloring',
                      'black and white', 'graphics']
        
        if any(tag.lower() in ' '.join(tags) for tag in visual_tags):
            return True
        
        return any(phrase in text for phrase in [
            'illustrated', 'with pictures', 'visual', 'clip art',
            'graphics included', 'images'
        ])
    
    def _extract_keywords(self, title: str, description: str, tags: List[str]) -> List[str]:
        """Extract relevant keywords for AI prompts"""
        # Combine all text
        text = (title + " " + description + " " + " ".join(tags)).lower()
        
        # Extract words
        words = re.findall(r'\b[a-zA-Z]{3,15}\b', text)
        
        # Remove stop words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can',
            'her', 'was', 'one', 'our', 'out', 'has', 'have', 'this', 'that',
            'with', 'from', 'they', 'will', 'would', 'there', 'their', 'what',
            'about', 'which', 'when', 'make', 'like', 'into', 'than', 'them',
            'your', 'more', 'very', 'just', 'also', 'only', 'some', 'any',
            'worksheet', 'activity', 'packet', 'unit', 'product', 'grade',
            'students', 'teacher', 'page', 'pages', 'printable', 'digital'
        }
        
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        # Return unique keywords
        return list(set(keywords))[:10]
    
    def _extract_topics(self, text: str, subject: str) -> List[str]:
        """Extract specific topics covered"""
        topics = []
        
        # Choose topic dictionary based on subject
        if subject.lower() in ['math', 'mathematics']:
            topic_dict = self.math_topics
        elif subject.lower() in ['reading', 'english', 'language arts']:
            topic_dict = self.reading_topics
        elif subject.lower() in ['science']:
            topic_dict = self.science_topics
        else:
            topic_dict = {**self.math_topics, **self.reading_topics, **self.science_topics}
        
        for topic, keywords in topic_dict.items():
            for keyword in keywords:
                if keyword in text:
                    topics.append(topic.replace("_", " ").title())
                    break
        
        return topics[:5]
    
    def _generate_prompt_tips(self, subject: str, text: str) -> List[str]:
        """Generate tips for AI prompt creation"""
        tips = []
        
        # Subject-specific tips
        if subject.lower() in ['math', 'mathematics']:
            tips.append("Include calculation steps where applicable")
            tips.append("Use clear mathematical notation")
            tips.append("Include real-world math problems")
        elif subject.lower() in ['reading', 'english']:
            tips.append("Use engaging reading passages")
            tips.append("Include vocabulary in context")
            tips.append("Focus on comprehension skills")
        elif subject.lower() in ['science']:
            tips.append("Include scientific vocabulary")
            tips.append("Use age-appropriate examples")
            tips.append("Include hypothesis and conclusion format")
        
        # General tips
        tips.append("Clear instructions for each question")
        tips.append("Appropriate spacing for student answers")
        
        return tips
    
    def _suggest_price(self, product_data: dict) -> float:
        """Suggest a price based on content"""
        pages = product_data.get("page_count", 1)
        price = product_data.get("price", "$0.00")
        
        # Extract original price
        import re
        match = re.search(r'[\d.]+', price.replace('$', ''))
        original_price = float(match.group()) if match else 3.99
        
        # Calculate based on pages
        base_price = 2.99
        base_price += pages * 0.50  # $0.50 per page
        
        # Round to nearest $0.25
        return round(base_price * 4) / 4
    
    def _calculate_confidence(self, product_data: dict) -> float:
        """Calculate confidence score for analysis"""
        score = 0.0
        
        # Check data quality
        if product_data.get("title"):
            score += 0.2
        if product_data.get("description"):
            score += 0.2
        if product_data.get("tags"):
            score += 0.2
        if product_data.get("page_count", 0) > 0:
            score += 0.2
        if product_data.get("price"):
            score += 0.2
        
        return min(score, 1.0)


# Utility function
def analyze_product(product_data: dict) -> ProductAnalysis:
    """Convenience function to analyze a product"""
    analyzer = ProductAnalyzer()
    return analyzer.analyze(product_data)


if __name__ == "__main__":
    # Test with sample data
    sample_data = {
        "title": "Fractions Worksheet for 3rd Grade",
        "subject": "Math",
        "grade": "3rd Grade",
        "price": "$3.99",
        "page_count": 3,
        "description": "A comprehensive fractions worksheet with multiple choice and fill-in-the-blank questions. Includes answer key and worked examples. Perfect for practicing fraction operations.",
        "tags": ["fractions", "math", "3rd grade", "worksheet", "printable"]
    }
    
    analysis = analyze_product(sample_data)
    
    print("\n=== Product Analysis ===")
    print(f"Topic: {analysis.topic}")
    print(f"Subject: {analysis.subject}")
    print(f"Grade: {analysis.grade_level}")
    print(f"Difficulty: {analysis.difficulty.value}")
    print(f"Question Types: {[qt.value for qt in analysis.question_types]}")
    print(f"Estimated Questions: {analysis.estimated_questions}")
    print(f"Tone: {analysis.tone}")
    print(f"Has Answer Key: {analysis.has_answer_key}")
    print(f"Has Examples: {analysis.has_examples}")
    print(f"Keywords: {analysis.keywords}")
    print(f"Topics Covered: {analysis.topics_covered}")
    print(f"Prompt Tips: {analysis.prompt_tips}")
    print(f"Suggested Price: ${analysis.pricing_suggestion:.2f}")
    print(f"Confidence: {analysis.raw_confidence:.2%}")
