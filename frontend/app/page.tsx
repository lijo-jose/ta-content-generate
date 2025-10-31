'use client';

import { useState } from 'react';
import ContentGenerator from '@/components/ContentGenerator';
import ContentBrowser from '@/components/ContentBrowser';
import ContentViewer from '@/components/ContentViewer';
import type { ContentItem } from '@/lib/contentApi';
import styles from './page.module.css';

type View = 'generate' | 'browse' | 'view';

export default function Home() {
  const [currentView, setCurrentView] = useState<View>('generate');
  const [selectedContent, setSelectedContent] = useState<ContentItem | null>(null);

  const handleContentGenerated = () => {
    // Switch to browse view after successful generation
    setCurrentView('browse');
  };

  const handleContentSelect = (content: ContentItem) => {
    setSelectedContent(content);
    setCurrentView('view');
  };

  const handleContentUpdate = (updatedContent: ContentItem) => {
    setSelectedContent(updatedContent);
  };

  const handleContentDelete = () => {
    setSelectedContent(null);
    setCurrentView('browse');
  };

  const handleCloseViewer = () => {
    setSelectedContent(null);
    setCurrentView('browse');
  };

  return (
    <div className={styles.page}>
      <nav className={styles.nav}>
        <h1 className={styles.logo}>📚 Content Generator</h1>
        <div className={styles.navButtons}>
          <button
            onClick={() => setCurrentView('generate')}
            className={currentView === 'generate' ? styles.navButtonActive : styles.navButton}
          >
            Generate
          </button>
          <button
            onClick={() => setCurrentView('browse')}
            className={currentView === 'browse' ? styles.navButtonActive : styles.navButton}
          >
            Browse
          </button>
        </div>
      </nav>

      <main className={styles.main}>
        {currentView === 'generate' && (
          <ContentGenerator
            topicId="default-topic-123"
            topicTitle="Sample Topic"
            onContentGenerated={handleContentGenerated}
          />
        )}

        {currentView === 'browse' && (
          <ContentBrowser onContentSelect={handleContentSelect} />
        )}

        {currentView === 'view' && selectedContent && (
          <ContentViewer
            content={selectedContent}
            onUpdate={handleContentUpdate}
            onDelete={handleContentDelete}
            onClose={handleCloseViewer}
          />
        )}
      </main>

      <footer className={styles.footer}>
        <p>Tulio Academy - Content Generation System</p>
      </footer>
    </div>
  );
}
