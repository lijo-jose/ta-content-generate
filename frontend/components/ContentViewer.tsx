'use client';

import { useState } from 'react';
import { contentApi, ContentItem } from '@/lib/contentApi';
import ContentRenderer from './ContentRenderer/ContentRenderer';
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
    // Get content blocks - ContentRenderer format
    const contentBlocks = editedContent.content_blocks;

    // If content_blocks exists and is an array, use ContentRenderer
    if (contentBlocks && Array.isArray(contentBlocks) && contentBlocks.length > 0) {
      return <ContentRenderer blocks={contentBlocks} />;
    }

    // Fallback: If still using old format with question_data/answer_data
    const questionData = editedContent.question_data;
    const answerData = editedContent.answer_data;

    if (!questionData && !answerData && !contentBlocks) {
      return <div className={styles.noContent}>No content available</div>;
    }

    // Display old format data as fallback
    return (
      <div className={styles.legacyContent}>
        <div className={styles.notice}>
          <strong>Note:</strong> This content uses the legacy format. Please regenerate for better formatting.
        </div>
        {questionData && (
          <div className={styles.section}>
            <h3>Question Data</h3>
            <pre>{JSON.stringify(questionData, null, 2)}</pre>
          </div>
        )}
        {answerData && (
          <div className={styles.section}>
            <h3>Answer Data</h3>
            <pre>{JSON.stringify(answerData, null, 2)}</pre>
          </div>
        )}
      </div>
    );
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
