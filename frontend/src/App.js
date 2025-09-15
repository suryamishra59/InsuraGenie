import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context';
import { LoginPage, DashboardPage, NotFoundPage } from './pages';
import PrivateRoute from './components/PrivateRoute';
import './App.css';

function AppRoutes() {
    const { user } = useAuth();

    return (
        <Routes>
            {/* Redirect root to appropriate page */}
            <Route 
                path="/" 
                element={
                    <Navigate 
                        to={user ? "/dashboard" : "/login"} 
                        replace 
                    />
                } 
            />
            
            {/* Public routes */}
            <Route path="/login" element={<LoginPage />} />
            
            {/* Protected routes */}
            <Route 
                path="/dashboard" 
                element={
                    <PrivateRoute>
                        <DashboardPage />
                    </PrivateRoute>
                } 
            />
            
            {/* Catch-all route for 404 */}
            <Route path="*" element={<NotFoundPage />} />
        </Routes>
    );
}

function App() {
    return (
        <AuthProvider>
            <Router>
                <div className="App">
                    <AppRoutes />
                </div>
            </Router>
        </AuthProvider>
    );
}

export default App;
