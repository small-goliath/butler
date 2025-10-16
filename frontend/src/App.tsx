import axios from 'axios';
import { useEffect, useRef, useState } from 'react';
import { LogOut, Send, Settings } from 'react-feather';
import './App.css';
import ChatControls from './components/ChatControls';
import ChatMessage from './components/ChatMessage';
import ErrorModal from './components/ErrorModal';
import LoadingSpinner from './components/LoadingSpinner';
import OAuthCallback from './components/OAuthCallback';
import SettingsModal from './components/SettingsModal';
import Toast from './components/Toast';

// --- Interfaces ---
interface Source {
  source: string;
  title: string;
  owner: string;
  full_path: string;
  modifiedTime: string;
}

interface ChatMessage {
  type: 'user' | 'bot';
  message: string;
  sources?: Source[];
  thoughts?: ThoughtStep[];
}

interface ThoughtStep {
  type: 'thought';
  content: string;
}

// --- Functions ---
const getBackendHost = () => {
  return (window as any).VITE_BACKEND_HOST || 'http://localhost:8000';
};

const getAllowEmailDomain = () => {
  return (window as any).ALLOW_EMAIL_DOMAIN || 'gmail.com';
};

// --- Components ---
const AppHeader = ({ onLogout, onOpenSettings }: { onLogout: () => void; onOpenSettings: () => void }) => (
  <header className="app-header">
    <div className="d-flex align-items-center">
      <img src="/logo.svg" alt="logo" className="logo" />
    </div>
    <div className="header-actions">
      <button onClick={onOpenSettings} className="settings-btn" title="설정">
        <Settings size={18} />
      </button>
      <button onClick={onLogout} className="btn btn-outline-light btn-sm logout-button">
        <LogOut size={16} />
        <span className="ms-2">Logout</span>
      </button>
    </div>
  </header>
);

const ChatHistory = ({ chatHistory, loading }: { chatHistory: ChatMessage[], loading: boolean }) => {
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory, loading]);

  return (
    <div className="chat-history">
      {chatHistory.map((item, index) => (
        <ChatMessage
          key={index}
          type={item.type}
          message={item.message}
          sources={item.sources}
          thoughts={item.thoughts}
        />
      ))}
      {loading && (
        <div className="message bot">
          <div className="content typing">
            <LoadingSpinner size="small" message="답변을 생성하고 있습니다..." />
          </div>
        </div>
      )}
      <div ref={chatEndRef} />
    </div>
  );
};

const MessageInput = ({
  question,
  setQuestion,
  handleSubmit,
  loading,
  onFileUpload,
  attachedFile,
  onRemoveAttachment,
}: {
  question: string;
  setQuestion: (question: string) => void;
  handleSubmit: (e: React.FormEvent<HTMLFormElement>) => void;
  loading: boolean;
  onFileUpload: (file: File) => void;
  attachedFile: { name: string; size: number } | null;
  onRemoveAttachment: () => void;
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!loading && question.trim()) {
        handleSubmit(e as any);
      }
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setQuestion(e.target.value);

    // Auto-resize textarea
    if (textareaRef.current) {
      textareaRef.current.style.height = '44px';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 120)}px`;
    }
  };

  const handleFileClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      onFileUpload(file);
      // Reset input
      e.target.value = '';
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <>
      {/* 첨부 파일 표시 */}
      {attachedFile && (
        <div
          style={{
            padding: '12px 16px',
            marginBottom: '8px',
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            borderRadius: '12px',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            boxShadow: '0 2px 8px rgba(102, 126, 234, 0.2)',
            animation: 'slideInUp 0.3s ease-out'
          }}
        >
          <div
            style={{
              width: '36px',
              height: '36px',
              borderRadius: '8px',
              background: 'rgba(255, 255, 255, 0.2)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'white'
            }}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" />
              <polyline points="13 2 13 9 20 9" />
            </svg>
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div
              style={{
                color: 'white',
                fontSize: '0.875rem',
                fontWeight: '500',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap'
              }}
            >
              {attachedFile.name}
            </div>
            <div style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '0.75rem' }}>
              {formatFileSize(attachedFile.size)}
            </div>
          </div>
          <button
            type="button"
            onClick={onRemoveAttachment}
            style={{
              background: 'rgba(255, 255, 255, 0.2)',
              border: 'none',
              borderRadius: '6px',
              padding: '6px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'background 0.2s'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'rgba(255, 255, 255, 0.3)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'rgba(255, 255, 255, 0.2)';
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
      )}

      <form onSubmit={handleSubmit} className="message-input-form">
        <div className="input-group">
          <button
            type="button"
            className="btn btn-light"
            onClick={handleFileClick}
            disabled={loading}
            title="파일 첨부"
            style={{
              borderRadius: '8px 0 0 8px',
              borderRight: 'none',
              padding: '0 12px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: attachedFile ? '#e9d5ff' : undefined
            }}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke={attachedFile ? '#8b5cf6' : 'currentColor'} strokeWidth="2">
              <path d="M21.44 11.05l-9.19 9.19a6 6 0 01-8.49-8.49l9.19-9.19a4 4 0 015.66 5.66l-9.2 9.19a2 2 0 01-2.83-2.83l8.49-8.48" />
            </svg>
          </button>
          <input
            ref={fileInputRef}
            type="file"
            onChange={handleFileChange}
            style={{ display: 'none' }}
          />
          <textarea
            ref={textareaRef}
            className="form-control"
            placeholder="질문을 입력하세요."
            value={question}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            disabled={loading}
            aria-label="Question Input"
            rows={1}
            style={{
              minHeight: '44px',
              maxHeight: '120px',
              resize: 'none',
              overflow: 'auto',
              borderRadius: '0'
            }}
          />
          <button className="btn btn-primary" type="submit" disabled={loading || !question.trim()}>
            {loading ? '분석 중...' : <><Send size={18} /> <span>전송</span></>}
          </button>
        </div>
      </form>
      <div className="input-hints">
        <div className="shortcut-hint">
          <kbd>Enter</kbd> 전송
        </div>
        <div className="shortcut-hint">
          <kbd>Shift</kbd> + <kbd>Enter</kbd> 줄바꿈
        </div>
      </div>
    </>
  );
};

const LoginPage = ({ onLoginSuccess }: { onLoginSuccess: (token: string) => void }) => {
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleGoogleLogin = async () => {
    setIsLoading(true);
    try {
      // Google OAuth URL 생성 요청
      const response = await axios.post(`${getBackendHost()}/api/auth/google-oauth-url`);
      const { authorization_url } = response.data;

      // 팝업으로 Google 로그인 페이지 열기
      const popup = window.open(
        authorization_url,
        'google-login',
        'width=500,height=600,scrollbars=yes,resizable=yes'
      );

      // 팝업에서 콜백 메시지 기다리기
      let messageHandled = false;
      const handleMessage = async (event: MessageEvent) => {
        if (event.origin !== window.location.origin || messageHandled) return;

        if (event.data.type === 'GOOGLE_LOGIN_SUCCESS') {
          messageHandled = true;
          popup?.close();
          window.removeEventListener('message', handleMessage);

          try {
            // 인증 코드를 백엔드로 전송하여 토큰 교환
            const tokenResponse = await axios.post(`${getBackendHost()}/api/auth/google-callback`, {
              authorization_code: event.data.code,
            });

            onLoginSuccess(tokenResponse.data.access_token);
          } catch (error) {
            console.error("토큰 교환 실패:", error);
            if (axios.isAxiosError(error) && error.response) {
              setError(error.response.data.detail || "토큰 교환 중 오류가 발생했습니다.");
            } else {
              setError("로그인 처리 중 오류가 발생했습니다.");
            }
            setIsLoading(false);
          }
        } else if (event.data.type === 'GOOGLE_LOGIN_ERROR') {
          messageHandled = true;
          popup?.close();
          window.removeEventListener('message', handleMessage);
          throw new Error(event.data.error || 'Google 로그인에 실패했습니다.');
        }
      };

      window.addEventListener('message', handleMessage);

      // 팝업이 닫힐 때 이벤트 리스너 제거
      // COOP 정책으로 인해 popup.closed 접근 시 에러가 발생할 수 있으므로 try-catch 처리
      const checkClosed = setInterval(() => {
        try {
          if (popup?.closed) {
            clearInterval(checkClosed);
            window.removeEventListener('message', handleMessage);
            if (!messageHandled) {
              setIsLoading(false);
            }
          }
        } catch (e) {
          // Cross-Origin-Opener-Policy 에러 무시
          // 팝업이 다른 origin으로 이동했을 때 발생
        }
      }, 1000);

    } catch (err) {
      console.error("Google login failed:", err);
      if (axios.isAxiosError(err) && err.response) {
        setError(err.response.data.detail || "로그인 중 오류가 발생했습니다.");
      } else {
        setError("Google 로그인에 실패했습니다. 다시 시도해주세요.");
      }
      setIsLoading(false);
    }
  };


  return (
    <div className="login-container">
      {error && (
        <ErrorModal
          title="로그인 실패"
          message={error}
          onClose={() => setError(null)}
        />
      )}
      <div className="login-box">
        <img src="/logo.svg" alt="logo" className="logo mb-4" />
        <h2 className="mb-4">butler 로그인</h2>
        <p className="text-muted mb-4" style={{ fontSize: '0.9rem' }}>
          {getAllowEmailDomain()} 계정으로만 로그인할 수 있습니다.
        </p>
        <button
          onClick={handleGoogleLogin}
          disabled={isLoading}
          style={{
            width: '100%',
            height: '50px',
            backgroundColor: '#fff',
            border: '1px solid #dadce0',
            borderRadius: '4px',
            color: '#3c4043',
            fontSize: '14px',
            fontWeight: 500,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '12px',
            cursor: isLoading ? 'default' : 'pointer',
            transition: 'all 0.2s',
            boxShadow: '0 1px 1px rgba(0,0,0,.04)',
            fontFamily: '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif'
          }}
          onMouseEnter={(e) => {
            if (!isLoading) {
              e.currentTarget.style.boxShadow = '0 1px 3px rgba(0,0,0,.1)';
              e.currentTarget.style.backgroundColor = '#f8f9fa';
            }
          }}
          onMouseLeave={(e) => {
            if (!isLoading) {
              e.currentTarget.style.boxShadow = '0 1px 1px rgba(0,0,0,.04)';
              e.currentTarget.style.backgroundColor = '#fff';
            }
          }}
        >
          {isLoading ? (
            <>로그인 중...</>
          ) : (
            <>
              <svg width="18" height="18" viewBox="0 0 24 24">
                <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/>
                <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
              </svg>
              Google로 로그인
            </>
          )}
        </button>
      </div>
    </div>
  );
};

function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('authToken'));
  const [question, setQuestion] = useState<string>('');
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info'; isVisible: boolean }>({
    message: '',
    type: 'info',
    isVisible: false
  });
  const [attachedFile, setAttachedFile] = useState<{ name: string; size: number; file: File } | null>(null);

  const handleLoginSuccess = (newToken: string) => {
    localStorage.setItem('authToken', newToken);
    setToken(newToken);
  };

  const handleLogout = () => {
    localStorage.removeItem('authToken');
    setToken(null);
  };

  const showToast = (message: string, type: 'success' | 'error' | 'info') => {
    setToast({ message, type, isVisible: true });
  };

  const hideToast = () => {
    setToast(prev => ({ ...prev, isVisible: false }));
  };

  const handleFileSelect = (file: File) => {
    // 파일 선택 시 로컬 상태에만 저장 (아직 업로드하지 않음)
    setAttachedFile({
      name: file.name,
      size: file.size,
      file: file
    });
    showToast(`파일이 첨부되었습니다: ${file.name}`, 'success');
  };

  const handleRemoveAttachment = () => {
    setAttachedFile(null);
    showToast('첨부 파일이 제거되었습니다.', 'info');
  };

  const handleSaveRedmineKey = async (apiKey: string) => {
    try {
      await axios.post(
        `${getBackendHost()}/api/redmine-api-key`,
        { api_key: apiKey },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      showToast('Redmine API 키가 성공적으로 저장되었습니다.', 'success');
      setIsSettingsOpen(false);
    } catch (err) {
      console.error('Error saving Redmine API key:', err);
      if (axios.isAxiosError(err) && err.response?.status === 401) {
        handleLogout();
        setError("세션이 만료되었습니다. 다시 로그인해주세요.");
      } else {
        showToast('Redmine API 키 저장에 실패했습니다.', 'error');
      }
    }
  };

  const handleSaveGitlabToken = async (gitlabToken: string) => {
    try {
      await axios.post(
        `${getBackendHost()}/api/gitlab-token`,
        { token: gitlabToken },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      showToast('GitLab Token이 성공적으로 저장되었습니다.', 'success');
      setIsSettingsOpen(false);
    } catch (err) {
      console.error('Error saving GitLab token:', err);
      if (axios.isAxiosError(err) && err.response?.status === 401) {
        handleLogout();
        setError("세션이 만료되었습니다. 다시 로그인해주세요.");
      } else {
        showToast('GitLab Token 저장에 실패했습니다.', 'error');
      }
    }
  };

  const handleClearChat = () => {
    if (window.confirm('채팅 기록을 모두 삭제하시겠습니까?')) {
      setChatHistory([]);
      showToast('채팅 기록이 삭제되었습니다.', 'info');
    }
  };

  const handleExportChat = () => {
    const chatText = chatHistory
      .map((msg) => `${msg.type === 'user' ? '사용자' : 'AI'}: ${msg.message}`)
      .join('\n\n');

    const blob = new Blob([chatText], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `chat-history-${new Date().toISOString().split('T')[0]}.txt`;
    a.click();
    URL.revokeObjectURL(url);

    showToast('채팅 내용이 내보내졌습니다.', 'success');
  };

  const handleRefresh = () => {
    window.location.reload();
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!question.trim() || !token) return;

    const currentQuestion = question;
    const currentFile = attachedFile;
    const newChatHistory: ChatMessage[] = [...chatHistory, { type: 'user', message: currentQuestion }];
    setChatHistory(newChatHistory);
    setQuestion('');
    setAttachedFile(null); // 전송 후 첨부 파일 초기화
    setLoading(true);

    try {
      // 항상 FormData로 전송 (파일이 있든 없든)
      const formData = new FormData();
      formData.append('question', currentQuestion);

      if (currentFile) {
        formData.append('file', currentFile.file);
      }

      const response = await fetch(`${getBackendHost()}/api/query-stream`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
          // Content-Type은 자동으로 설정됨 (multipart/form-data; boundary=...)
        },
        body: formData
      });

      if (!response.ok) {
        throw new Error('스트리밍 요청 실패');
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('스트림 리더를 가져올 수 없습니다.');
      }

      const thoughts: ThoughtStep[] = [];
      let finalAnswer = '';

      // 임시 봇 메시지 추가 (사고 과정을 실시간으로 표시)
      setChatHistory([...newChatHistory, { type: 'bot', message: '', thoughts: [] }]);

      let buffer = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = JSON.parse(line.substring(6));

            if (data.type === 'thought') {
              // 사고 과정 추가
              thoughts.push(data);
              setChatHistory([
                ...newChatHistory,
                { type: 'bot', message: finalAnswer || '', thoughts: [...thoughts] }
              ]);
            } else if (data.type === 'answer') {
              finalAnswer = data.content;
              setChatHistory([
                ...newChatHistory,
                { type: 'bot', message: finalAnswer, thoughts: [...thoughts] }
              ]);
              setLoading(false);
              showToast('답변이 성공적으로 생성되었습니다.', 'success');
            } else if (data.type === 'error') {
              setChatHistory([
                ...newChatHistory,
                { type: 'bot', message: data.content || '답변을 생성하지 못했습니다.', thoughts: [...thoughts] }
              ]);
              setLoading(false);
              showToast('답변 생성에 실패했습니다.', 'error');
            }
          }
        }
      }

    } catch (err) {
      console.error('Error fetching answer:', err);
      if (axios.isAxiosError(err) && err.response?.status === 401) {
        handleLogout();
        setError("세션이 만료되었습니다. 다시 로그인해주세요.");
      } else {
        setChatHistory([...newChatHistory, { type: 'bot', message: '답변을 생성하지 못했습니다. 관리자에게 문의해주세요.' }]);
        showToast('답변 생성에 실패했습니다. 다시 시도해주세요.', 'error');
      }
      setLoading(false);
    }
  };

  // OAuth 콜백 페이지 처리
  if (window.location.pathname === '/oauth/callback') {
    return <OAuthCallback />;
  }

  if (!token) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="app-container">
      {error && (
        <ErrorModal
          title="오류"
          message={error}
          onClose={() => setError(null)}
        />
      )}

      <Toast
        message={toast.message}
        type={toast.type}
        isVisible={toast.isVisible}
        onClose={hideToast}
      />

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSaveRedmineKey={handleSaveRedmineKey}
        onSaveGitlabToken={handleSaveGitlabToken}
      />

      <AppHeader
        onLogout={handleLogout}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />

      <ChatControls
        onClearChat={handleClearChat}
        onExportChat={handleExportChat}
        onRefresh={handleRefresh}
        messageCount={chatHistory.length}
      />

      <ChatHistory chatHistory={chatHistory} loading={loading} />

      <MessageInput
        question={question}
        setQuestion={setQuestion}
        handleSubmit={handleSubmit}
        loading={loading}
        onFileUpload={handleFileSelect}
        attachedFile={attachedFile}
        onRemoveAttachment={handleRemoveAttachment}
      />
    </div>
  );
}

export default App;

