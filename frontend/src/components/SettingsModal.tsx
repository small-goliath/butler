import { useState } from 'react';
import { Key, Settings, X, GitBranch } from 'react-feather';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSaveRedmineKey: (apiKey: string) => Promise<void>;
  onSaveGitlabToken: (token: string) => Promise<void>;
}

const SettingsModal = ({ isOpen, onClose, onSaveRedmineKey, onSaveGitlabToken }: SettingsModalProps) => {
  const [redmineApiKey, setRedmineApiKey] = useState('');
  const [gitlabToken, setGitlabToken] = useState('');
  const [isLoadingRedmine, setIsLoadingRedmine] = useState(false);
  const [isLoadingGitlab, setIsLoadingGitlab] = useState(false);

  if (!isOpen) return null;

  const handleSaveRedmine = async () => {
    if (!redmineApiKey.trim()) return;

    setIsLoadingRedmine(true);
    try {
      await onSaveRedmineKey(redmineApiKey.trim());
      setRedmineApiKey('');
    } finally {
      setIsLoadingRedmine(false);
    }
  };

  const handleSaveGitlab = async () => {
    if (!gitlabToken.trim()) return;

    setIsLoadingGitlab(true);
    try {
      await onSaveGitlabToken(gitlabToken.trim());
      setGitlabToken('');
    } finally {
      setIsLoadingGitlab(false);
    }
  };



  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="settings-modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="settings-header">
          <div className="settings-title">
            <Settings size={20} />
            <h2>설정</h2>
          </div>
          <button onClick={onClose} className="close-btn">
            <X size={20} />
          </button>
        </div>

        <div className="settings-content">
          <div className="setting-section">
            <div className="setting-header">
              <Key size={18} />
              <h3>Redmine API 키</h3>
            </div>
            <p className="setting-description">
              Redmine 이슈를 생성하고 관리하려면 개인 API 키를 입력해주세요.
            </p>
            <div className="setting-input-group">
              <input
                type="password"
                className="form-control"
                placeholder="Redmine API 키를 입력하세요"
                value={redmineApiKey}
                onChange={(e) => setRedmineApiKey(e.target.value)}
                disabled={isLoadingRedmine}
              />
              <button
                className="btn btn-primary"
                onClick={handleSaveRedmine}
                disabled={!redmineApiKey.trim() || isLoadingRedmine}
              >
                {isLoadingRedmine ? '저장 중...' : '저장'}
              </button>
            </div>
            <div className="setting-help">
              <strong>API 키 찾는 방법:</strong>
              <ol>
                <li>Redmine에 로그인</li>
                <li>&quot;내 계정&quot; 페이지로 이동</li>
                <li>오른쪽에서 &quot;API 액세스 키&quot; 섹션 확인</li>
                <li>&quot;표시&quot; 클릭하여 키 복사</li>
              </ol>
            </div>
          </div>

          <hr />

          <div className="setting-section">
            <div className="setting-header">
              <GitBranch size={18} />
              <h3>GitLab Personal Access Token</h3>
            </div>
            <p className="setting-description">
              GitLab 커밋 히스토리와 리포지토리 정보를 조회하려면 개인 액세스 토큰을 입력해주세요.
            </p>
            <div className="setting-input-group">
              <input
                type="password"
                className="form-control"
                placeholder="GitLab Personal Access Token을 입력하세요"
                value={gitlabToken}
                onChange={(e) => setGitlabToken(e.target.value)}
                disabled={isLoadingGitlab}
              />
              <button
                className="btn btn-primary"
                onClick={handleSaveGitlab}
                disabled={!gitlabToken.trim() || isLoadingGitlab}
              >
                {isLoadingGitlab ? '저장 중...' : '저장'}
              </button>
            </div>
            <div className="setting-help">
              <strong>Personal Access Token 생성 방법:</strong>
              <ol>
                <li>GitLab에 로그인</li>
                <li>Settings → Access Tokens 페이지로 이동</li>
                <li>&quot;Add new token&quot; 클릭</li>
                <li>Token name 입력 (예: &quot;butler&quot;)</li>
                <li>Scope에서 read_api 선택</li>
                <li>&quot;Create personal access token&quot; 클릭하여 생성</li>
                <li>생성된 토큰 복사 (한 번만 표시됩니다)</li>
              </ol>
            </div>
          </div>

          <div style={{
            backgroundColor: '#d1ecf1',
            color: '#0c5460',
            padding: '16px',
            borderRadius: '8px',
            marginTop: '20px',
            border: '1px solid #bee5eb'
          }}>
            <strong>ℹ️ Google Drive:</strong> Google Drive 접근을 위한 인증은 로그인 시 자동으로 처리됩니다.
            별도 설정이 필요하지 않습니다.
          </div>
        </div>

        <div className="settings-footer">
          <button onClick={onClose} className="btn btn-secondary">
            닫기
          </button>
        </div>
      </div>
    </div>
  );
};

export default SettingsModal;