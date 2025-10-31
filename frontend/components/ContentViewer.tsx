'use client';

import { useState } from 'react';
import { contentApi, ContentItem } from '@/lib/contentApi';
import styles from './ContentViewer.module.css';

interface ContentViewerProps {
  content: ContentItem;
  onUpdate?: (updatedContent: ContentItem) => void;
  onDelete?: () => void;
  onClose?: () => void;
}

export default function ContentViewer({ content, onUpdate, onDelete, onClose }: ContentViewerProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editedContent, setEditedContent] = useState(content);
  const [isUpdating, setIsUpdating] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleUpdate = async () => {
    try {
      setIsUpdating(true);
      setError(null);

      const updated = await contentApi.updateContent(content.id, {
        title: editedContent.title,
        description: editedContent.description,
      });

      setEditedContent(updated);
      setIsEditing(false);
      onUpdate && onUpdate(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update content');
    } finally {
      setIsUpdating(false);
    }
  };

  const handleStatusChange = async (newStatus: string) => {
    try {
      setIsUpdating(true);
      setError(null);

      const updated = await contentApi.updateContentStatus(
        content.id,
        newStatus as 'draft' | 'review' | 'published' | 'archived'
      );
      setEditedContent(updated);
      onUpdate && onUpdate(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update status');
    } finally {
      setIsUpdating(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this content? This will soft-delete the item.')) {
      return;
    }

    try {
      setIsDeleting(true);
      setError(null);

      await contentApi.deleteContent(content.id);
      onDelete && onDelete();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete content');
    } finally {
      setIsDeleting(false);
    }
  };

  const renderContentData = () => {
    // Get content data from question_data, answer_data, or content_blocks
    const questionData = editedContent.question_data;
    const answerData = editedContent.answer_data;
    const contentBlocks = editedContent.content_blocks;

    switch (editedContent.content_type) {
      case 'mcq_single':
        if (!questionData) return <div>No question data available</div>;
        return (
          <div className={styles.mcqContent}>
            <div className={styles.question}>
              <strong>Question:</strong> {questionData.question}
            </div>
            <div className={styles.options}>
              {questionData.options?.map((option: any, index: number) => (
                <div
                  key={index}
                  className={`${styles.option} ${
                    option.id === questionData.correct_option ? styles.correctOption : ''
                  }`}
                >
                  <span className={styles.optionId}>{option.id}.</span>
                  <span>{option.text}</span>
                </div>
              ))}
            </div>
            {answerData && (
              <div className={styles.explanation}>
                <strong>Explanation:</strong> {answerData.explanation}
              </div>
            )}
          </div>
        );

      case 'short_notes':
        if (!contentBlocks) return <div>No content blocks available</div>;
        return (
          <div className={styles.notesContent}>
            {contentBlocks.map((block: any, index: number) => (
              <div key={index} className={styles.noteSection}>
                <h4>{block.title || `Section ${index + 1}`}</h4>
                {block.content && <p>{block.content}</p>}
                {block.points && block.points.map((point: string, pIndex: number) => (
                  <p key={pIndex}>• {point}</p>
                ))}
              </div>
            ))}
          </div>
        );

      case 'problem_solving':
        if (!questionData || !answerData) return <div>No problem data available</div>;
        return (
          <div className={styles.problemContent}>
            <div className={styles.problemStatement}>
              <strong>Problem:</strong> {questionData.problem_statement || questionData.question}
            </div>
            <div className={styles.solution}>
              <strong>Solution:</strong>
              {answerData.solution_steps?.map((step: any, index: number) => (
                <div key={index} className={styles.solutionStep}>
                  <div className={styles.stepNumber}>Step {step.step_number || index + 1}</div>
                  <div className={styles.stepContent}>
                    <div>{step.description || step.content}</div>
                    {step.formula && (
                      <div className={styles.formula}>
                        <code>{step.formula}</code>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
            {answerData.final_answer && (
              <div className={styles.finalAnswer}>
                <strong>Final Answer:</strong> {answerData.final_answer}
              </div>
            )}
          </div>
        );

      case 'quick_reference':
        if (!contentBlocks) return <div>No reference data available</div>;
        return (
          <div className={styles.referenceContent}>
            {contentBlocks.map((block: any, index: number) => (
              <div key={index} className={styles.definition}>
                {block.term && <strong>{block.term}:</strong>}
                {block.definition && <div>{block.definition}</div>}
                {block.content && <div>{block.content}</div>}
                {block.example && (
                  <div className={styles.example}>
                    <em>Example: {block.example}</em>
                  </div>
                )}
              </div>
            ))}
          </div>
        );

      case 'qa_pair':
        if (!questionData || !answerData) return <div>No Q&A data available</div>;
        return (
          <div className={styles.qaContent}>
            <div className={styles.qaPairQuestion}>
              <strong>Q:</strong> {questionData.question}
            </div>
            <div className={styles.qaPairAnswer}>
              <strong>A:</strong> {answerData.answer}
            </div>
          </div>
        );

      case 'flashcard':
        if (!questionData || !answerData) return <div>No flashcard data available</div>;
        return (
          <div className={styles.flashcardContent}>
            <div className={styles.flashcardFront}>
              <div className={styles.flashcardLabel}>Front</div>
              <div>{questionData.front || questionData.question}</div>
            </div>
            <div className={styles.flashcardBack}>
              <div className={styles.flashcardLabel}>Back</div>
              <div>{answerData.back || answerData.answer}</div>
            </div>
          </div>
        );

      case 'detailed_description':
        if (!contentBlocks) return <div>No content blocks available</div>;
        return (
          <div className={styles.descriptionContent}>
            {contentBlocks.map((block: any, index: number) => (
              <div key={index} className={styles.contentBlock}>
                {block.type === 'heading' && <h3>{block.content}</h3>}
                {block.type === 'paragraph' && <p>{block.content}</p>}
                {block.type === 'list' && block.items && (
                  <ul>
                    {block.items.map((item: string, iIndex: number) => (
                      <li key={iIndex}>{item}</li>
                    ))}
                  </ul>
                )}
                {block.type === 'code' && (
                  <pre>
                    <code>{block.content}</code>
                  </pre>
                )}
                {!block.type && <p>{block.content || JSON.stringify(block)}</p>}
              </div>
            ))}
          </div>
        );

      default:
        return (
          <pre className={styles.rawJson}>
            {JSON.stringify({ questionData, answerData, contentBlocks }, null, 2)}
          </pre>
        );
    }
  };

  return (
    <div className={styles.container}>
      {onClose && (
        <button onClick={onClose} className={styles.closeButton}>
          × Close
        </button>
      )}

      {error && (
        <div className={styles.error}>
          <strong>Error:</strong> {error}
        </div>
      )}

      <div className={styles.header}>
        {isEditing ? (
          <input
            type="text"
            value={editedContent.title}
            onChange={(e) => setEditedContent({ ...editedContent, title: e.target.value })}
            className={styles.titleInput}
          />
        ) : (
          <h2 className={styles.title}>{editedContent.title}</h2>
        )}

        <div className={styles.statusActions}>
          <select
            value={editedContent.status}
            onChange={(e) => handleStatusChange(e.target.value)}
            className={styles.statusSelect}
            disabled={isUpdating}
          >
            <option value="draft">Draft</option>
            <option value="review">Review</option>
            <option value="published">Published</option>
            <option value="archived">Archived</option>
          </select>
        </div>
      </div>

      {isEditing ? (
        <textarea
          value={editedContent.description}
          onChange={(e) => setEditedContent({ ...editedContent, description: e.target.value })}
          className={styles.descriptionTextarea}
        />
      ) : (
        <p className={styles.description}>{editedContent.description}</p>
      )}

      <div className={styles.metadata}>
        <div className={styles.metadataItem}>
          <span className={styles.metadataLabel}>ID:</span>
          <code>{editedContent.id}</code>
        </div>
        <div className={styles.metadataItem}>
          <span className={styles.metadataLabel}>Type:</span>
          <span>{editedContent.content_type}</span>
        </div>
        <div className={styles.metadataItem}>
          <span className={styles.metadataLabel}>Difficulty:</span>
          <span>{editedContent.difficulty_level}</span>
        </div>
        {editedContent.quality_score && (
          <div className={styles.metadataItem}>
            <span className={styles.metadataLabel}>Quality Score:</span>
            <span>{editedContent.quality_score}/10</span>
          </div>
        )}
        <div className={styles.metadataItem}>
          <span className={styles.metadataLabel}>Created:</span>
          <span>{new Date(editedContent.created_at).toLocaleString()}</span>
        </div>
        {editedContent.updated_at && (
          <div className={styles.metadataItem}>
            <span className={styles.metadataLabel}>Updated:</span>
            <span>{new Date(editedContent.updated_at).toLocaleString()}</span>
          </div>
        )}
      </div>

      <div className={styles.contentSection}>
        <h3>Content</h3>
        {renderContentData()}
      </div>

      <div className={styles.actions}>
        {isEditing ? (
          <>
            <button
              onClick={handleUpdate}
              disabled={isUpdating}
              className={`${styles.button} ${styles.buttonPrimary}`}
            >
              {isUpdating ? 'Saving...' : 'Save Changes'}
            </button>
            <button
              onClick={() => {
                setIsEditing(false);
                setEditedContent(content);
              }}
              className={`${styles.button} ${styles.buttonSecondary}`}
            >
              Cancel
            </button>
          </>
        ) : (
          <>
            <button
              onClick={() => setIsEditing(true)}
              className={`${styles.button} ${styles.buttonPrimary}`}
            >
              Edit
            </button>
            <button
              onClick={handleDelete}
              disabled={isDeleting}
              className={`${styles.button} ${styles.buttonDanger}`}
            >
              {isDeleting ? 'Deleting...' : 'Delete'}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
