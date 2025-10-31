'use client';

import { useState } from 'react';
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

interface ContentGeneratorProps {
  topicId: string;
  topicTitle?: string;
  onContentGenerated?: (response: GenerateContentResponse) => void;
}

export default function ContentGenerator({
  topicId,
  topicTitle,
  onContentGenerated,
}: ContentGeneratorProps) {
  const [contentType, setContentType] = useState('short_notes');
  const [difficultyLevel, setDifficultyLevel] = useState<string>('intermediate');
  const [additionalInstructions, setAdditionalInstructions] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GenerateContentResponse | null>(null);

  const handleGenerate = async () => {
    setIsGenerating(true);
    setError(null);
    setResult(null);

    const request: ContentGenerationRequest = {
      topic_id: topicId,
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

  return (
    <div className={styles.container}>
      <h2 className={styles.title}>
        Generate Content
        {topicTitle && <span className={styles.topicTitle}> for &quot;{topicTitle}&quot;</span>}
      </h2>

      <div className={styles.form}>
        {/* Content Type Selection */}
        <div className={styles.field}>
          <label htmlFor="contentType" className={styles.label}>
            Content Type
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
            Difficulty Level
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
            Additional Instructions (Optional)
          </label>
          <textarea
            id="instructions"
            value={additionalInstructions}
            onChange={(e) => setAdditionalInstructions(e.target.value)}
            className={styles.textarea}
            placeholder="E.g., Focus on practical examples, include diagrams..."
            rows={3}
            disabled={isGenerating}
          />
        </div>

        {/* Generate Button */}
        <button
          onClick={handleGenerate}
          disabled={isGenerating}
          className={styles.button}
        >
          {isGenerating ? (
            <>
              <span className={styles.spinner}></span>
              Generating...
            </>
          ) : (
            'Generate Content'
          )}
        </button>

        {/* Error Message */}
        {error && (
          <div className={styles.error}>
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Success Result */}
        {result && (
          <div className={styles.success}>
            <h3 className={styles.successTitle}>✓ Content Generated Successfully!</h3>
            <div className={styles.metadata}>
              <div className={styles.metadataItem}>
                <span className={styles.metadataLabel}>Content ID:</span>
                <code className={styles.metadataValue}>{result.content_id}</code>
              </div>
              <div className={styles.metadataItem}>
                <span className={styles.metadataLabel}>Status:</span>
                <span className={styles.metadataValue}>{result.status}</span>
              </div>
              <div className={styles.metadataItem}>
                <span className={styles.metadataLabel}>Model:</span>
                <span className={styles.metadataValue}>{result.metadata.model}</span>
              </div>
              <div className={styles.metadataItem}>
                <span className={styles.metadataLabel}>Tokens:</span>
                <span className={styles.metadataValue}>{result.metadata.total_tokens}</span>
              </div>
              <div className={styles.metadataItem}>
                <span className={styles.metadataLabel}>Cost:</span>
                <span className={styles.metadataValue}>${result.metadata.cost.toFixed(6)}</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
