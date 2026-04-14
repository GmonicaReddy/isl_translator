import React, { useState, useEffect } from 'react';
import { Trash2, Calendar, ArrowRight } from 'lucide-react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function History() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_URL}/api/history`);
      if (response.data.success) {
        setHistory(response.data.history);
      }
    } catch (err) {
      setError('Failed to load history');
      console.error('History fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleClearHistory = async () => {
    if (window.confirm('Are you sure you want to clear all history?')) {
      try {
        await axios.delete(`${API_URL}/api/history`);
        setHistory([]);
      } catch (err) {
        setError('Failed to clear history');
        console.error('Clear history error:', err);
      }
    }
  };

  const formatDate = (timestamp) => {
    try {
      return new Date(timestamp).toLocaleString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return 'Unknown date';
    }
  };

  if (loading) {
    return (
      <div className="page-container">
        <div className="loading-container" data-testid="loading-spinner">
          <div className="spinner"></div>
          <p>Loading history...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="history-page">
        <div className="page-header">
          <div>
            <h1 className="page-title" data-testid="page-title">Translation History</h1>
            <p className="page-subtitle" data-testid="page-subtitle">
              View your past translations
            </p>
          </div>
          {history.length > 0 && (
            <button 
              className="btn btn-danger"
              onClick={handleClearHistory}
              data-testid="clear-history-button"
            >
              <Trash2 size={20} />
              Clear All History
            </button>
          )}
        </div>

        {error && (
          <div className="card error-card" data-testid="error-card">
            {error}
          </div>
        )}

        {history.length === 0 ? (
          <div className="empty-state" data-testid="empty-state">
            <div className="empty-icon">📜</div>
            <h3>No Translation History</h3>
            <p>Your translation history will appear here once you start using the translator</p>
          </div>
        ) : (
          <div className="history-list" data-testid="history-list">
            {history.map((item, index) => (
              <div key={index} className="history-item card" data-testid={`history-item-${index}`}>
                <div className="history-header">
                  <div className="history-type">
                    <span className={`type-badge ${item.type}`}>
                      {item.type === 'sign-to-text' ? 'Sign → Text' : 'Text → Sign'}
                    </span>
                  </div>
                  <div className="history-date">
                    <Calendar size={16} />
                    <span>{formatDate(item.timestamp)}</span>
                  </div>
                </div>

                <div className="history-content">
                  {item.type === 'sign-to-text' ? (
                    <div className="translation-flow">
                      <div className="flow-item">
                        <span className="flow-label">Detected Gestures</span>
                        <div className="flow-icon">🤟</div>
                      </div>
                      <ArrowRight className="flow-arrow" size={20} />
                      <div className="flow-item">
                        <span className="flow-label">Translation</span>
                        <p className="flow-text">{item.output_text}</p>
                      </div>
                    </div>
                  ) : (
                    <div className="translation-flow">
                      <div className="flow-item">
                        <span className="flow-label">Input Text</span>
                        <p className="flow-text">{item.input_text}</p>
                      </div>
                      <ArrowRight className="flow-arrow" size={20} />
                      <div className="flow-item">
                        <span className="flow-label">ISL Gestures</span>
                        <div className="flow-icon">🤝</div>
                      </div>
                    </div>
                  )}
                </div>

                {item.confidence && (
                  <div className="history-confidence">
                    <span>Confidence: {Math.round(item.confidence * 100)}%</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default History;
