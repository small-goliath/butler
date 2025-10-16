import React from 'react';
import { Trash2, Download, RefreshCw } from 'react-feather';

interface ChatControlsProps {
  onClearChat: () => void;
  onExportChat: () => void;
  onRefresh: () => void;
  messageCount: number;
}

const ChatControls = ({ onClearChat, onExportChat, onRefresh, messageCount }: ChatControlsProps) => {
  return (
    <div className="chat-controls">
      <div className="chat-stats">
        <span className="message-count">{messageCount}개 메시지</span>
      </div>

      <div className="control-buttons">
        <button
          onClick={onRefresh}
          className="control-btn refresh-btn"
          title="새로고침"
        >
          <RefreshCw size={16} />
        </button>

        <button
          onClick={onExportChat}
          className="control-btn export-btn"
          title="채팅 내용 내보내기"
          disabled={messageCount === 0}
        >
          <Download size={16} />
        </button>

        <button
          onClick={onClearChat}
          className="control-btn clear-btn"
          title="채팅 기록 삭제"
          disabled={messageCount === 0}
        >
          <Trash2 size={16} />
        </button>
      </div>
    </div>
  );
};

export default ChatControls;