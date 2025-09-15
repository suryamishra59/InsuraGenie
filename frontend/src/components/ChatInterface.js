import React, { useState, useEffect, useRef } from 'react';
import { useAuthContext } from '../context';
import apiService from '../services/api';
import './ChatInterface.css';

const ChatInterface = ({ sessionId, onToggleSidebar }) => {
    const { user } = useAuthContext();
    const [messages, setMessages] = useState([]);
    const [inputValue, setInputValue] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');
    const messagesEndRef = useRef(null);
    const textareaRef = useRef(null);

    const loadMessages = async (sessionId) => {
        if (!sessionId) return;

        try {
            setError('');
            const response = await apiService.get(`/api/history?session_id=${sessionId}`);
            setMessages(response.conversations || []);
        } catch (error) {
            console.error('Error loading messages:', error);
            setError('Failed to load messages');
        }
    };

    useEffect(() => {
        // Clear messages when session changes
        setMessages([]);
        
        // Only load messages if we're switching to an existing session
        // Don't load for new sessions (they should start empty)
        if (sessionId) {
            loadMessages(sessionId);
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [sessionId]);

    useEffect(() => {
        // Auto-scroll to bottom when new messages arrive
        scrollToBottom();
    }, [messages]);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!inputValue.trim() || isLoading) return;

        const userMessage = {
            id: `msg_${Date.now()}`,
            role: 'user',
            content: inputValue.trim(),
            timestamp: new Date().toISOString()
        };

        // Add user message immediately
        setMessages(prev => [...prev, userMessage]);
        setInputValue('');
        setIsLoading(true);
        setError('');

        try {
            // Send message to backend
            const response = await apiService.post('/api/chat', {
                query: userMessage.content,
                session_id: sessionId,
                timestamp: userMessage.timestamp
            });

            // Add AI response
            const aiMessage = {
                id: `msg_${Date.now()}_ai`,
                role: 'assistant',
                content: response.response || 'I apologize, but I couldn\'t generate a response.',
                timestamp: new Date().toISOString(),
                metadata: response.metadata
            };

            setMessages(prev => [...prev, aiMessage]);
        } catch (error) {
            console.error('Error sending message:', error);
            setError('Failed to send message. Please try again.');

            // Add error message
            const errorMessage = {
                id: `msg_${Date.now()}_error`,
                role: 'assistant',
                content: 'I apologize, but I\'m having trouble responding right now. Please try again.',
                timestamp: new Date().toISOString(),
                isError: true
            };

            setMessages(prev => [...prev, errorMessage]);
        } finally {
            setIsLoading(false);
        }
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit(e);
        }
    };

    const handleInputChange = (e) => {
        setInputValue(e.target.value);

        // Auto-resize textarea
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
        }
    };

    const formatTime = (timestamp) => {
        return new Date(timestamp).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    const renderMessage = (message) => {
        const isError = message.isError;

        // Handle history messages (have question/answer structure)
        if (message.question && message.answer) {
            return (
                <>
                    <div key={message.id} className={`message user`}>
                        <div className="message-avatar">
                            <span className="user-avatar">
                                {user?.username?.charAt(0)?.toUpperCase() || 'U'}
                            </span>
                        </div>
                        <div className="message-content">
                            <div className="message-header">
                                <span className="message-author">
                                    {user?.username || 'You'}
                                </span>
                                <span className="message-time">
                                    {formatTime(message.timestamp)}
                                </span>
                            </div>
                            <div className="message-text">
                                {message.question}
                            </div>
                        </div>
                    </div>
                    <div key={`answer-${message.id}`} className={`message assistant ${isError ? 'error' : ''}`}>
                        <div className="message-avatar">
                            <span className="ai-avatar">🛡️</span>
                        </div>
                        <div className="message-content">
                            <div className="message-header">
                                <span className="message-author">
                                    InsuraGenie
                                </span>
                                <span className="message-time">
                                    {formatTime(message.timestamp)}
                                </span>
                            </div>
                            <div className="message-text">
                                {message.answer}
                            </div>
                        </div>
                    </div>
                </>
            );
        }

        // Handle real-time messages (have role/content structure)
        const isUser = message.role === 'user';
        return (
            <div key={message.id} className={`message ${isUser ? 'user' : 'assistant'} ${isError ? 'error' : ''}`}>
                <div className="message-avatar">
                    {isUser ? (
                        <span className="user-avatar">
                            {user?.username?.charAt(0)?.toUpperCase() || 'U'}
                        </span>
                    ) : (
                        <span className="ai-avatar">🛡️</span>
                    )}
                </div>
                <div className="message-content">
                    <div className="message-header">
                        <span className="message-author">
                            {isUser ? (user?.username || 'You') : 'InsuraGenie'}
                        </span>
                        <span className="message-time">
                            {formatTime(message.timestamp)}
                        </span>
                    </div>
                    <div className="message-text">
                        {message.content}
                    </div>
                </div>
            </div>
        );
    };

    return (
        <div className="chat-interface">
            {/* Header */}
            <div className="chat-header">
                <button className="sidebar-toggle" onClick={onToggleSidebar}>
                    <span className="hamburger">☰</span>
                </button>
                <div className="chat-title">
                    <h1>InsuraGenie Assistant</h1>
                    <p>Your AI-powered insurance helper</p>
                </div>
            </div>

            {/* Messages Area */}
            <div className="messages-container">
                {messages.length === 0 ? (
                    <div className="welcome-screen">
                        <div className="welcome-content">
                            <div className="welcome-icon">🛡️</div>
                            <h2>Welcome to InsuraGenie!</h2>
                            <p>I'm here to help you with all your insurance questions and needs.</p>
                            <div className="example-prompts">
                                <div className="example-prompt" onClick={() => setInputValue("What types of insurance do you offer?")}>
                                    "What types of insurance do you offer?"
                                </div>
                                <div className="example-prompt" onClick={() => setInputValue("Help me understand my policy coverage")}>
                                    "Help me understand my policy coverage"
                                </div>
                                <div className="example-prompt" onClick={() => setInputValue("I need to file a claim")}>
                                    "I need to file a claim"
                                </div>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="messages-list">
                        {messages.map(renderMessage)}
                        {isLoading && (
                            <div className="message assistant loading">
                                <div className="message-avatar">
                                    <span className="ai-avatar">🛡️</span>
                                </div>
                                <div className="message-content">
                                    <div className="typing-indicator">
                                        <span></span>
                                        <span></span>
                                        <span></span>
                                    </div>
                                </div>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>
                )}
            </div>

            {/* Error Display */}
            {error && (
                <div className="error-banner">
                    <span className="error-icon">⚠️</span>
                    <span className="error-text">{error}</span>
                    <button className="error-close" onClick={() => setError('')}>✕</button>
                </div>
            )}

            {/* Input Area */}
            <div className="input-container">
                <form onSubmit={handleSubmit} className="input-form">
                    <div className="input-wrapper">
                        <textarea
                            ref={textareaRef}
                            value={inputValue}
                            onChange={handleInputChange}
                            onKeyDown={handleKeyDown}
                            placeholder={sessionId ? "Ask me anything about insurance..." : "Start a new chat to begin asking questions..."}
                            className="message-input"
                            rows="1"
                            disabled={!sessionId || isLoading}
                        />
                        <button
                            type="submit"
                            className="send-button"
                            disabled={!inputValue.trim() || !sessionId || isLoading}
                        >
                            <span className="send-icon">↗️</span>
                        </button>
                    </div>
                </form>
                <div className="input-footer">
                    <small>InsuraGenie can make mistakes. Consider checking important information.</small>
                </div>
            </div>
        </div>
    );
};

export default ChatInterface;
