import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuthContext } from '../context';
import './LoginPage.css';

const LoginPage = () => {
    const { user, isLoading, error, login, register, clearError } = useAuthContext();
    const navigate = useNavigate();
    const location = useLocation();
    
    const [isLogin, setIsLogin] = useState(true);
    const [localError, setLocalError] = useState('');
    const [formData, setFormData] = useState({
        username: '',
        email: '',
        password: '',
        confirmPassword: '',
        // Profile fields
        first_name: '',
        last_name: '',
        phone: '',
        address: '',
        date_of_birth: '',
        occupation: ''
    });

    // Redirect to dashboard if already authenticated
    useEffect(() => {
        if (user) {
            const from = location.state?.from?.pathname || '/dashboard';
            navigate(from, { replace: true });
        }
    }, [user, navigate, location]);

    const handleInputChange = (e) => {
        setFormData({
            ...formData,
            [e.target.name]: e.target.value
        });
        // Clear both local and context errors when user starts typing
        if (error) clearError();
        if (localError) setLocalError('');
    };

    const validateForm = () => {
        if (!isLogin) {
            if (formData.password !== formData.confirmPassword) {
                setLocalError('Passwords do not match');
                return false;
            }
            if (formData.password.length < 6) {
                setLocalError('Password must be at least 6 characters long');
                return false;
            }
            if (!formData.username || !formData.email || !formData.first_name || !formData.last_name) {
                setLocalError('Please fill in all required fields');
                return false;
            }
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(formData.email)) {
                setLocalError('Please enter a valid email address');
                return false;
            }
        } else {
            if (!formData.username || !formData.password) {
                setLocalError('Please enter both username and password');
                return false;
            }
        }
        setLocalError('');
        return true;
    };

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!validateForm()) {
            return;
        }

        clearError();

        try {
            if (isLogin) {
                // Login
                const credentials = {
                    username: formData.username,
                    password: formData.password
                };
                await login(credentials);
                console.log('Login successful');
                // Navigation handled by useEffect above
            } else {
                const userData = {
                    username: formData.username,
                    email: formData.email,
                    password: formData.password,
                    profile: {
                        first_name: formData.first_name,
                        last_name: formData.last_name,
                        phone: formData.phone,
                        address: formData.address,
                        date_of_birth: formData.date_of_birth,
                        occupation: formData.occupation
                    }
                };
                await register(userData);
                console.log('Registration successful');
                // Switch to login form after successful registration
                setIsLogin(true);
                setFormData({
                    username: formData.username,
                    email: '',
                    password: '',
                    confirmPassword: '',
                    first_name: '',
                    last_name: '',
                    phone: '',
                    address: '',
                    date_of_birth: '',
                    occupation: ''
                });
            }
        } catch (error) {
            console.error('Authentication error:', error);
        }
    };

    const toggleForm = () => {
        setIsLogin(!isLogin);
        setLocalError('');
        clearError();
        setFormData({
            username: '',
            email: '',
            password: '',
            confirmPassword: '',
            // Profile fields
            first_name: '',
            last_name: '',
            phone: '',
            address: '',
            date_of_birth: '',
            occupation: ''
        });
    };

    return (
        <div className="login-page">
            <div className="auth-container">
                <div className="auth-wrapper">
                    <div className="auth-card">
                        <div className="auth-header">
                            <h1 className="auth-title">InsuraGenie</h1>
                            <p className="auth-subtitle">Your AI Insurance Assistant</p>
                        </div>

                        <div className="form-toggle">
                            <button
                                className={`toggle-btn ${isLogin ? 'active' : ''}`}
                                onClick={() => setIsLogin(true)}
                            >
                                Login
                            </button>
                            <button
                                className={`toggle-btn ${!isLogin ? 'active' : ''}`}
                                onClick={() => setIsLogin(false)}
                            >
                                Register
                            </button>
                            <div className={`toggle-slider ${isLogin ? 'left' : 'right'}`}></div>
                        </div>

                        <form className="auth-form" onSubmit={handleSubmit}>
                            {(error || localError) && (
                                <div className="error-message">
                                    {error || localError}
                                </div>
                            )}

                            <div className={`form-container ${isLogin ? 'login-mode' : 'register-mode'}`}>

                                {/* Login Form */}
                                <div className="form-section login-form">
                                    <div className="input-group">
                                        <input
                                            type="text"
                                            name="username"
                                            placeholder="Username"
                                            value={formData.username}
                                            onChange={handleInputChange}
                                            required={isLogin}
                                        />
                                        <i className="input-icon">👤</i>
                                    </div>

                                    <div className="input-group">
                                        <input
                                            type="password"
                                            name="password"
                                            placeholder="Password"
                                            value={formData.password}
                                            onChange={handleInputChange}
                                            required={isLogin}
                                        />
                                        <i className="input-icon">🔒</i>
                                    </div>

                                    <div className="forgot-password">
                                        <a href="#forgot">Forgot Password?</a>
                                    </div>
                                </div>

                                {/* Registration Form */}
                                <div className="form-section register-form">
                                    <div className="input-group">
                                        <input
                                            type="text"
                                            name="username"
                                            placeholder="Username"
                                            value={formData.username}
                                            onChange={handleInputChange}
                                            required={!isLogin}
                                        />
                                        <i className="input-icon">👤</i>
                                    </div>

                                    <div className="input-group">
                                        <input
                                            type="email"
                                            name="email"
                                            placeholder="Email"
                                            value={formData.email}
                                            onChange={handleInputChange}
                                            required={!isLogin}
                                        />
                                        <i className="input-icon">📧</i>
                                    </div>

                                    <div className="input-row">
                                        <div className="input-group">
                                            <input
                                                type="text"
                                                name="first_name"
                                                placeholder="First Name"
                                                value={formData.first_name}
                                                onChange={handleInputChange}
                                                required={!isLogin}
                                            />
                                            <i className="input-icon">👥</i>
                                        </div>

                                        <div className="input-group">
                                            <input
                                                type="text"
                                                name="last_name"
                                                placeholder="Last Name"
                                                value={formData.last_name}
                                                onChange={handleInputChange}
                                                required={!isLogin}
                                            />
                                            <i className="input-icon">👥</i>
                                        </div>
                                    </div>

                                    <div className="input-group">
                                        <input
                                            type="tel"
                                            name="phone"
                                            placeholder="Phone Number"
                                            value={formData.phone}
                                            onChange={handleInputChange}
                                            required={!isLogin}
                                        />
                                        <i className="input-icon">📞</i>
                                    </div>

                                    <div className="input-group">
                                        <input
                                            type="text"
                                            name="address"
                                            placeholder="Address"
                                            value={formData.address}
                                            onChange={handleInputChange}
                                            required={!isLogin}
                                        />
                                        <i className="input-icon">🏠</i>
                                    </div>

                                    <div className="input-row">
                                        <div className="input-group">
                                            <input
                                                type="date"
                                                name="date_of_birth"
                                                placeholder="Date of Birth"
                                                value={formData.date_of_birth}
                                                onChange={handleInputChange}
                                                required={!isLogin}
                                            />
                                            <i className="input-icon">📅</i>
                                        </div>

                                        <div className="input-group">
                                            <input
                                                type="text"
                                                name="occupation"
                                                placeholder="Occupation"
                                                value={formData.occupation}
                                                onChange={handleInputChange}
                                                required={!isLogin}
                                            />
                                            <i className="input-icon">💼</i>
                                        </div>
                                    </div>

                                    <div className="input-group">
                                        <input
                                            type="password"
                                            name="password"
                                            placeholder="Password"
                                            value={formData.password}
                                            onChange={handleInputChange}
                                            required={!isLogin}
                                        />
                                        <i className="input-icon">🔒</i>
                                    </div>

                                    <div className="input-group">
                                        <input
                                            type="password"
                                            name="confirmPassword"
                                            placeholder="Confirm Password"
                                            value={formData.confirmPassword}
                                            onChange={handleInputChange}
                                            required={!isLogin}
                                        />
                                        <i className="input-icon">🔒</i>
                                    </div>
                                </div>
                            </div>

                            <button type="submit" className="auth-submit-btn" disabled={isLoading}>
                                {isLoading ? (
                                    <>
                                        <span className="spinner"></span>
                                        {isLogin ? 'Signing In...' : 'Creating Account...'}
                                    </>
                                ) : (
                                    isLogin ? 'Login' : 'Register'
                                )}
                            </button>
                        </form>

                        <div className="auth-footer">
                            <p>
                                {isLogin ? "Don't have an account?" : "Already have an account?"}{' '}
                                <span className="toggle-link" onClick={toggleForm}>
                                    {isLogin ? 'Sign up here' : 'Sign in here'}
                                </span>
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default LoginPage;
