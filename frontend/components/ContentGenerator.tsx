'use client';

import { useState, useEffect } from 'react';
import { contentApi, type ContentGenerationRequest, type GenerateContentResponse } from '@/lib/contentApi';
import styles from './ContentGenerator.module.css';

const CONTENT_TYPES = [
  { value: 'mcq_single', label: 'Multiple Choice Question', category: 'assessment' },
  { value: 'short_notes', label: 'Short Notes', category: 'learning' },
  { value: 'problem_solving', label: 'Problem Solving', category: 'practice' },
  { value: 'quick_reference', label: 'Quick Reference', category: 'reference' },
  { value: 'qa_pair', label: 'Q&A Pair', category: 'learning' },
  { value: 'flashcard', label: 'Flashcard', category: 'practice' },
  { value: 'detailed_description', label: 'Detailed Description', category: 'learning' },
];

const DIFFICULTY_LEVELS = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
  { value: 'expert', label: 'Expert' },
];

interface Grade {
  id: string;
  name: string;
  order?: number;
}

interface Subject {
  id: string;
  name: string;
  grade_id: string;
  order?: number;
}

interface Chapter {
  id: string;
  name: string;
  subject_id: string;
  order?: number;
}

interface Topic {
  id: string;
  name: string;  // API returns 'name' not 'title'
  title?: string;  // Keep for backwards compatibility
  description?: string | null;
  chapter_id: string;
  display_order?: number;
  order?: number;
  content?: string | null;
  has_content?: boolean;
}

interface ContentGeneratorProps {
  onContentGenerated?: (response: GenerateContentResponse) => void;
}

export default function ContentGenerator({ onContentGenerated }: ContentGeneratorProps) {
  // Hierarchy state
  const [grades, setGrades] = useState<Grade[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);

  // Selection state
  const [selectedGrade, setSelectedGrade] = useState<string>('');
  const [selectedSubject, setSelectedSubject] = useState<string>('');
  const [selectedChapter, setSelectedChapter] = useState<string>('');
  const [selectedTopic, setSelectedTopic] = useState<string>('');

  // Generation state
  const [contentType, setContentType] = useState('short_notes');
  const [difficultyLevel, setDifficultyLevel] = useState<string>('intermediate');
  const [additionalInstructions, setAdditionalInstructions] = useState('');
  
  // UI state
  const [isLoadingGrades, setIsLoadingGrades] = useState(false);
  const [isLoadingSubjects, setIsLoadingSubjects] = useState(false);
  const [isLoadingChapters, setIsLoadingChapters] = useState(false);
  const [isLoadingTopics, setIsLoadingTopics] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GenerateContentResponse | null>(null);

  // Fetch grades on mount
  useEffect(() => {
    fetchGrades();
  }, []);

  // Fetch subjects when grade changes
  useEffect(() => {
    if (selectedGrade) {
      fetchSubjects(selectedGrade);
      setSelectedSubject('');
      setSelectedChapter('');
      setSelectedTopic('');
      setSubjects([]);
      setChapters([]);
      setTopics([]);
    }
  }, [selectedGrade]);

  // Fetch chapters when subject changes
  useEffect(() => {
    if (selectedSubject) {
      fetchChapters(selectedSubject);
      setSelectedChapter('');
      setSelectedTopic('');
      setChapters([]);
      setTopics([]);
    }
  }, [selectedSubject]);

  // Fetch topics when chapter changes
  useEffect(() => {
    if (selectedChapter) {
      fetchTopics(selectedChapter);
      setSelectedTopic('');
      setTopics([]);
    }
  }, [selectedChapter]);

  const fetchGrades = async () => {
    setIsLoadingGrades(true);
    setError(null);
    try {
      const response = await fetch('http://localhost:8000/api/v1/grades');
      if (!response.ok) throw new Error('Failed to fetch grades');
      const data = await response.json();
      // API returns {items: [...], total, skip, limit}
      setGrades(data.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load grades');
    } finally {
      setIsLoadingGrades(false);
    }
  };

  const fetchSubjects = async (gradeId: string) => {
    setIsLoadingSubjects(true);
    setError(null);
    try {
      const response = await fetch(`http://localhost:8000/api/v1/grades/${gradeId}/subjects`);
      if (!response.ok) throw new Error('Failed to fetch subjects');
      const data = await response.json();
      // API returns {items: [...], total, skip, limit}
      setSubjects(data.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load subjects');
    } finally {
      setIsLoadingSubjects(false);
    }
  };

  const fetchChapters = async (subjectId: string) => {
    setIsLoadingChapters(true);
    setError(null);
    try {
      const response = await fetch(`http://localhost:8000/api/v1/subjects/${subjectId}/chapters`);
      if (!response.ok) throw new Error('Failed to fetch chapters');
      const data = await response.json();
      // API returns {items: [...], total, skip, limit}
      setChapters(data.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load chapters');
    } finally {
      setIsLoadingChapters(false);
    }
  };

  const fetchTopics = async (chapterId: string) => {
    setIsLoadingTopics(true);
    setError(null);
    try {
      const response = await fetch(`http://localhost:8000/api/v1/chapters/${chapterId}/topics`);
      if (!response.ok) throw new Error('Failed to fetch topics');
      const data = await response.json();
      // API returns {items: [...], total, skip, limit}
      setTopics(data.items || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load topics');
    } finally {
      setIsLoadingTopics(false);
    }
  };

  const handleGenerate = async () => {
    if (!selectedTopic) {
      setError('Please select a topic first');
      return;
    }

    setIsGenerating(true);
    setError(null);
    setResult(null);

    const request: ContentGenerationRequest = {
      topic_id: selectedTopic,
      content_type: contentType,
      difficulty_level: difficultyLevel as any,
      additional_instructions: additionalInstructions || undefined,
    };

    try {
      const response = await contentApi.generateContent(request);
      setResult(response);
      if (onContentGenerated) {
        onContentGenerated(response);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Generation failed');
    } finally {
      setIsGenerating(false);
    }
  };

  const getSelectedTopicTitle = () => {
    const topic = topics.find(t => t.id === selectedTopic);
    return topic ? (topic.name || topic.title || '') : '';
  };

  return (
    <div className={styles.container}>
      <h2 className={styles.title}>Generate Content</h2>

      <div className={styles.form}>
        {/* Grade Selection */}
        <div className={styles.field}>
          <label htmlFor="grade" className={styles.label}>
            1. Select Grade
          </label>
          <select
            id="grade"
            value={selectedGrade}
            onChange={(e) => setSelectedGrade(e.target.value)}
            className={styles.select}
            disabled={isLoadingGrades || isGenerating}
          >
            <option value="">-- Select Grade --</option>
            {grades.map((grade) => (
              <option key={grade.id} value={grade.id}>
                {grade.name}
              </option>
            ))}
          </select>
          {isLoadingGrades && <span className={styles.loading}>Loading...</span>}
        </div>

        {/* Subject Selection */}
        <div className={styles.field}>
          <label htmlFor="subject" className={styles.label}>
            2. Select Subject
          </label>
          <select
            id="subject"
            value={selectedSubject}
            onChange={(e) => setSelectedSubject(e.target.value)}
            className={styles.select}
            disabled={!selectedGrade || isLoadingSubjects || isGenerating}
          >
            <option value="">-- Select Subject --</option>
            {subjects.map((subject) => (
              <option key={subject.id} value={subject.id}>
                {subject.name}
              </option>
            ))}
          </select>
          {isLoadingSubjects && <span className={styles.loading}>Loading...</span>}
        </div>

        {/* Chapter Selection */}
        <div className={styles.field}>
          <label htmlFor="chapter" className={styles.label}>
            3. Select Chapter
          </label>
          <select
            id="chapter"
            value={selectedChapter}
            onChange={(e) => setSelectedChapter(e.target.value)}
            className={styles.select}
            disabled={!selectedSubject || isLoadingChapters || isGenerating}
          >
            <option value="">-- Select Chapter --</option>
            {chapters.map((chapter) => (
              <option key={chapter.id} value={chapter.id}>
                {chapter.name}
              </option>
            ))}
          </select>
          {isLoadingChapters && <span className={styles.loading}>Loading...</span>}
        </div>

        {/* Topic Selection */}
        <div className={styles.field}>
          <label htmlFor="topic" className={styles.label}>
            4. Select Topic
          </label>
          <select
            id="topic"
            value={selectedTopic}
            onChange={(e) => setSelectedTopic(e.target.value)}
            className={styles.select}
            disabled={!selectedChapter || isLoadingTopics || isGenerating}
          >
            <option value="">-- Select Topic --</option>
            {topics.map((topic) => (
              <option key={topic.id} value={topic.id}>
                {topic.name || topic.title}
              </option>
            ))}
          </select>
          {isLoadingTopics && <span className={styles.loading}>Loading...</span>}
        </div>

        <div className={styles.divider}></div>

        {/* Content Type Selection */}
        <div className={styles.field}>
          <label htmlFor="contentType" className={styles.label}>
            5. Content Type
          </label>
          <select
            id="contentType"
            value={contentType}
            onChange={(e) => setContentType(e.target.value)}
            className={styles.select}
            disabled={isGenerating}
          >
            {CONTENT_TYPES.map((type) => (
              <option key={type.value} value={type.value}>
                {type.label} ({type.category})
              </option>
            ))}
          </select>
        </div>

        {/* Difficulty Level */}
        <div className={styles.field}>
          <label htmlFor="difficulty" className={styles.label}>
            6. Difficulty Level
          </label>
          <select
            id="difficulty"
            value={difficultyLevel}
            onChange={(e) => setDifficultyLevel(e.target.value)}
            className={styles.select}
            disabled={isGenerating}
          >
            {DIFFICULTY_LEVELS.map((level) => (
              <option key={level.value} value={level.value}>
                {level.label}
              </option>
            ))}
          </select>
        </div>

        {/* Additional Instructions */}
        <div className={styles.field}>
          <label htmlFor="instructions" className={styles.label}>
            7. Additional Instructions (Optional)
          </label>
          <textarea
            id="instructions"
            value={additionalInstructions}
            onChange={(e) => setAdditionalInstructions(e.target.value)}
            placeholder="Any specific requirements or focus areas..."
            className={styles.textarea}
            disabled={isGenerating}
            rows={3}
          />
        </div>

        {/* Generate Button */}
        <button
          onClick={handleGenerate}
          disabled={isGenerating || !selectedTopic}
          className={`${styles.button} ${styles.buttonPrimary}`}
        >
          {isGenerating ? 'Generating...' : 'Generate Content'}
        </button>

        {/* Error Display */}
        {error && (
          <div className={styles.error}>
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Success Display */}
        {result && (
          <div className={styles.success}>
            <h3>✓ Content Generated Successfully!</h3>
            <p>
              <strong>ID:</strong> <code>{result.content_id}</code>
            </p>
            <p>
              <strong>Topic:</strong> {getSelectedTopicTitle()}
            </p>
            <p>
              <strong>Type:</strong> {contentType}
            </p>
            <p>
              <strong>Tokens:</strong> {result.metadata.total_tokens} (${result.metadata.cost.toFixed(4)})
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
