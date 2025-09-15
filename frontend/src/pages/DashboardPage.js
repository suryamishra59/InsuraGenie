import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import Sidebar from '../components/Sidebar';
import ChatInterface from '../components/ChatInterface';
import Header from '../components/Header';
import './DashboardPage.css';

const DashboardPage = () => {
    const [currentSessionId, setCurrentSessionId] = useState(null);
    const [sessions, setSessions] = useState([]);
    const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    useEffect(() => {
        loadSessions();
    }, []);

    const loadSessions = async () => {
        try {
            setLoading(true);
            setError('');
            const response = await apiService.get('/api/sessions');
            setSessions(response.sessions || []);
            
            // If there are no sessions, don't auto-select any
            if (response.sessions && response.sessions.length > 0) {
                // Optionally auto-select the most recent session
                // setCurrentSessionId(response.sessions[0].id);
            }
        } catch (error) {
            console.error('Error loading sessions:', error);
            setError('Failed to load sessions');
            setSessions([]);
        } finally {
            setLoading(false);
        }
    };

    const createNewSession = async () => {
        try {
            setError('');
            const response = await apiService.post('/api/sessions', {});
            const newSession = response.session;
            
            // Add to sessions list
            setSessions(prev => [newSession, ...prev]);
            
            // Switch to new session
            setCurrentSessionId(newSession.id);
        } catch (error) {
            console.error('Error creating session:', error);
            setError('Failed to create new session');
        }
    };

    const selectSession = (sessionId) => {
        setCurrentSessionId(sessionId);
    };

    const deleteSession = async (sessionId) => {
        try {
            setError('');
            await apiService.delete(`/api/sessions/${sessionId}`);
            
            // Remove from sessions list
            setSessions(prev => prev.filter(s => s.id !== sessionId));
            
            // If deleted session was current, clear current session
            if (currentSessionId === sessionId) {
                setCurrentSessionId(null);
            }
        } catch (error) {
            console.error('Error deleting session:', error);
            setError('Failed to delete session');
        }
    };

    const toggleSidebar = () => {
        setIsSidebarCollapsed(!isSidebarCollapsed);
    };

    return (
        <div className="dashboard-page">
            <Header onToggleSidebar={toggleSidebar} />
            <div className="dashboard-content">
                {error && (
                    <div className="dashboard-error">
                        <span className="error-icon">⚠️</span>
                        <span>{error}</span>
                        <button onClick={() => setError('')}>✕</button>
                    </div>
                )}
                <Sidebar
                    sessions={sessions}
                    currentSessionId={currentSessionId}
                    onSelectSession={selectSession}
                    onNewSession={createNewSession}
                    onDeleteSession={deleteSession}
                    isCollapsed={isSidebarCollapsed}
                    onToggle={toggleSidebar}
                    loading={loading}
                />
                <div className={`main-content ${isSidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
                    <ChatInterface
                        sessionId={currentSessionId}
                        onToggleSidebar={toggleSidebar}
                    />
                </div>
            </div>
        </div>
    );
};

export default DashboardPage;
