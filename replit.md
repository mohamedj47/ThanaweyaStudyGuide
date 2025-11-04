# Overview

This is a comprehensive Streamlit-based educational application designed for Egyptian first-year secondary school students (General Track, 2025/2026 curriculum). The application is a complete study platform with AI-powered study materials including detailed lesson summaries, practice questions, past exam papers, flashcards, timed exams, and progress tracking. It leverages Google's Gemini AI (gemini-2.5-flash model) for content generation and supports both Arabic and English languages with proper RTL (right-to-left) text handling for Arabic content.

**Special Focus:** The application is specifically designed to help weak students become top performers through detailed explanations, progressive difficulty levels, and comprehensive content tailored for struggling learners. Special emphasis on English Language learning with pronunciation guides and extensive examples.

**Date of Last Major Update:** November 4, 2025 - Enhanced AI prompts for superior educational content targeting weak students.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Framework**: Streamlit for web-based UI
- **Design Pattern**: Multi-page application with session state management
- **Language Support**: Bilingual (Arabic/English) with RTL text support for Arabic using `arabic_reshaper` and `bidi` libraries
- **Pages**:
  1. Home Page - Subject selection
  2. Subject/Lesson Page - Detailed summaries and practice questions
  3. Random Revision Mode
  4. Past Exam Papers (2020-2024)
  5. Flashcards for quick memorization
  6. Timed Exams with countdown timer
  7. Progress Tracking Dashboard
- **User Flow**: Multi-path learning experience with progress tracking
- **Performance**: Caching enabled for summaries and questions (1-hour TTL) for instant loading

## Backend Architecture
- **Content Generation**: Google Generative AI (Gemini 2.5 Flash) integration
  - Model: gemini-2.5-flash (free tier with generous quota)
  - Rationale: 100% free, fast, supports Arabic excellently, no credit card required
  - **Enhanced Educational Content (Nov 4, 2025):**
    - **Summaries**: 500-700 words with detailed explanations, step-by-step examples, common mistakes, memorization tips, and real-life connections
    - **Questions**: 10 questions per lesson with progressive difficulty (easy 1-3, medium 4-7, hard 8-10)
    - **Explanations**: Comprehensive 5-8 lines per question including why correct, why others wrong, additional examples, and tips
    - **English Language Special**: Pronunciation in Arabic letters, 5-7 examples, vocabulary with translations, common errors
    - **Past Exams**: 20 questions with realistic difficulty progression (easy 1-6, medium 7-14, hard 15-20)
    - **Flashcards**: 15 cards per lesson with progressive difficulty, examples, and memorization tips
  - Caching: @st.cache_data decorator for instant re-loading (1-hour TTL)
  - Fallback: Graceful degradation when API key is not configured
- **PDF Generation**: FPDF library for creating downloadable study materials
  - Handles bilingual content with special formatting for Arabic text
  - Base64 encoding for browser-based PDF downloads
- **Data Structure**: In-memory JSON structure (`LESSONS_DATA`) defining curriculum
  - Contains Egyptian secondary school subjects and their respective lesson topics
  - Subjects include: Arabic, English, Mathematics, Physics, Chemistry, Biology, History, Geography, Philosophy, and Computer Science
- **Session State Management**:
  - study_progress: Tracks exams taken and scores per subject
  - wrong_answers: Stores incorrect answers for review
  - flashcards: Generated flashcard data
  - exam_start_time: Timer for timed exams
  - All user interactions preserved across page navigation

## Configuration Management
- **Environment Variables**: API key stored in `GEMINI_API_KEY` environment variable
- **Security**: API key retrieved from environment with string sanitization (`.strip()`)
- **Error Handling**: Conditional model initialization with null checks

## Legacy Code
- **app_1762162546575.py**: Earlier version using OpenAI API (deprecated/unused)
- **main.py**: Boilerplate entry point (not part of main application)

# External Dependencies

## AI Services
- **Google Generative AI (Gemini)**
  - Model: gemini-2.5-flash (latest free model)
  - Purpose: Generate educational summaries, practice questions, past exam papers, and flashcards
  - API Key: Required via `GEMINI_API_KEY` environment variable
  - Free tier: 15 requests per minute - sufficient for educational use
  - Replaced OpenAI (which had quota issues) for 100% free operation

## Python Libraries
- **streamlit**: Web application framework
- **google-generativeai**: Official Gemini API client
- **fpdf**: PDF document generation
- **arabic-reshaper**: Arabic text rendering support
- **python-bidi**: Bidirectional text algorithm for RTL languages

## Data Storage
- **In-Memory**: Curriculum data stored as Python dictionary (no external database)
- **Session State**: User progress, wrong answers, and study data stored in Streamlit session state (resets on browser refresh)
- **File System**: PDF generation creates temporary files for download
- **Cache**: Generated content cached in memory for 1 hour for performance

## No Database
- Application does not currently use a persistent database
- All curriculum data is hardcoded in the application
- User progress tracked in session state only (not persisted between sessions)