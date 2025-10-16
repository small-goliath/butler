import { useEffect } from 'react';

const OAuthCallback = () => {
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const code = urlParams.get('code');
    const error = urlParams.get('error');

    if (error) {
      // 오류가 있는 경우 부모 창에 오류 메시지 전송
      if (window.opener) {
        window.opener.postMessage({
          type: 'GOOGLE_LOGIN_ERROR',
          error: error
        }, window.location.origin);
      }
    } else if (code) {
      // 인증 코드가 있는 경우 부모 창에 성공 메시지 전송
      if (window.opener) {
        window.opener.postMessage({
          type: 'GOOGLE_LOGIN_SUCCESS',
          code: code
        }, window.location.origin);
      }
    }

    // 팝업 창 닫기
    window.close();
  }, []);

  return (
    <div style={{
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      height: '100vh',
      fontSize: '18px'
    }}>
      Google 인증 처리 중...
    </div>
  );
};

export default OAuthCallback;