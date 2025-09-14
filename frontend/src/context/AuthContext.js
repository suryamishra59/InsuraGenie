import { createContext, useContext } from 'react';

const AuthContext = createContext();
const AuthDispatchContext = createContext();

// Custom auth hooks
export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};

export const useAuthDispatch = () => {
    const context = useContext(AuthDispatchContext);
    if (!context) {
        throw new Error('useAuthDispatch must be used within an AuthProvider');
    }
    return context;
};

export const useAuthContext = () => {
    return {
        ...useAuth(),
        ...useAuthDispatch()
    };
};

export { AuthContext, AuthDispatchContext };
