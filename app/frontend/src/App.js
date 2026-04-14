import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useNavigate } from 'react-router-dom';
import Home from './pages/Home';
import SignToText from './pages/SignToText';
import TextToSign from './pages/TextToSign';
import History from './pages/History';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <Header />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/sign-to-text" element={<SignToText />} />
          <Route path="/text-to-sign" element={<TextToSign />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </div>
    </Router>
  );
}

function Header() {
  const navigate = useNavigate();
  
  return (
    <header className="app-header">
      <div className="header-content">
        <div className="logo" onClick={() => navigate('/')}>
          <div className="logo-icon">🤝</div>
          <h1>ISL Translator</h1>
        </div>
        <nav className="nav-menu">
          <Link to="/" className="nav-link" data-testid="home-nav-link">Home</Link>
          <Link to="/history" className="nav-link" data-testid="history-nav-link">History</Link>
        </nav>
      </div>
    </header>
  );
}

export default App;