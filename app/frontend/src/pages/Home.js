import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, MessageSquare, History as HistoryIcon } from 'lucide-react';

function Home() {
  const navigate = useNavigate();

  return (
    <div className="page-container">
      <div className="home-hero">
        <div className="hero-content">
          <div className="hero-badge" data-testid="hero-badge">
            <span className="badge-dot"></span>
            <span>AI-Powered Communication</span>
          </div>
          
          <h1 className="hero-title" data-testid="hero-title">
            Indian Sign Language
            <br />
            <span className="gradient-text">Translator</span>
          </h1>
          
          <p className="hero-description" data-testid="hero-description">
            Break communication barriers with AI-powered real-time translation
            between Indian Sign Language and spoken language. Empowering 18+ million
            hearing-impaired individuals across India.
          </p>
        </div>

        <div className="translation-modes" data-testid="translation-modes">
          <div className="mode-card" onClick={() => navigate('/sign-to-text')} data-testid="sign-to-text-card">
            <div className="mode-icon camera-icon">
              <Camera size={48} />
            </div>
            <h2>Sign to Text</h2>
            <p>Use your camera to translate ISL gestures into text or speech in real-time</p>
            <div className="mode-features">
              <span className="feature-tag">Real-time Recognition</span>
              <span className="feature-tag">Voice Output</span>
            </div>
            <button className="mode-button" data-testid="sign-to-text-button">
              Start Translating →
            </button>
          </div>

          <div className="mode-card" onClick={() => navigate('/text-to-sign')} data-testid="text-to-sign-card">
            <div className="mode-icon message-icon">
              <MessageSquare size={48} />
            </div>
            <h2>Text to Sign</h2>
            <p>Type or speak to see animated ISL gestures with 3D avatar demonstration</p>
            <div className="mode-features">
              <span className="feature-tag">Voice Input</span>
              <span className="feature-tag">3D Animation</span>
            </div>
            <button className="mode-button" data-testid="text-to-sign-button">
              Start Translating →
            </button>
          </div>
        </div>

        <div className="quick-access" data-testid="quick-access">
          <button 
            className="btn btn-secondary"
            onClick={() => navigate('/history')}
            data-testid="view-history-button"
          >
            <HistoryIcon size={20} />
            View Translation History
          </button>
        </div>

        <div className="feature-highlights">
          <div className="highlight-item">
            <div className="highlight-number">2700+</div>
            <div className="highlight-text">ISL Gestures</div>
          </div>
          <div className="highlight-item">
            <div className="highlight-number">Real-time</div>
            <div className="highlight-text">Translation</div>
          </div>
          <div className="highlight-item">
            <div className="highlight-number">Bilingual</div>
            <div className="highlight-text">English & Hindi</div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Home;