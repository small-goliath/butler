import React, { useEffect } from 'react';
import { CheckCircle, X, AlertCircle, Info } from 'react-feather';

interface ToastProps {
  message: string;
  type: 'success' | 'error' | 'info';
  isVisible: boolean;
  onClose: () => void;
  duration?: number;
}

const Toast = ({ message, type, isVisible, onClose, duration = 4000 }: ToastProps) => {
  useEffect(() => {
    if (isVisible && duration > 0) {
      const timer = setTimeout(onClose, duration);
      return () => clearTimeout(timer);
    }
  }, [isVisible, duration, onClose]);

  if (!isVisible) return null;

  const iconMap = {
    success: CheckCircle,
    error: AlertCircle,
    info: Info
  };

  const Icon = iconMap[type];

  return (
    <div className={`toast toast-${type}`}>
      <div className="toast-content">
        <Icon size={20} className="toast-icon" />
        <span className="toast-message">{message}</span>
      </div>
      <button onClick={onClose} className="toast-close">
        <X size={16} />
      </button>
    </div>
  );
};

export default Toast;