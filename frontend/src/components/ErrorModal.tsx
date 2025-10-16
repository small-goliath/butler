import React from 'react';

interface ErrorModalProps {
  title: string;
  message: string;
  onClose: () => void;
}

const ErrorModal = ({ title, message, onClose }: ErrorModalProps) => {
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="error-modal-content" onClick={(e) => e.stopPropagation()}>
        <h3 className="error-modal-title">{title}</h3>
        <p className="modal-message">{message}</p>
        <button onClick={onClose} className="error-btn btn btn-primary">
          확인
        </button>
      </div>
    </div>
  );
};

export default ErrorModal;
