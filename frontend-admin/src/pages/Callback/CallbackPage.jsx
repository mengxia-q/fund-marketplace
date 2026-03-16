import React, { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

const CallbackPage = () => {
  const navigate = useNavigate();

  // Since we're using JWT login instead of OAuth2, redirect to login
  useEffect(() => {
    navigate('/login');
  }, [navigate]);

  return (
    <div style={{
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      height: '100vh',
      flexDirection: 'column'
    }}>
      <div>Redirecting to login...</div>
      <div style={{ marginTop: '10px' }}>JWT authentication does not require callback page.</div>
    </div>
  );
};

export default CallbackPage;