'use client';

import { useState, useEffect } from 'react';
import { contentApi, ContentItem } from '@/lib/contentApi';
import styles from './ContentBrowser.module.css';

interface ContentBrowserProps {
  topicId?: string;
  onContentSelect?: (content: ContentItem) => void;
}

interface Filters {
  content_type?: string;
  category?: string;
  difficulty_level?: string;
  status?: string;
}

export default function ContentBrowser({ topicId, onContentSelect }: ContentBrowserProps) {
  const [contents, setContents] = useState<ContentItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const [filters, setFilters] = useState<Filters>({});
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const pageSize = 20;

  const contentTypes = [
    { value: '', label: 'All Types' },
    { value: 'mcq_single', label: 'MCQ - Single Answer' },
    { value: 'short_notes', label: 'Short Notes' },
    { value: 'problem_solving', label: 'Problem Solving' },
    { value: 'quick_reference', label: 'Quick Reference' },
    { value: 'qa_pair', label: 'Q&A Pair' },
    { value: 'flashcard', label: 'Flashcard' },
    { value: 'detailed_description', label: 'Detailed Description' },
  ];

  const difficultyLevels = [
    { value: '', label: 'All Levels' },
    { value: 'beginner', label: 'Beginner' },
    { value: 'intermediate', label: 'Intermediate' },
    { value: 'advanced', label: 'Advanced' },
    { value: 'expert', label: 'Expert' },
  ];

  const statusOptions = [
    { value: '', label: 'All Status' },
    { value: 'draft', label: 'Draft' },
    { value: 'review', label: 'Review' },
    { value: 'published', label: 'Published' },
    { value: 'archived', label: 'Archived' },
  ];

  useEffect(() => {
    loadContents();
  }, [topicId, filters, page]);

  const loadContents = async () => {
    try {
      setIsLoading(true);
      setError(null);

      const queryFilters = {
        ...filters,
        skip: (page - 1) * pageSize,
        limit: pageSize,
      };

      const response = topicId
        ? await contentApi.getContentByTopic(topicId, queryFilters)
        : await contentApi.listContent(queryFilters);

      setContents(response.items);
      setTotalPages(response.total_pages);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load content');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFilterChange = (key: keyof Filters, value: string) => {
    setFilters(prev => ({
      ...prev,
      [key]: value || undefined,
    }));
    setPage(1); // Reset to first page when filters change
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  const getStatusClass = (status: string) => {
    return `${styles.statusBadge} ${styles[`status${status.charAt(0).toUpperCase()}${status.slice(1)}`]}`;
  };

  const getTypeLabel = (type: string) => {
    const typeObj = contentTypes.find(t => t.value === type);
    return typeObj?.label || type;
  };

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h2 className={styles.title}>Content Browser</h2>
        <p className={styles.subtitle}>
          {topicId ? 'Showing content for selected topic' : 'Showing all content'}
        </p>
      </div>

      {/* Filters */}
      <div className={styles.filters}>
        <div className={styles.filterGroup}>
          <label className={styles.filterLabel}>Type:</label>
          <select
            value={filters.content_type || ''}
            onChange={(e) => handleFilterChange('content_type', e.target.value)}
            className={styles.filterSelect}
          >
            {contentTypes.map(type => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.filterGroup}>
          <label className={styles.filterLabel}>Difficulty:</label>
          <select
            value={filters.difficulty_level || ''}
            onChange={(e) => handleFilterChange('difficulty_level', e.target.value)}
            className={styles.filterSelect}
          >
            {difficultyLevels.map(level => (
              <option key={level.value} value={level.value}>
                {level.label}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.filterGroup}>
          <label className={styles.filterLabel}>Status:</label>
          <select
            value={filters.status || ''}
            onChange={(e) => handleFilterChange('status', e.target.value)}
            className={styles.filterSelect}
          >
            {statusOptions.map(status => (
              <option key={status.value} value={status.value}>
                {status.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Content List */}
      {isLoading ? (
        <div className={styles.loading}>
          <div className={styles.spinner}></div>
          <p>Loading content...</p>
        </div>
      ) : error ? (
        <div className={styles.error}>
          <strong>Error:</strong> {error}
        </div>
      ) : contents.length === 0 ? (
        <div className={styles.empty}>
          <p>No content found matching the current filters.</p>
        </div>
      ) : (
        <>
          <div className={styles.contentList}>
            {contents.map(content => (
              <div
                key={content.id}
                className={styles.contentCard}
                onClick={() => onContentSelect && onContentSelect(content)}
              >
                <div className={styles.cardHeader}>
                  <h3 className={styles.cardTitle}>{content.title}</h3>
                  <span className={getStatusClass(content.status)}>
                    {content.status}
                  </span>
                </div>
                
                <p className={styles.cardDescription}>{content.description}</p>
                
                <div className={styles.cardMeta}>
                  <span className={styles.metaItem}>
                    <strong>Type:</strong> {getTypeLabel(content.content_type)}
                  </span>
                  <span className={styles.metaItem}>
                    <strong>Difficulty:</strong> {content.difficulty_level}
                  </span>
                  {content.quality_score && (
                    <span className={styles.metaItem}>
                      <strong>Quality:</strong> {content.quality_score}/10
                    </span>
                  )}
                </div>

                <div className={styles.cardFooter}>
                  <span className={styles.footerItem}>
                    Created: {formatDate(content.created_at)}
                  </span>
                  {content.updated_at && content.updated_at !== content.created_at && (
                    <span className={styles.footerItem}>
                      Updated: {formatDate(content.updated_at)}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className={styles.pagination}>
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className={styles.paginationButton}
              >
                ← Previous
              </button>
              
              <span className={styles.paginationInfo}>
                Page {page} of {totalPages}
              </span>
              
              <button
                onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className={styles.paginationButton}
              >
                Next →
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
