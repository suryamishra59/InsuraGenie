import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context';
import './NotFoundPage.css';

const NotFoundPage = () => {
    const { user } = useAuth();
    const navigate = useNavigate();

    const handleGoHome = () => {
        navigate(user ? '/dashboard' : '/login');
    };

    return (
        <div className="not-found-page">
            <div className="not-found-container">
                <div className="not-found-content">
                    <div className="not-found-icon">🔍</div>
                    <h1 className="not-found-title">404</h1>
                    <h2 className="not-found-subtitle">Page Not Found</h2>
                    <p className="not-found-description">
                        The page you're looking for doesn't exist or has been moved.
                    </p>
                    <button 
                        className="go-home-btn"
                        onClick={handleGoHome}
                    >
                        <span className="home-icon">🏠</span>
                        Go to {user ? 'Dashboard' : 'Login'}
                    </button>
                </div>
            </div>
        </div>
    );
};

export default NotFoundPage;
