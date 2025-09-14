import React, { useState } from 'react';
import './Auth.css';

const Auth = () => {
    const [isLogin, setIsLogin] = useState(true);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');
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

    const handleInputChange = (e) => {
        setFormData({
            ...formData,
            [e.target.name]: e.target.value
        });
        // Clear error when user starts typing
        if (error) setError('');
    };

    const validateForm = () => {
        if (!isLogin) {
            // Registration validation
            if (formData.password !== formData.confirmPassword) {
                setError('Passwords do not match');
                return false;
            }
            if (formData.password.length < 6) {
                setError('Password must be at least 6 characters long');
                return false;
            }
            if (!formData.username || !formData.email || !formData.first_name || !formData.last_name) {
                setError('Please fill in all required fields');
                return false;
            }
            // Basic email validation
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(formData.email)) {
                setError('Please enter a valid email address');
                return false;
            }
        } else {
            // Login validation
            if (!formData.username || !formData.password) {
                setError('Please enter both username and password');
                return false;
            }
        }
        return true;
    };

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!validateForm()) {
            return;
        }

        setIsLoading(true);
        setError('');

        try {
            const baseURL = process.env.REACT_APP_API_URL || 'http://localhost:5000';
            const endpoint = isLogin ? '/auth/login' : '/auth/register';

            let requestData;

            if (isLogin) {
                requestData = {
                    username: formData.username,
                    password: formData.password
                };
            } else {
                requestData = {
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
            }

            const response = await fetch(`${baseURL}${endpoint}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData),
            });

            const data = await response.json();

            if (response.ok) {
                console.log('Success:', data);

                if (isLogin) {
                    // Store token and user info
                    localStorage.setItem('access_token', data.access_token);
                    localStorage.setItem('user', JSON.stringify(data.user));
                    console.log('Login successful:', data.user);
                    // Here you would typically redirect to the main app
                } else {
                    console.log('Registration successful:', data.user);
                    // Automatically switch to login form after successful registration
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
            } else {
                setError(data.error || 'Something went wrong');
            }
        } catch (error) {
            console.error('Error:', error);
            setError('Network error. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    const toggleForm = () => {
        setIsLogin(!isLogin);
        setError('');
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
                        {error && (
                            <div className="error-message">
                                {error}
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
                                        required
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
                                        required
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
                                        required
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
                                        required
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
                                            required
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
                                            required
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
                                        required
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
                                        required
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
                                            required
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
                                            required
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
                                        required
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
                                        required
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
    );
};

export default Auth;
