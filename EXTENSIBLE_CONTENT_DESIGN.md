# Extensible Content Design - Question Types & Assessment System

**Date:** October 30, 2025  
**Focus:** Flexible, extensible design for various content and question types

---

## 🎯 Design Principles

### Core Extensibility Requirements

1. **Separation of Questions and Answers** - For interactive learning and assessment
2. **Multiple Question Types** - MCQ, short answer, long answer, fill-in-blanks, etc.
3. **Rich Metadata** - Hints, explanations, difficulty, marking schemes
4. **Composability** - Build exam papers from question banks
5. **Progressive Disclosure** - Show questions first, reveal answers on demand
6. **Future-Proof** - Easy to add new question types without schema changes

---

## 🏗️ Enhanced Data Model

### Revised Database Schema

```sql
-- ============================================================================
-- CONTENT ITEMS - Base table for all content types
-- ============================================================================
CREATE TABLE content_items (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Relationships
    topic_id UUID NOT NULL, -- References syllabus.topics (no FK for microservice independence)
    
    -- Content Classification
    content_category VARCHAR(50) NOT NULL CHECK (
        content_category IN (
            'learning',      -- Notes, descriptions, references
            'assessment',    -- Questions, problems, exercises
            'reference',     -- Flashcards, quick refs, formula sheets
            'composite'      -- Exam papers, worksheets (collection of items)
        )
    ),
    content_type VARCHAR(50) NOT NULL,  -- Extensible, not constrained
    
    -- Metadata
    title VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Content Structure (for non-assessment content)
    content_blocks JSONB,  -- ContentRenderer format (for notes, descriptions)
    
    -- Assessment-specific (null for non-assessment content)
    question_data JSONB,   -- Question content (separate from answer)
    answer_data JSONB,     -- Answer content (separate for security)
    
    -- Common metadata
    difficulty_level VARCHAR(20) CHECK (
        difficulty_level IN ('beginner', 'intermediate', 'advanced', 'expert')
    ),
    estimated_time INTEGER, -- in minutes
    
    -- LLM generation metadata
    model_used VARCHAR(50),
    prompt_version VARCHAR(20),
    generation_tokens INTEGER,
    generation_cost DECIMAL(10, 6),
    
    -- Quality & review
    quality_score DECIMAL(3, 2),
    reviewed BOOLEAN DEFAULT FALSE,
    reviewed_by VARCHAR(100),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    
    -- Status & lifecycle
    status VARCHAR(20) DEFAULT 'draft' CHECK (
        status IN ('draft', 'review', 'published', 'archived')
    ),
    is_active BOOLEAN DEFAULT TRUE,
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(100),
    
    -- Extensibility - store any additional metadata
    meta_data JSONB DEFAULT '{}'::jsonb,
    
    -- Tags for organization
    tags TEXT[] DEFAULT ARRAY[]::TEXT[]
);

CREATE INDEX idx_content_items_topic_id ON content_items(topic_id) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_category ON content_items(content_category) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_type ON content_items(content_type) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_status ON content_items(status) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_tags ON content_items USING GIN(tags);
CREATE INDEX idx_question_data ON content_items USING GIN(question_data) WHERE question_data IS NOT NULL;


-- ============================================================================
-- QUESTION TYPE DEFINITIONS - Registry of supported question types
-- ============================================================================
CREATE TABLE question_type_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Type identification
    type_code VARCHAR(50) UNIQUE NOT NULL,  -- e.g., 'mcq_single', 'mcq_multiple', 'short_answer'
    display_name VARCHAR(100) NOT NULL,
    description TEXT,
    
    -- Schema definition (JSON Schema for validation)
    question_schema JSONB NOT NULL,  -- Defines structure of question_data
    answer_schema JSONB NOT NULL,    -- Defines structure of answer_data
    
    -- UI rendering hints
    ui_component VARCHAR(100),  -- Frontend component to use
    requires_evaluation BOOLEAN DEFAULT FALSE,  -- True for subjective questions
    auto_gradable BOOLEAN DEFAULT TRUE,  -- False for essays, long answers
    
    -- Scoring
    default_marks DECIMAL(5, 2) DEFAULT 1.0,
    partial_credit_allowed BOOLEAN DEFAULT FALSE,
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Examples and documentation
    example_question JSONB,
    example_answer JSONB,
    usage_notes TEXT
);

-- Pre-populate with common question types
INSERT INTO question_type_definitions (type_code, display_name, description, question_schema, answer_schema, auto_gradable, partial_credit_allowed) VALUES
-- Multiple Choice - Single Answer
('mcq_single', 'Multiple Choice (Single Answer)', 'Choose one correct answer from options', 
'{"type": "object", "required": ["question", "options"], "properties": {"question": {"type": "object"}, "options": {"type": "array"}, "shuffle_options": {"type": "boolean"}}}',
'{"type": "object", "required": ["correct_option"], "properties": {"correct_option": {"type": "integer"}, "explanation": {"type": "object"}}}',
true, false),

-- Multiple Choice - Multiple Answers
('mcq_multiple', 'Multiple Choice (Multiple Answers)', 'Select all correct answers', 
'{"type": "object", "required": ["question", "options"]}',
'{"type": "object", "required": ["correct_options"], "properties": {"correct_options": {"type": "array"}, "explanation": {"type": "object"}}}',
true, true),

-- Short Answer
('short_answer', 'Short Answer', 'Brief answer (few words to a sentence)', 
'{"type": "object", "required": ["question"]}',
'{"type": "object", "required": ["accepted_answers"], "properties": {"accepted_answers": {"type": "array"}, "explanation": {"type": "object"}}}',
true, false),

-- Long Answer
('long_answer', 'Long Answer', 'Detailed explanation or essay', 
'{"type": "object", "required": ["question"]}',
'{"type": "object", "required": ["model_answer"], "properties": {"model_answer": {"type": "object"}, "marking_rubric": {"type": "object"}}}',
false, true),

-- Fill in the Blanks
('fill_blanks', 'Fill in the Blanks', 'Complete the sentence with missing words', 
'{"type": "object", "required": ["template", "blanks"]}',
'{"type": "object", "required": ["answers"], "properties": {"answers": {"type": "array"}}}',
true, false),

-- True/False
('true_false', 'True or False', 'Determine if statement is true or false', 
'{"type": "object", "required": ["statement"]}',
'{"type": "object", "required": ["correct_answer"], "properties": {"correct_answer": {"type": "boolean"}, "explanation": {"type": "object"}}}',
true, false),

-- Matching
('matching', 'Matching', 'Match items from two lists', 
'{"type": "object", "required": ["left_items", "right_items"]}',
'{"type": "object", "required": ["correct_pairs"]}',
true, true),

-- Numerical Answer
('numerical', 'Numerical Answer', 'Answer with a number or range', 
'{"type": "object", "required": ["question"]}',
'{"type": "object", "required": ["correct_value"], "properties": {"correct_value": {"type": "number"}, "tolerance": {"type": "number"}, "unit": {"type": "string"}}}',
true, false),

-- Problem Solving
('problem_solving', 'Problem Solving', 'Multi-step mathematical or logical problem', 
'{"type": "object", "required": ["question"]}',
'{"type": "object", "required": ["solution_steps"], "properties": {"solution_steps": {"type": "array"}, "final_answer": {"type": "object"}}}',
false, true);


-- ============================================================================
-- COMPOSITE CONTENT - Exam papers, worksheets, question sets
-- ============================================================================
CREATE TABLE composite_content (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Identification
    title VARCHAR(255) NOT NULL,
    description TEXT,
    composite_type VARCHAR(50) NOT NULL CHECK (
        composite_type IN ('exam_paper', 'worksheet', 'quiz', 'practice_set', 'assignment')
    ),
    
    -- Context
    topic_ids UUID[] DEFAULT ARRAY[]::UUID[],  -- Can span multiple topics
    
    -- Structure - ordered list of content items
    item_ids UUID[] NOT NULL,  -- References content_items.id
    
    -- Configuration
    total_marks DECIMAL(6, 2),
    duration_minutes INTEGER,
    passing_marks DECIMAL(6, 2),
    
    -- Instructions
    instructions JSONB,  -- ContentRenderer format
    
    -- Settings
    shuffle_questions BOOLEAN DEFAULT FALSE,
    show_marks BOOLEAN DEFAULT TRUE,
    allow_review BOOLEAN DEFAULT TRUE,
    
    -- Difficulty distribution (optional analytics)
    difficulty_distribution JSONB,  -- {"beginner": 30, "intermediate": 50, "advanced": 20}
    
    -- Status
    status VARCHAR(20) DEFAULT 'draft',
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(100),
    
    -- Metadata
    meta_data JSONB DEFAULT '{}'::jsonb,
    tags TEXT[] DEFAULT ARRAY[]::TEXT[]
);

CREATE INDEX idx_composite_content_type ON composite_content(composite_type);
CREATE INDEX idx_composite_content_topics ON composite_content USING GIN(topic_ids);


-- ============================================================================
-- STUDENT RESPONSES - Track student answers (future use)
-- ============================================================================
CREATE TABLE student_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Identity
    student_id VARCHAR(100) NOT NULL,  -- User ID from auth system
    content_item_id UUID NOT NULL REFERENCES content_items(id),
    composite_id UUID REFERENCES composite_content(id),  -- If part of exam/quiz
    
    -- Response data
    response_data JSONB NOT NULL,  -- Student's answer in same format as answer_data
    
    -- Evaluation
    is_correct BOOLEAN,
    marks_obtained DECIMAL(5, 2),
    marks_possible DECIMAL(5, 2),
    
    -- Auto vs manual grading
    auto_graded BOOLEAN DEFAULT FALSE,
    manually_graded BOOLEAN DEFAULT FALSE,
    graded_by VARCHAR(100),
    graded_at TIMESTAMP WITH TIME ZONE,
    
    -- Feedback
    feedback JSONB,  -- ContentRenderer format
    
    -- Attempt tracking
    attempt_number INTEGER DEFAULT 1,
    time_taken_seconds INTEGER,
    
    -- Timestamps
    started_at TIMESTAMP WITH TIME ZONE,
    submitted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Metadata
    meta_data JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_student_responses_student ON student_responses(student_id);
CREATE INDEX idx_student_responses_content ON student_responses(content_item_id);
CREATE INDEX idx_student_responses_composite ON student_responses(composite_id);
```

---

## 📋 Question Type Specifications

### 1. Multiple Choice - Single Answer (MCQ)

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "What is the solution to $2x + 4 = 10$?"
  },
  "options": [
    {"id": 1, "content": "$x = 2$"},
    {"id": 2, "content": "$x = 3$"},
    {"id": 3, "content": "$x = 4$"},
    {"id": 4, "content": "$x = 5$"}
  ],
  "shuffle_options": true,
  "hints": [
    {"level": 1, "content": "Start by isolating the term with x"},
    {"level": 2, "content": "Subtract 4 from both sides first"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "correct_option": 2,
  "explanation": {
    "type": "steps",
    "steps": [
      {"content": "Subtract 4 from both sides: $2x = 6$"},
      {"content": "Divide both sides by 2: $x = 3$"}
    ]
  },
  "marks": 1.0,
  "common_mistakes": [
    {"option": 1, "explanation": "This results from forgetting to divide by 2"},
    {"option": 4, "explanation": "This results from adding instead of subtracting"}
  ]
}
```

**UI Rendering:**
- Shows question and options only
- Shuffle options if configured
- Reveal hints progressively
- Show explanation after answer submission

---

### 2. Multiple Choice - Multiple Answers

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "Which of the following are prime numbers? (Select all that apply)"
  },
  "options": [
    {"id": 1, "content": "2"},
    {"id": 2, "content": "4"},
    {"id": 3, "content": "7"},
    {"id": 4, "content": "9"},
    {"id": 5, "content": "11"}
  ],
  "min_selections": 1,
  "max_selections": null,
  "hints": [
    {"level": 1, "content": "Prime numbers are only divisible by 1 and themselves"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "correct_options": [1, 3, 5],
  "partial_credit_scheme": {
    "type": "all_or_nothing",  // or "proportional"
    "full_marks": 2.0,
    "per_correct": 0.5,
    "per_incorrect": -0.25
  },
  "explanation": {
    "type": "option_wise",
    "explanations": {
      "1": "2 is the only even prime number",
      "2": "4 = 2 × 2, so it's composite",
      "3": "7 is only divisible by 1 and 7",
      "4": "9 = 3 × 3, so it's composite",
      "5": "11 is only divisible by 1 and 11"
    }
  }
}
```

---

### 3. Short Answer

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "What is the capital of France?"
  },
  "answer_format": "text",  // text, number, equation
  "case_sensitive": false,
  "max_words": 5,
  "hints": [
    {"level": 1, "content": "It's known as the 'City of Light'"},
    {"level": 2, "content": "The Eiffel Tower is located here"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "accepted_answers": [
    "Paris",
    "paris",
    "PARIS"
  ],
  "marks": 1.0,
  "explanation": {
    "type": "paragraph",
    "content": "Paris is the capital and largest city of France. It has been a major center of culture, art, and politics for centuries."
  },
  "similar_answers": {
    "Lyon": "Lyon is France's third-largest city, not the capital",
    "Marseille": "Marseille is a major port city, but not the capital"
  }
}
```

---

### 4. Long Answer / Essay

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "Explain the process of photosynthesis and its importance to life on Earth."
  },
  "min_words": 200,
  "max_words": 500,
  "sub_questions": [
    "Describe the light-dependent reactions",
    "Describe the light-independent reactions (Calvin cycle)",
    "Explain the ecological significance"
  ],
  "hints": [
    {"level": 1, "content": "Consider both light and dark reactions"},
    {"level": 2, "content": "Think about oxygen production and carbon dioxide consumption"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "model_answer": {
    "type": "structured",
    "sections": [
      {
        "heading": "Light-Dependent Reactions",
        "content": "...",
        "key_points": [
          "Occurs in thylakoid membranes",
          "Produces ATP and NADPH",
          "Releases oxygen"
        ]
      },
      {
        "heading": "Calvin Cycle",
        "content": "...",
        "key_points": [
          "Occurs in stroma",
          "Fixes CO2",
          "Produces glucose"
        ]
      }
    ]
  },
  "marking_rubric": {
    "total_marks": 10,
    "criteria": [
      {
        "criterion": "Accuracy of scientific concepts",
        "marks": 4,
        "descriptors": {
          "excellent": "All concepts accurate and clearly explained",
          "good": "Most concepts accurate with minor errors",
          "satisfactory": "Basic understanding with some inaccuracies",
          "needs_improvement": "Significant misconceptions present"
        }
      },
      {
        "criterion": "Completeness",
        "marks": 3,
        "descriptors": {
          "excellent": "All aspects covered comprehensively",
          "good": "Most aspects covered adequately",
          "satisfactory": "Key aspects covered but lacks detail",
          "needs_improvement": "Missing major components"
        }
      },
      {
        "criterion": "Organization and clarity",
        "marks": 3,
        "descriptors": {
          "excellent": "Well-organized, clear, and coherent",
          "good": "Generally organized with clear explanations",
          "satisfactory": "Basic organization, some clarity issues",
          "needs_improvement": "Poorly organized or unclear"
        }
      }
    ]
  },
  "key_concepts_required": [
    "chlorophyll",
    "ATP",
    "NADPH",
    "glucose",
    "oxygen",
    "carbon dioxide"
  ]
}
```

---

### 5. Fill in the Blanks

**Question Data Structure:**
```json
{
  "template": {
    "type": "mixed",
    "content": "The process of __1__ converts light energy into __2__ energy, producing __3__ as a byproduct."
  },
  "blanks": [
    {
      "id": 1,
      "placeholder": "process name",
      "size": "medium"
    },
    {
      "id": 2,
      "placeholder": "type of energy",
      "size": "medium"
    },
    {
      "id": 3,
      "placeholder": "gas",
      "size": "small"
    }
  ],
  "show_word_bank": true,
  "word_bank": ["oxygen", "photosynthesis", "chemical", "carbon dioxide", "nitrogen", "respiration"],
  "hints": [
    {"level": 1, "content": "This process occurs in green plants"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "answers": [
    {
      "blank_id": 1,
      "accepted_values": ["photosynthesis"],
      "case_sensitive": false
    },
    {
      "blank_id": 2,
      "accepted_values": ["chemical"],
      "case_sensitive": false
    },
    {
      "blank_id": 3,
      "accepted_values": ["oxygen", "O2"],
      "case_sensitive": false
    }
  ],
  "marks_per_blank": 0.5,
  "total_marks": 1.5,
  "explanation": {
    "type": "paragraph",
    "content": "Photosynthesis converts light energy into chemical energy stored in glucose, releasing oxygen as a byproduct."
  }
}
```

---

### 6. Matching

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "Match the scientists with their discoveries:"
  },
  "left_items": [
    {"id": "L1", "content": "Isaac Newton"},
    {"id": "L2", "content": "Albert Einstein"},
    {"id": "L3", "content": "Marie Curie"},
    {"id": "L4", "content": "Charles Darwin"}
  ],
  "right_items": [
    {"id": "R1", "content": "Theory of Relativity"},
    {"id": "R2", "content": "Laws of Motion"},
    {"id": "R3", "content": "Radioactivity"},
    {"id": "R4", "content": "Theory of Evolution"}
  ],
  "shuffle_left": true,
  "shuffle_right": true,
  "hints": [
    {"level": 1, "content": "Think about the time period each scientist lived in"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "correct_pairs": [
    {"left": "L1", "right": "R2"},
    {"left": "L2", "right": "R1"},
    {"left": "L3", "right": "R3"},
    {"left": "L4", "right": "R4"}
  ],
  "marks_per_pair": 0.5,
  "total_marks": 2.0,
  "allow_partial_credit": true,
  "explanations": {
    "L1-R2": "Newton formulated the three laws of motion in 1687",
    "L2-R1": "Einstein published the theory of relativity in 1905",
    "L3-R3": "Marie Curie discovered radioactivity and won two Nobel Prizes",
    "L4-R4": "Darwin proposed the theory of evolution in 'On the Origin of Species'"
  }
}
```

---

### 7. Numerical Answer

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "Calculate the area of a circle with radius 5 cm. (Use $\\pi = 3.14$)"
  },
  "requires_unit": true,
  "unit_options": ["cm²", "m²", "mm²"],
  "show_calculator": true,
  "decimal_places": 2,
  "hints": [
    {"level": 1, "content": "The formula for area of a circle is $A = \\pi r^2$"},
    {"level": 2, "content": "Substitute r = 5 into the formula"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "correct_value": 78.5,
  "tolerance": 0.1,
  "unit": "cm²",
  "alternative_units": {
    "m²": {"value": 0.00785, "tolerance": 0.00001},
    "mm²": {"value": 7850, "tolerance": 10}
  },
  "marks": 2.0,
  "partial_credit": {
    "correct_method_wrong_answer": 1.0,
    "calculation_error": 1.5
  },
  "solution_steps": [
    {"content": "Formula: $A = \\pi r^2$"},
    {"content": "Substitute: $A = 3.14 \\times 5^2$"},
    {"content": "Calculate: $A = 3.14 \\times 25$"},
    {"content": "Result: $A = 78.5$ cm²"}
  ]
}
```

---

### 8. Problem Solving (Multi-step)

**Question Data Structure:**
```json
{
  "question": {
    "type": "mixed",
    "content": "A train travels 120 km at 60 km/h, then 180 km at 90 km/h. Find the average speed for the entire journey."
  },
  "show_work_required": true,
  "steps_expected": ["Calculate time for first part", "Calculate time for second part", "Calculate total time and distance", "Calculate average speed"],
  "formulas_allowed": true,
  "hints": [
    {"level": 1, "content": "Average speed = Total distance / Total time"},
    {"level": 2, "content": "First, find the time taken for each part of the journey"},
    {"level": 3, "content": "Time = Distance / Speed"}
  ]
}
```

**Answer Data Structure:**
```json
{
  "solution_steps": [
    {
      "step_number": 1,
      "description": "Calculate time for first part of journey",
      "formula": "$t_1 = \\frac{d_1}{v_1}$",
      "calculation": "$t_1 = \\frac{120}{60} = 2$ hours",
      "marks": 1.0
    },
    {
      "step_number": 2,
      "description": "Calculate time for second part of journey",
      "formula": "$t_2 = \\frac{d_2}{v_2}$",
      "calculation": "$t_2 = \\frac{180}{90} = 2$ hours",
      "marks": 1.0
    },
    {
      "step_number": 3,
      "description": "Calculate total distance and time",
      "calculation": "Total distance = 120 + 180 = 300 km\nTotal time = 2 + 2 = 4 hours",
      "marks": 1.0
    },
    {
      "step_number": 4,
      "description": "Calculate average speed",
      "formula": "$v_{avg} = \\frac{d_{total}}{t_{total}}$",
      "calculation": "$v_{avg} = \\frac{300}{4} = 75$ km/h",
      "marks": 2.0
    }
  ],
  "final_answer": {
    "value": 75,
    "unit": "km/h"
  },
  "total_marks": 5.0,
  "partial_credit_rules": [
    {"condition": "Correct method, calculation error", "marks": 4.0},
    {"condition": "Correct first two steps only", "marks": 2.0},
    {"condition": "Incorrect method", "marks": 0.0}
  ]
}
```

---

## 🎨 ContentRenderer Format Integration

### Question Display (Progressive Disclosure)

```json
{
  "content_id": "question-uuid-123",
  "content_type": "mcq_single",
  "display_mode": "question_only",  // or "with_answer", "with_explanation"
  "content_blocks": [
    {
      "type": "heading",
      "level": 3,
      "content": "Question 1"
    },
    {
      "type": "mixed",
      "content": "What is the solution to $2x + 4 = 10$?"
    },
    {
      "type": "options",
      "options": [
        {"id": 1, "content": "$x = 2$"},
        {"id": 2, "content": "$x = 3$"},
        {"id": 3, "content": "$x = 4$"},
        {"id": 4, "content": "$x = 5$"}
      ],
      "allow_multiple": false,
      "shuffle": true
    },
    {
      "type": "hints",
      "hints": [
        {"level": 1, "content": "Start by isolating the term with x", "revealed": false},
        {"level": 2, "content": "Subtract 4 from both sides first", "revealed": false}
      ]
    }
  ]
}
```

### Answer Display (After Submission)

```json
{
  "content_id": "question-uuid-123",
  "display_mode": "with_answer",
  "student_response": {"selected_option": 2},
  "is_correct": true,
  "marks_obtained": 1.0,
  "marks_possible": 1.0,
  "content_blocks": [
    {
      "type": "heading",
      "level": 3,
      "content": "Question 1"
    },
    {
      "type": "mixed",
      "content": "What is the solution to $2x + 4 = 10$?"
    },
    {
      "type": "options",
      "options": [
        {"id": 1, "content": "$x = 2$"},
        {"id": 2, "content": "$x = 3$", "is_correct": true, "selected": true},
        {"id": 3, "content": "$x = 4$"},
        {"id": 4, "content": "$x = 5$"}
      ],
      "show_correct": true
    },
    {
      "type": "result_badge",
      "status": "correct",
      "message": "Great job! You got it right."
    },
    {
      "type": "heading",
      "level": 4,
      "content": "Explanation"
    },
    {
      "type": "list",
      "ordered": true,
      "items": [
        "Subtract 4 from both sides: $2x = 6$",
        "Divide both sides by 2: $x = 3$"
      ]
    }
  ]
}
```

---

## 🔧 API Endpoints

### Content Generation API

```typescript
// Generate a single question
POST /api/v1/content/generate/question
{
  // Topic identification (same as before)
  "topic_id": "uuid",
  // OR
  "grade": "Grade 10",
  "subject": "Mathematics",
  "chapter": "Algebra",
  "topic": "Linear Equations",
  
  // Question specification
  "question_type": "mcq_single",  // Matches question_type_definitions.type_code
  "difficulty_level": "intermediate",
  "count": 5,  // Generate 5 questions
  
  // Optional customization
  "include_hints": true,
  "include_explanation": true,
  "marks_per_question": 1.0
}

Response:
{
  "content_items": [
    {
      "id": "content-uuid-1",
      "content_type": "mcq_single",
      "question_data": {...},  // Without answer
      "meta_data": {
        "marks": 1.0,
        "estimated_time": 2
      }
    },
    // ... more questions
  ],
  "generation_summary": {
    "total_generated": 5,
    "total_cost": 0.024,
    "avg_quality_score": 0.89
  }
}


// Get question (without answer)
GET /api/v1/content/{content_id}?include_answer=false

Response:
{
  "id": "content-uuid-1",
  "topic_id": "topic-uuid",
  "content_type": "mcq_single",
  "title": "Linear Equations - Question 1",
  "question_data": {
    "question": {...},
    "options": [...],
    "hints": [...]
  },
  // answer_data NOT included
  "difficulty_level": "intermediate",
  "marks": 1.0,
  "estimated_time": 2
}


// Get question WITH answer (for teachers/review)
GET /api/v1/content/{content_id}?include_answer=true

Response:
{
  "id": "content-uuid-1",
  "question_data": {...},
  "answer_data": {  // Now included
    "correct_option": 2,
    "explanation": {...},
    "marks": 1.0
  }
}


// Submit answer and get evaluation
POST /api/v1/content/{content_id}/submit
{
  "student_id": "student-123",
  "response_data": {
    "selected_option": 2
  }
}

Response:
{
  "response_id": "response-uuid",
  "is_correct": true,
  "marks_obtained": 1.0,
  "marks_possible": 1.0,
  "feedback": {
    "type": "correct",
    "message": "Excellent! Your answer is correct."
  },
  "explanation": {  // Now shown after submission
    "steps": [...]
  }
}
```

### Composite Content API (Exam Papers)

```typescript
// Create an exam paper
POST /api/v1/composite/create
{
  "title": "Grade 10 Algebra - Mid-term Exam",
  "composite_type": "exam_paper",
  "topic_ids": ["topic-uuid-1", "topic-uuid-2"],
  
  // Automatic question selection
  "auto_select": {
    "total_questions": 20,
    "marks_distribution": {
      "mcq_single": {"count": 10, "marks_each": 1},
      "short_answer": {"count": 5, "marks_each": 2},
      "problem_solving": {"count": 3, "marks_each": 5}
    },
    "difficulty_distribution": {
      "beginner": 30,      // 30% easy
      "intermediate": 50,  // 50% medium
      "advanced": 20       // 20% hard
    }
  },
  
  // Or manual selection
  "item_ids": ["content-uuid-1", "content-uuid-2", ...],
  
  "duration_minutes": 90,
  "total_marks": 50,
  "passing_marks": 25,
  "instructions": {...}  // ContentRenderer format
}

Response:
{
  "composite_id": "exam-uuid",
  "title": "Grade 10 Algebra - Mid-term Exam",
  "total_questions": 20,
  "total_marks": 50,
  "duration_minutes": 90,
  "sections": [
    {
      "section_name": "Multiple Choice",
      "questions": 10,
      "marks": 10
    },
    {
      "section_name": "Short Answer",
      "questions": 5,
      "marks": 10
    },
    {
      "section_name": "Problem Solving",
      "questions": 3,
      "marks": 15
    }
  ]
}


// Get exam paper (student view - no answers)
GET /api/v1/composite/{composite_id}?mode=student

Response:
{
  "composite_id": "exam-uuid",
  "title": "Grade 10 Algebra - Mid-term Exam",
  "instructions": {...},
  "duration_minutes": 90,
  "total_marks": 50,
  "questions": [
    {
      "question_number": 1,
      "content_id": "content-uuid-1",
      "question_data": {...},  // No answer_data
      "marks": 1
    },
    // ... more questions
  ]
}


// Get exam paper (teacher view - with answers)
GET /api/v1/composite/{composite_id}?mode=teacher

Response:
{
  // Same as above but includes answer_data for each question
  "questions": [
    {
      "question_number": 1,
      "content_id": "content-uuid-1",
      "question_data": {...},
      "answer_data": {...},  // Included for teachers
      "marks": 1
    }
  ]
}


// Submit complete exam
POST /api/v1/composite/{composite_id}/submit
{
  "student_id": "student-123",
  "responses": [
    {
      "content_id": "content-uuid-1",
      "response_data": {"selected_option": 2}
    },
    {
      "content_id": "content-uuid-2",
      "response_data": {"answer_text": "Paris"}
    }
    // ... all responses
  ],
  "time_taken_seconds": 4800
}

Response:
{
  "submission_id": "submission-uuid",
  "total_marks_obtained": 42,
  "total_marks_possible": 50,
  "percentage": 84,
  "grade": "A",
  "auto_graded_count": 15,
  "requires_manual_grading": 5,
  "time_taken": "1h 20m",
  "submitted_at": "2025-10-30T14:30:00Z"
}
```

---

## 🚀 Implementation Phases

### Phase 1: Foundation (Weeks 1-2)
- ✅ Set up database schema with content_items and question_type_definitions
- ✅ Create base API for content generation
- ✅ Implement 2-3 basic question types (MCQ single, short answer, true/false)
- ✅ Implement question/answer separation in API responses
- ✅ Basic ContentRenderer integration

### Phase 2: Question Types (Weeks 3-4)
- ✅ Implement remaining question types
- ✅ Build LLM prompts for each question type
- ✅ Add validation for question/answer schemas
- ✅ Implement hints and progressive disclosure
- ✅ Add quality scoring for generated questions

### Phase 3: Assessment Features (Weeks 5-6)
- ✅ Student response submission and tracking
- ✅ Auto-grading for objective questions
- ✅ Marking rubrics for subjective questions
- ✅ Feedback generation
- ✅ Partial credit calculation

### Phase 4: Composite Content (Weeks 7-8)
- ✅ Exam paper creation
- ✅ Question bank management
- ✅ Automatic question selection with distribution
- ✅ Exam submission and evaluation
- ✅ Results and analytics

### Phase 5: Advanced Features (Weeks 9-10)
- ✅ Add new question types easily (extensibility testing)
- ✅ Question difficulty calibration
- ✅ Performance analytics
- ✅ Question recommendations
- ✅ Adaptive testing

---

## 🎯 Adding New Question Types (Extensibility Guide)

### Step 1: Define Question Type

```sql
INSERT INTO question_type_definitions (
  type_code,
  display_name,
  description,
  question_schema,
  answer_schema,
  auto_gradable,
  partial_credit_allowed
) VALUES (
  'drag_drop',  -- New type
  'Drag and Drop',
  'Drag items to correct positions',
  '{"type": "object", "required": ["items", "zones"]}',
  '{"type": "object", "required": ["correct_placements"]}',
  true,
  true
);
```

### Step 2: Create LLM Prompt Template

```python
# app/prompts/drag_drop.py

DRAG_DROP_PROMPT = """
Generate a drag-and-drop question for the topic: {topic_name}

Topic Description: {topic_description}
Difficulty: {difficulty_level}

Generate a question where students drag items to correct zones/categories.

Return JSON with this structure:
{{
  "question": {{
    "type": "mixed",
    "content": "Main question text"
  }},
  "items": [
    {{"id": 1, "content": "Item 1", "type": "draggable"}},
    {{"id": 2, "content": "Item 2", "type": "draggable"}}
  ],
  "zones": [
    {{"id": "A", "label": "Zone A"}},
    {{"id": "B", "label": "Zone B"}}
  ],
  "hints": [...]
}}

Answer structure:
{{
  "correct_placements": {{
    "1": "A",  // Item 1 goes to Zone A
    "2": "B"   // Item 2 goes to Zone B
  }},
  "marks": 2.0,
  "partial_credit_per_correct": 0.5
}}
"""
```

### Step 3: Add Frontend Component

```typescript
// Frontend: DragDropQuestion.tsx

interface DragDropQuestionProps {
  questionData: {
    question: ContentBlock;
    items: DraggableItem[];
    zones: DropZone[];
    hints?: Hint[];
  };
  onSubmit: (response: DragDropResponse) => void;
}

export const DragDropQuestion: React.FC<DragDropQuestionProps> = ({
  questionData,
  onSubmit
}) => {
  // Implement drag-and-drop UI
  // Use react-dnd or similar library
  
  return (
    <div className="drag-drop-question">
      <ContentRenderer blocks={[questionData.question]} />
      
      <div className="draggable-items">
        {questionData.items.map(item => (
          <DraggableItem key={item.id} item={item} />
        ))}
      </div>
      
      <div className="drop-zones">
        {questionData.zones.map(zone => (
          <DropZone key={zone.id} zone={zone} />
        ))}
      </div>
      
      <HintPanel hints={questionData.hints} />
      <Button onClick={handleSubmit}>Submit</Button>
    </div>
  );
};
```

### Step 4: Add Grading Logic

```python
# app/services/grading/drag_drop_grader.py

class DragDropGrader:
    def grade(
        self, 
        answer_data: Dict,
        response_data: Dict
    ) -> GradingResult:
        correct_placements = answer_data["correct_placements"]
        student_placements = response_data["placements"]
        
        correct_count = 0
        total_items = len(correct_placements)
        
        for item_id, correct_zone in correct_placements.items():
            if student_placements.get(item_id) == correct_zone:
                correct_count += 1
        
        if answer_data.get("partial_credit_allowed"):
            marks_per_item = answer_data["partial_credit_per_correct"]
            marks_obtained = correct_count * marks_per_item
        else:
            # All or nothing
            marks_obtained = answer_data["marks"] if correct_count == total_items else 0
        
        return GradingResult(
            is_correct=(correct_count == total_items),
            marks_obtained=marks_obtained,
            marks_possible=answer_data["marks"],
            feedback=self._generate_feedback(correct_count, total_items)
        )
```

**That's it!** The new question type is now fully integrated.

---

## 💡 Key Design Benefits

### 1. **Separation of Concerns**
- ✅ Questions and answers stored separately
- ✅ API controls what data is exposed (student vs teacher view)
- ✅ Prevents answer leakage in student interfaces

### 2. **Extensibility**
- ✅ Add new question types without schema changes
- ✅ Just add row to `question_type_definitions`
- ✅ Implement grading logic for new type
- ✅ Create frontend component

### 3. **Flexibility**
- ✅ Each question type has custom structure
- ✅ JSONB allows different formats per type
- ✅ Schema validation ensures data integrity
- ✅ Easy to add new fields to existing types

### 4. **Composability**
- ✅ Build exam papers from question banks
- ✅ Automatic question selection by criteria
- ✅ Flexible marking schemes
- ✅ Reuse questions across multiple exams

### 5. **Rich Metadata**
- ✅ Hints for progressive learning
- ✅ Explanations for understanding
- ✅ Marking rubrics for consistency
- ✅ Common mistakes for better feedback

### 6. **Assessment Support**
- ✅ Track student responses
- ✅ Auto-grade objective questions
- ✅ Support manual grading for subjective
- ✅ Partial credit where appropriate
- ✅ Detailed feedback and analytics

---

## 🔒 Security Considerations

### Answer Protection

```python
# app/api/v1/endpoints/content.py

@router.get("/content/{content_id}")
async def get_content(
    content_id: UUID,
    include_answer: bool = False,
    current_user: User = Depends(get_current_user)
):
    """
    Get content item
    
    include_answer only allowed for:
    - Teachers/admins
    - After student has submitted response
    """
    content = await content_service.get_by_id(content_id)
    
    if include_answer:
        # Check permissions
        if not current_user.is_teacher and not await has_submitted(current_user.id, content_id):
            raise HTTPException(
                status_code=403,
                detail="Cannot access answers before submission"
            )
        
        return ContentWithAnswer(**content.dict())
    
    # Return question only
    return ContentQuestionOnly(
        id=content.id,
        question_data=content.question_data,
        # answer_data deliberately excluded
        marks=content.marks,
        difficulty_level=content.difficulty_level
    )
```

---

## 📚 Summary

This design provides:

1. **✅ Flexible question types** - Easy to add MCQ, short answer, long answer, etc.
2. **✅ Separated questions/answers** - Secure API design for student/teacher views
3. **✅ Rich metadata** - Hints, explanations, rubrics, common mistakes
4. **✅ Composable assessments** - Build exams from question banks
5. **✅ Extensible architecture** - Add new types without breaking changes
6. **✅ Full assessment lifecycle** - Generation → Display → Submission → Grading → Feedback

The system starts simple but scales to support complex assessment scenarios like:
- Adaptive testing
- Question banks with tagging
- Difficulty calibration
- Performance analytics
- Personalized learning paths

---

**Ready to implement! Start with Phase 1 and iterate.** 🚀
