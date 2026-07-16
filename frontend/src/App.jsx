import React from 'react';
import MapComponent from './components/MapComponent';
import SupportForm from './components/SupportForm';
import './App.css';

function App() {
    return (
        <div className="app-container">
            <div className="main-content">
                <MapComponent />
            </div>
            <div className="side-bar">
                <SupportForm />
            </div>
        </div>
    );
}

export default App;
