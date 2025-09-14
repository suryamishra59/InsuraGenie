import React, { useReducer, useEffect } from 'react';
import { AuthContext, AuthDispatchContext } from './AuthContext';
import { authReducer, initialState, AUTH_ACTIONS } from './authReducer';
import apiService from '../services/api';

export const AuthProvider = ({ children }) => {
    const [state, dispatch] = useReducer(authReducer, initialState);

    useEffect(() => {
        const restoreAuth = () => {
            const token = apiService.getToken();
            const user = apiService.getUser();

            dispatch({
                type: AUTH_ACTIONS.RESTORE_AUTH,
                payload: { token, user }
            });
        };

        restoreAuth();
    }, []);

    const login = async (credentials) => {
        try {
            dispatch({ type: AUTH_ACTIONS.LOGIN_START });

            const response = await apiService.login(credentials);

            dispatch({
                type: AUTH_ACTIONS.LOGIN_SUCCESS,
                payload: {
                    user: response.user,
                    token: response.access_token
                }
            });

            return response;
        } catch (error) {
            dispatch({
                type: AUTH_ACTIONS.LOGIN_FAILURE,
                payload: { error: error.message }
            });
            throw error;
        }
    };

    const register = async (userData) => {
        try {
            dispatch({ type: AUTH_ACTIONS.REGISTER_START });

            const response = await apiService.register(userData);

            dispatch({ type: AUTH_ACTIONS.REGISTER_SUCCESS });

            return response;
        } catch (error) {
            dispatch({
                type: AUTH_ACTIONS.REGISTER_FAILURE,
                payload: { error: error.message }
            });
            throw error;
        }
    };

    const logout = async () => {
        try {
            await apiService.logout();
        } catch (error) {
            console.warn('Logout API call failed:', error);
        } finally {
            dispatch({ type: AUTH_ACTIONS.LOGOUT });
        }
    };

    const clearError = () => {
        dispatch({ type: AUTH_ACTIONS.CLEAR_ERROR });
    };

    const updateUser = (userData) => {
        dispatch({
            type: AUTH_ACTIONS.UPDATE_USER,
            payload: userData
        });

        const updatedUser = { ...state.user, ...userData };
        apiService.setUser(updatedUser);
    };

    const setLoading = (loading) => {
        dispatch({
            type: AUTH_ACTIONS.SET_LOADING,
            payload: loading
        });
    };

    const authState = {
        ...state,
        isLoggedIn: state.isAuthenticated && !!state.token,
        userDisplayName: state.user ?
            `${state.user.profile?.first_name || ''} ${state.user.profile?.last_name || ''}`.trim() ||
            state.user.username :
            null
    };

    const authActions = {
        login,
        register,
        logout,
        clearError,
        updateUser,
        setLoading
    };

    return (
        <AuthContext.Provider value={authState}>
            <AuthDispatchContext.Provider value={authActions}>
                {children}
            </AuthDispatchContext.Provider>
        </AuthContext.Provider>
    );
};

export default AuthProvider;
