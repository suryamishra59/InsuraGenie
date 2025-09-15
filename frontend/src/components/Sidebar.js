import React, { useState } from 'react';
import { useAuthContext } from '../context';
import apiService from '../services/api';
import './Sidebar.css';

const Sidebar = ({ 
    sessions, 
    currentSessionId, 
    onSelectSession, 
    onNewSession, 
    onDeleteSession,
    isCollapsed, 
    onToggle,
    loading
}) => {
    const { user, logout } = useAuthContext();
    const [showUpload, setShowUpload] = useState(false);
    const [isUploading, setIsUploading] = useState(false);
    const [uploadError, setUploadError] = useState('');
    const [uploadSuccess, setUploadSuccess] = useState('');

    const handleLogout = () => {
        logout();
    };

    const handleFileUpload = async (event) => {
        const file = event.target.files[0];
        if (!file) return;

        // Validate file type
        if (file.type !== 'application/pdf') {
            setUploadError('Please select a PDF file');
            return;
        }

        // Validate file size (10MB limit)
        if (file.size > 10 * 1024 * 1024) {
            setUploadError('File size must be less than 10MB');
            return;
        }

        setIsUploading(true);
        setUploadError('');
        setUploadSuccess('');

        try {
            const formData = new FormData();
            formData.append('file', file);

            await apiService.uploadDocument(formData);
            
            setUploadSuccess('PDF uploaded successfully!');
            setShowUpload(false);
            
            // Clear the file input
            event.target.value = '';
            
            // Hide success message after 3 seconds
            setTimeout(() => setUploadSuccess(''), 3000);
        } catch (error) {
            console.error('Upload error:', error);
            setUploadError(error.message || 'Failed to upload PDF');
        } finally {
            setIsUploading(false);
        }
    };

    const formatSessionTitle = (session) => {
        // For sessions from backend, we don't have messages in the session object
        // The title will be generated based on the first conversation in that session
        return `Chat ${session.id}`;
    };

    const formatDate = (dateString) => {
        const date = new Date(dateString);
        const now = new Date();
        const diffTime = Math.abs(now - date);
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
        
        if (diffDays === 1) return 'Today';
        if (diffDays === 2) return 'Yesterday';
        if (diffDays <= 7) return `${diffDays} days ago`;
        return date.toLocaleDateString();
    };

    const handleDeleteSession = (e, sessionId) => {
        e.stopPropagation(); // Prevent session selection when clicking delete
        if (window.confirm('Are you sure you want to delete this chat session?')) {
            onDeleteSession(sessionId);
        }
    };

    return (
        <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            {/* Header */}
            <div className="sidebar-header">
                <div className="logo-section">
                    <div className="logo">
                        <span className="logo-icon">🛡️</span>
                        {!isCollapsed && (
                            <span className="logo-text">InsuraGenie</span>
                        )}
                    </div>
                </div>
                
                <button className="new-chat-btn" onClick={onNewSession} title="New Chat">
                    <i className="icon">➕</i>
                    {!isCollapsed && <span>New Chat</span>}
                </button>
            </div>

            {/* Sessions List */}
            <div className="sessions-container">
                <div className="sessions-list">
                    {loading ? (
                        <div className="sessions-loading">
                            <div className="loading-spinner">⟳</div>
                            <span>Loading sessions...</span>
                        </div>
                    ) : sessions.length === 0 ? (
                        <div className="no-sessions">
                            <div className="no-sessions-icon">💬</div>
                            <span>No chat sessions yet</span>
                            <small>Click "New Chat" to start</small>
                        </div>
                    ) : (
                        sessions.map((session) => (
                            <div
                                key={session.id}
                                className={`session-item ${currentSessionId === session.id ? 'active' : ''}`}
                                onClick={() => onSelectSession(session.id)}
                            >
                                <div className="session-content">
                                    <div className="session-icon">💬</div>
                                    {!isCollapsed && (
                                        <div className="session-details">
                                            <div className="session-title">
                                                {formatSessionTitle(session)}
                                            </div>
                                            <div className="session-date">
                                                {formatDate(session.created_at)}
                                            </div>
                                            {session.conversation_count > 0 && (
                                                <div className="session-count">
                                                    {session.conversation_count} messages
                                                </div>
                                            )}
                                        </div>
                                    )}
                                </div>
                                {!isCollapsed && (
                                    <div className="session-actions">
                                        <button 
                                            className="action-btn delete-btn" 
                                            onClick={(e) => handleDeleteSession(e, session.id)}
                                            title="Delete Session"
                                        >
                                            🗑️
                                        </button>
                                    </div>
                                )}
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Bottom Actions */}
            <div className="sidebar-footer">
                {/* Upload PDF Button */}
                <button 
                    className="footer-btn upload-btn" 
                    onClick={() => setShowUpload(!showUpload)}
                    title="Upload PDF"
                >
                    <i className="icon">📄</i>
                    {!isCollapsed && <span>Upload PDF</span>}
                </button>

                {/* Upload Modal */}
                {showUpload && (
                    <div className="upload-modal">
                        <div className="upload-content">
                            <div className="upload-header">
                                <h3>Upload PDF Document</h3>
                                <button 
                                    className="close-btn" 
                                    onClick={() => {
                                        setShowUpload(false);
                                        setUploadError('');
                                        setUploadSuccess('');
                                    }}
                                >
                                    ✕
                                </button>
                            </div>
                            <div className="upload-body">
                                {uploadError && (
                                    <div className="upload-error">
                                        <span className="error-icon">⚠️</span>
                                        <span>{uploadError}</span>
                                    </div>
                                )}
                                {uploadSuccess && (
                                    <div className="upload-success">
                                        <span className="success-icon">✅</span>
                                        <span>{uploadSuccess}</span>
                                    </div>
                                )}
                                <div className="drop-zone">
                                    <input
                                        type="file"
                                        id="pdf-upload"
                                        accept=".pdf"
                                        className="file-input"
                                        onChange={handleFileUpload}
                                        disabled={isUploading}
                                    />
                                    <label htmlFor="pdf-upload" className={`drop-label ${isUploading ? 'uploading' : ''}`}>
                                        {isUploading ? (
                                            <>
                                                <div className="upload-spinner">⟳</div>
                                                <div className="drop-text">
                                                    <p>Uploading PDF...</p>
                                                    <small>Please wait...</small>
                                                </div>
                                            </>
                                        ) : (
                                            <>
                                                <div className="drop-icon">📁</div>
                                                <div className="drop-text">
                                                    <p>Click to select or drag & drop your PDF</p>
                                                    <small>Maximum file size: 10MB</small>
                                                </div>
                                            </>
                                        )}
                                    </label>
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                {/* User Profile */}
                <div className="user-profile">
                    <div className="user-avatar">
                        <span>{user?.username?.charAt(0)?.toUpperCase() || 'U'}</span>
                    </div>
                    {!isCollapsed && (
                        <div className="user-info">
                            <div className="username">{user?.username || 'User'}</div>
                            <div className="user-email">{user?.email}</div>
                        </div>
                    )}
                    <div className="user-actions">
                        <button 
                            className="action-btn logout-btn" 
                            onClick={handleLogout}
                            title="Logout"
                        >
                            <i className="icon">🚪</i>
                        </button>
                    </div>
                </div>

                {/* Collapse Toggle */}
                <button 
                    className="collapse-btn" 
                    onClick={onToggle}
                    title={isCollapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
                >
                    <i className={`icon ${isCollapsed ? '→' : '←'}`}>
                        {isCollapsed ? '→' : '←'}
                    </i>
                </button>
            </div>
        </div>
    );
};

export default Sidebar;
