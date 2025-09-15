import React from 'react';
import { useAuthContext } from '../context';
import './Header.css';

const Header = ({ onToggleSidebar }) => {
    const { user, logout } = useAuthContext();

    const handleLogout = () => {
        logout();
    };

    return (
        <header className="dashboard-header">
            <div className="header-left">
                <button 
                    className="sidebar-toggle-btn"
                    onClick={onToggleSidebar}
                    aria-label="Toggle sidebar"
                >
                    <span className="hamburger-line"></span>
                    <span className="hamburger-line"></span>
                    <span className="hamburger-line"></span>
                </button>
                <h1 className="header-title">
                    <span className="header-icon">🛡️</span>
                    InsuraGenie
                </h1>
            </div>
            
            <div className="header-right">
                <div className="user-info">
                    <span className="user-avatar">
                        {user?.profile?.first_name?.[0]?.toUpperCase() || user?.username?.[0]?.toUpperCase() || '?'}
                    </span>
                    <span className="user-name">
                        {user?.profile?.first_name ? 
                            `${user.profile.first_name} ${user.profile.last_name}` : 
                            user?.username || 'User'}
                    </span>
                </div>
                <button 
                    className="logout-btn"
                    onClick={handleLogout}
                    title="Logout"
                >
                    <span className="logout-icon">🚪</span>
                    Logout
                </button>
            </div>
        </header>
    );
};

export default Header;
