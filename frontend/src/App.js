import React from 'react';
import { AuthProvider } from './context';
import Auth from './components/Auth';
import './App.css';

function App() {
    return (
        <AuthProvider>
            <div className="App">
                <Auth />
            </div>
        </AuthProvider>
    );
}

export default App;
