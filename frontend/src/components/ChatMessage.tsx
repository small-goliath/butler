import React, { useState } from 'react';
import { Copy, CheckCircle } from 'react-feather';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface Source {
  source: string;
  title: string;
  owner: string;
  full_path: string;
  modifiedTime: string;
}

interface ThoughtStep {
  type: 'thought';
  content: string;
}

interface ChatMessageProps {
  type: 'user' | 'bot';
  message: string;
  sources?: Source[];
  thoughts?: ThoughtStep[];
}

const ChatMessage = ({ type, message, sources, thoughts }: ChatMessageProps) => {
  const [copied, setCopied] = useState(false);

  const handleCopyMessage = async () => {
    try {
      await navigator.clipboard.writeText(message);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy message:', err);
    }
  };

  return (
    <div className={`message ${type}`}>
      <div className="message-wrapper">
        <div className="content">
          {type === 'bot' ? (
            <>
              {/* Agent 사고 과정 표시 - 실시간으로 표시 */}
              {thoughts && thoughts.length > 0 && (
                <div
                  className="thoughts-container"
                  style={{
                    marginBottom: '24px',
                    position: 'relative',
                    background: 'linear-gradient(to bottom, #fafafa, #ffffff)',
                    borderRadius: '16px',
                    padding: '20px',
                    border: '1px solid rgba(0, 0, 0, 0.06)',
                    boxShadow: '0 1px 3px rgba(0, 0, 0, 0.04)'
                  }}
                >
                  {/* Header with animated dots */}
                  <div
                    style={{
                      fontSize: '0.6875rem',
                      fontWeight: '700',
                      color: '#8b5cf6',
                      marginBottom: '16px',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      textTransform: 'uppercase',
                      letterSpacing: '0.08em'
                    }}
                  >
                    <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
                      <div
                        style={{
                          width: '6px',
                          height: '6px',
                          borderRadius: '50%',
                          background: '#8b5cf6',
                          animation: 'wave 1.4s ease-in-out infinite',
                          animationDelay: '0s'
                        }}
                      />
                      <div
                        style={{
                          width: '6px',
                          height: '6px',
                          borderRadius: '50%',
                          background: '#8b5cf6',
                          animation: 'wave 1.4s ease-in-out infinite',
                          animationDelay: '0.2s'
                        }}
                      />
                      <div
                        style={{
                          width: '6px',
                          height: '6px',
                          borderRadius: '50%',
                          background: '#8b5cf6',
                          animation: 'wave 1.4s ease-in-out infinite',
                          animationDelay: '0.4s'
                        }}
                      />
                    </div>
                    <span>Thinking Process</span>
                  </div>

                  {/* Timeline design */}
                  <div
                    className="thoughts-list"
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '12px',
                      position: 'relative',
                      paddingLeft: '24px'
                    }}
                  >
                    {/* Vertical line */}
                    <div
                      style={{
                        position: 'absolute',
                        left: '7px',
                        top: '8px',
                        bottom: '8px',
                        width: '2px',
                        background: 'linear-gradient(to bottom, #e9d5ff, #f3e8ff)',
                        borderRadius: '2px'
                      }}
                    />

                    {thoughts.map((thought, idx) => (
                      <div
                        key={idx}
                        style={{
                          position: 'relative',
                          opacity: 0,
                          animation: `slideIn 0.5s cubic-bezier(0.16, 1, 0.3, 1) ${idx * 0.12}s forwards`
                        }}
                      >
                        {/* Timeline dot */}
                        <div
                          style={{
                            position: 'absolute',
                            left: '-17px',
                            top: '8px',
                            width: '10px',
                            height: '10px',
                            borderRadius: '50%',
                            background: 'white',
                            border: '2px solid #a78bfa',
                            boxShadow: '0 0 0 4px rgba(167, 139, 250, 0.1)',
                            zIndex: 1
                          }}
                        />

                        {/* Content bubble */}
                        <div
                          style={{
                            background: 'white',
                            color: '#1f2937',
                            padding: '12px 16px',
                            borderRadius: '12px',
                            fontSize: '0.875rem',
                            lineHeight: '1.65',
                            border: '1px solid rgba(167, 139, 250, 0.2)',
                            boxShadow: '0 2px 8px rgba(139, 92, 246, 0.08), 0 1px 2px rgba(0, 0, 0, 0.04)',
                            transition: 'all 0.2s ease',
                            position: 'relative'
                          }}
                          onMouseEnter={(e) => {
                            e.currentTarget.style.boxShadow = '0 4px 16px rgba(139, 92, 246, 0.15), 0 2px 4px rgba(0, 0, 0, 0.06)';
                            e.currentTarget.style.transform = 'translateY(-1px)';
                          }}
                          onMouseLeave={(e) => {
                            e.currentTarget.style.boxShadow = '0 2px 8px rgba(139, 92, 246, 0.08), 0 1px 2px rgba(0, 0, 0, 0.04)';
                            e.currentTarget.style.transform = 'translateY(0)';
                          }}
                        >
                          <div style={{
                            position: 'absolute',
                            top: '12px',
                            right: '12px',
                            fontSize: '0.625rem',
                            color: '#a78bfa',
                            fontWeight: '600',
                            opacity: 0.5
                          }}>
                            {idx + 1}
                          </div>
                          {thought.content}
                        </div>
                      </div>
                    ))}
                  </div>

                  <style>
                    {`
                      @keyframes slideIn {
                        from {
                          opacity: 0;
                          transform: translateX(-12px);
                        }
                        to {
                          opacity: 1;
                          transform: translateX(0);
                        }
                      }
                      @keyframes wave {
                        0%, 100% {
                          transform: translateY(0);
                          opacity: 1;
                        }
                        50% {
                          transform: translateY(-4px);
                          opacity: 0.4;
                        }
                      }
                    `}
                  </style>
                </div>
              )}

              <ReactMarkdown remarkPlugins={[remarkGfm]}>{message}</ReactMarkdown>
              {sources && sources.length > 0 && (
                <div className="sources-container">
                  <h4>관련 문서</h4>
                  <ul>
                    {sources.map((source, i) => (
                      <li key={i}>
                        <a href={source.source} target="_blank" rel="noopener noreferrer">
                          {source.title}
                        </a>
                        <p>소유자: {source.owner} - 최근 {new Date(source.modifiedTime).toLocaleString()} 수정</p>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          ) : (
            message
          )}
        </div>
        {type === 'bot' && (
          <div className="message-actions">
            <button
              onClick={handleCopyMessage}
              className="action-btn copy-btn"
              title={copied ? '복사됨!' : '메시지 복사'}
            >
              {copied ? <CheckCircle size={14} /> : <Copy size={14} />}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default ChatMessage;