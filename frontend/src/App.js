import React from 'react';
import { AuthProvider, useAuth } from './context';
import Auth from './components/Auth';
import Dashboard from './components/Dashboard';
import './App.css';

function AppContent() {
    const { user, isLoading } = useAuth();

    if (isLoading) {
        return (
            <div className="App loading">
                <div className="loading-container">
                    <div className="loading-spinner">🛡️</div>
                    <p>Loading InsuraGenie...</p>
                </div>
            </div>
        );
    }

    return (
        <div className="App">
            {user ? <Dashboard /> : <Auth />}
        </div>
    );
}

function App() {
    return (
        <AuthProvider>
            <AppContent />
        </AuthProvider>
    );
}

export default App;
