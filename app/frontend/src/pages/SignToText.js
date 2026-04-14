
import React, { useState, useRef } from 'react';
import { Camera as CameraIcon, StopCircle, Volume2, RotateCcw, AlertCircle } from 'lucide-react';
import GestureDetector from '../Components/GestureDetector';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

// English gesture word → Hindi equivalent
const GESTURE_HINDI_MAP = {
  'Hello':     'नमस्ते',
  'Thank you': 'धन्यवाद',
  'Help':      'मदद',
  'Yes':       'हाँ',
  'No':        'नहीं',
  'Please':    'कृपया',
  'Sorry':     'माफ़ करना',
  'Good':      'अच्छा',
  'Bad':       'बुरा',
  'Water':     'पानी',
  'Food':      'खाना',
  'Home':      'घर',
  'Family':    'परिवार',
  'Friend':    'दोस्त',
  'Happy':     'खुश',
  'Sad':       'दुखी',
  'You':       'तुम',
};

function SignToText() {
  const [isActive, setIsActive]           = useState(false);
  const [detectedText, setDetectedText]   = useState('');
  const [currentGesture, setCurrentGesture] = useState(null);
  const [confidence, setConfidence]       = useState(0);
  const [error, setError]                 = useState(null);
  const [outputLanguage, setOutputLanguage] = useState('en');  // 'en' | 'hi'

  // Translate a recognised English word to the selected output language
  const translateWord = (word) =>
    outputLanguage === 'hi' && GESTURE_HINDI_MAP[word]
      ? GESTURE_HINDI_MAP[word]
      : word;

  // ── Camera control ────────────────────────────────────────────────────────
  const handleStartCamera = () => { setIsActive(true); setError(null); };

  const handleStopCamera = async () => {
    setIsActive(false);

    // Reset the LSTM sequence buffer on the backend
    try { await axios.post(`${API_URL}/api/reset-sequence`); } catch {}

    // Save to history
    if (detectedText) {
      try {
        await axios.post(`${API_URL}/api/history`, {
          type: 'sign-to-text',
          output_text: detectedText,
          timestamp: new Date().toISOString(),
        });
      } catch (err) { console.error('Failed to save history:', err); }
    }
  };

  // ── Gesture callback ──────────────────────────────────────────────────────
  const handleGestureDetected = (gesture) => {
    if (!gesture?.word) return;

    const englishWord  = gesture.word;
    const displayWord  = translateWord(englishWord);

    setCurrentGesture(englishWord);
    setConfidence(gesture.confidence || 0);

    setDetectedText((prev) => {
      const words = prev.split(' ').filter(Boolean);
      if (words[words.length - 1] !== displayWord) {
        return prev ? `${prev} ${displayWord}` : displayWord;
      }
      return prev;
    });
  };

  // ── Actions ───────────────────────────────────────────────────────────────
  const handleReset = () => {
    setDetectedText('');
    setCurrentGesture(null);
    setConfidence(0);
  };

  const handleSpeak = () => {
    if (!detectedText || !('speechSynthesis' in window)) return;
    const utterance  = new SpeechSynthesisUtterance(detectedText);
    utterance.lang   = outputLanguage === 'hi' ? 'hi-IN' : 'en-IN';
    utterance.rate   = 0.9;
    window.speechSynthesis.speak(utterance);
  };

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="page-container">
      <div className="sign-to-text-page">
        <div className="page-header">
          <h1 className="page-title" data-testid="page-title">Sign to Text Translation</h1>
          <p className="page-subtitle" data-testid="page-subtitle">
            Use your camera to capture ISL gestures and see real-time translation
          </p>
        </div>

        <div className="content-grid">
          {/* ── Camera column ── */}
          <div className="camera-section">
            <div className="card camera-card" data-testid="camera-card">
              {!isActive ? (
                <div className="camera-placeholder">
                  <CameraIcon size={64} className="placeholder-icon" />
                  <h3>Camera Preview</h3>
                  <p>Click the button below to start your camera and begin gesture recognition</p>
                  <button
                    className="btn btn-primary mt-3"
                    onClick={handleStartCamera}
                    data-testid="start-camera-button"
                  >
                    <CameraIcon size={20} />
                    Start Camera
                  </button>
                </div>
              ) : (
                <div className="camera-active">
                  <GestureDetector
                    isActive={isActive}
                    onGestureDetected={handleGestureDetected}
                    onError={setError}
                  />
                  {currentGesture && (
                    <div className="gesture-overlay" data-testid="gesture-overlay">
                      <div className="gesture-label">
                        <span className="gesture-word">
                          {translateWord(currentGesture)}
                        </span>
                        <span className="gesture-confidence">
                          {Math.round(confidence * 100)}% confidence
                        </span>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {isActive && (
              <div className="camera-controls">
                <button
                  className="btn btn-danger"
                  onClick={handleStopCamera}
                  data-testid="stop-camera-button"
                >
                  <StopCircle size={20} />
                  Stop Camera
                </button>
              </div>
            )}
          </div>

          {/* ── Output column ── */}
          <div className="output-section">
            <div className="card output-card" data-testid="output-card">
              <div className="output-header">
                <h3>Translated Text</h3>

                <div className="output-controls">
                  {/* Output language toggle */}
                  <div className="language-selector" data-testid="output-language-selector">
                    <button
                      className={`lang-btn ${outputLanguage === 'en' ? 'active' : ''}`}
                      onClick={() => setOutputLanguage('en')}
                      data-testid="output-lang-en"
                    >
                      EN
                    </button>
                    <button
                      className={`lang-btn ${outputLanguage === 'hi' ? 'active' : ''}`}
                      onClick={() => setOutputLanguage('hi')}
                      data-testid="output-lang-hi"
                    >
                      हिं
                    </button>
                  </div>

                  <button
                    className="btn-icon"
                    onClick={handleReset}
                    disabled={!detectedText}
                    title="Clear text"
                    data-testid="clear-text-button"
                  >
                    <RotateCcw size={20} />
                  </button>
                </div>
              </div>

              <div className="output-display" data-testid="output-display">
                {detectedText ? (
                  <p className="output-text">{detectedText}</p>
                ) : (
                  <p className="output-placeholder">
                    {outputLanguage === 'hi'
                      ? 'पहचाने गए शब्द यहाँ दिखेंगे…'
                      : 'Detected words will appear here…'}
                  </p>
                )}
              </div>

              {detectedText && (
                <div className="output-actions">
                  <button
                    className="btn btn-primary"
                    onClick={handleSpeak}
                    data-testid="speak-button"
                  >
                    <Volume2 size={20} />
                    {outputLanguage === 'hi' ? 'बोलें' : 'Speak Text'}
                  </button>
                </div>
              )}
            </div>

            {/* Info card */}
            <div className="card info-card">
              <h4>How to Use</h4>
              <ol className="info-list">
                <li>Select output language — <strong>EN</strong> (English) or <strong>हिं</strong> (Hindi)</li>
                <li>Click <em>Start Camera</em> to activate gesture recognition</li>
                <li>Position your hand clearly in the frame</li>
                <li>Perform ISL gestures one at a time</li>
                <li>Watch the translation appear in real-time</li>
                <li>Use <em>Speak Text</em> to hear the output</li>
              </ol>
            </div>

            {error && (
              <div className="card error-card" data-testid="error-card">
                <AlertCircle size={20} />
                <span>{error}</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default SignToText;