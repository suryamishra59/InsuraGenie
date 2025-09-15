import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context';

const PrivateRoute = ({ children }) => {
    const { user, isLoading } = useAuth();
    const location = useLocation();

    // Show loading spinner while checking authentication
    if (isLoading) {
        return (
            <div className="private-route-loading">
                <div className="loading-container">
                    <div className="loading-spinner">🛡️</div>
                    <p>Loading InsuraGenie...</p>
                </div>
            </div>
        );
    }

    // If not authenticated, redirect to login with the attempted location
    if (!user) {
        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    // If authenticated, render the protected component
    return children;
};

export default PrivateRoute;
