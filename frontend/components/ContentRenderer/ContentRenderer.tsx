import React from 'react';
import styles from './ContentRenderer.module.css';

interface HeadingBlock {
  type: 'heading';
  level: number;
  content: string;
}

interface ParagraphBlock {
  type: 'paragraph';
  content: string;
}

interface TextBlock {
  type: 'text';
  content: string;
}

interface MathBlock {
  type: 'math';
  content: string;
  display: 'inline' | 'block';
}

interface MixedBlock {
  type: 'mixed';
  content: string;
}

interface MarkdownBlock {
  type: 'markdown';
  content: string;
}

interface ListBlock {
  type: 'list';
  items: string[];
  ordered: boolean;
}

interface CodeBlock {
  type: 'code';
  language: string;
  content: string;
}

interface HtmlBlock {
  type: 'html';
  content: string;
}

interface SvgBlock {
  type: 'svg';
  content: string;
}

interface ColumnsBlock {
  type: 'columns';
  columns: ContentBlock[][];
}

interface GridBlock {
  type: 'grid';
  items: ContentBlock[][];
}

type ContentBlock =
  | HeadingBlock
  | ParagraphBlock
  | TextBlock
  | MathBlock
  | MixedBlock
  | MarkdownBlock
  | ListBlock
  | CodeBlock
  | HtmlBlock
  | SvgBlock
  | ColumnsBlock
  | GridBlock;

interface ContentRendererProps {
  blocks: ContentBlock[];
}

const ContentRenderer: React.FC<ContentRendererProps> = ({ blocks }) => {
  const renderMath = (content: string, display: 'inline' | 'block' = 'inline') => {
    // For now, render as plain text with LaTeX
    // In production, you'd use KaTeX or MathJax
    return (
      <span className={display === 'block' ? styles.mathBlock : styles.mathInline}>
        {content}
      </span>
    );
  };

  const renderMixed = (content: string) => {
    // Parse inline math ($...$) and render mixed content
    const parts = content.split(/(\$[^$]+\$)/g);
    return (
      <span>
        {parts.map((part, idx) => {
          if (part.startsWith('$') && part.endsWith('$')) {
            const mathContent = part.slice(1, -1);
            return <span key={idx} className={styles.mathInline}>{mathContent}</span>;
          }
          return <span key={idx}>{part}</span>;
        })}
      </span>
    );
  };

  const renderMarkdown = (content: string) => {
    // Simple markdown rendering (in production, use react-markdown)
    let html = content
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/_(.+?)_/g, '<em>$1</em>')
      .replace(/`(.+?)`/g, '<code>$1</code>');
    return <div dangerouslySetInnerHTML={{ __html: html }} />;
  };

  const renderBlock = (block: ContentBlock, index: number): React.ReactNode => {
    switch (block.type) {
      case 'heading':
        const HeadingTag = `h${block.level}` as 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6';
        return React.createElement(HeadingTag, { key: index, className: styles.heading }, block.content);

      case 'paragraph':
        return <p key={index} className={styles.paragraph}>{block.content}</p>;

      case 'text':
        return <div key={index} className={styles.text}>{block.content}</div>;

      case 'math':
        return (
          <div key={index} className={block.display === 'block' ? styles.mathBlockContainer : styles.mathInlineContainer}>
            {renderMath(block.content, block.display)}
          </div>
        );

      case 'mixed':
        return <p key={index} className={styles.paragraph}>{renderMixed(block.content)}</p>;

      case 'markdown':
        return <div key={index} className={styles.markdown}>{renderMarkdown(block.content)}</div>;

      case 'list':
        const ListTag = block.ordered ? 'ol' : 'ul';
        return (
          <ListTag key={index} className={styles.list}>
            {block.items.map((item, itemIdx) => (
              <li key={itemIdx}>{item}</li>
            ))}
          </ListTag>
        );

      case 'code':
        return (
          <pre key={index} className={styles.codeBlock}>
            <code className={`language-${block.language}`}>{block.content}</code>
          </pre>
        );

      case 'html':
        return <div key={index} dangerouslySetInnerHTML={{ __html: block.content }} />;

      case 'svg':
        return <div key={index} dangerouslySetInnerHTML={{ __html: block.content }} />;

      case 'columns':
        return (
          <div key={index} className={styles.columns}>
            {block.columns.map((column, colIdx) => (
              <div key={colIdx} className={styles.column}>
                {column.map((subBlock, subIdx) => renderBlock(subBlock, subIdx))}
              </div>
            ))}
          </div>
        );

      case 'grid':
        return (
          <div key={index} className={styles.grid}>
            {block.items.map((item, itemIdx) => (
              <div key={itemIdx} className={styles.gridItem}>
                {item.map((subBlock, subIdx) => renderBlock(subBlock, subIdx))}
              </div>
            ))}
          </div>
        );

      default:
        console.warn('Unknown block type:', (block as any).type);
        return null;
    }
  };

  if (!blocks || blocks.length === 0) {
    return <div className={styles.empty}>No content available</div>;
  }

  return (
    <div className={styles.contentRenderer}>
      {blocks.map((block, index) => renderBlock(block, index))}
    </div>
  );
};

export default ContentRenderer;
