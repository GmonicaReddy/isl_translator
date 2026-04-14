

import React, { useState } from 'react';
import { Mic, MicOff, Send, Volume2, RotateCcw, Info } from 'lucide-react';
import ISLAvatar from '../Components/ISLAvatar';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const HINDI_EXAMPLES = 'नमस्ते · धन्यवाद · हाँ · नहीं · कृपया · माफ़ · मदद · अच्छा · बुरा · पानी · खाना · घर · परिवार · दोस्त · खुश · दुखी · तुम';

// Static sign info shown when a chip is clicked
const SIGN_INFO = {
  hello:     { emoji:"👋", how:"Wave open hand near forehead side to side" },
  thank_you: { emoji:"🙏", how:"Flat hand from chin, move forward" },
  help:      { emoji:"🆘", how:"Fist on open palm, lift both upward" },
  yes:       { emoji:"✅", how:"Closed fist nods up and down" },
  no:        { emoji:"❌", how:"Index & middle snap to thumb twice" },
  please:    { emoji:"🤲", how:"Flat hand circles on chest" },
  sorry:     { emoji:"😔", how:"Fist circles over the heart" },
  good:      { emoji:"👍", how:"Hand from chin moves forward, thumb up" },
  bad:       { emoji:"👎", how:"Hand rotates downward from chin" },
  water:     { emoji:"💧", how:"W-hand (3 fingers) taps chin twice" },
  food:      { emoji:"🍽️", how:"Fingertips pinched, tap mouth twice" },
  home:      { emoji:"🏠", how:"Fingertips tap cheek, move to jaw as flat hand" },
  family:    { emoji:"👨‍👩‍👧", how:"F-hands circle outward and meet" },
  friend:    { emoji:"🤝", how:"Hook index fingers, swap positions" },
  happy:     { emoji:"😊", how:"Both hands brush upward on chest" },
  sad:       { emoji:"😢", how:"Hands draw slowly down face from eyes" },
  you:       { emoji:"👉", how:"Point index finger at the other person" },
};

function TextToSign() {
  const [inputText, setInputText]               = useState('');
  const [isListening, setIsListening]           = useState(false);
  const [gestureSequence, setGestureSequence]   = useState([]);
  const [animationData, setAnimationData]       = useState(null);
  const [isPlaying, setIsPlaying]               = useState(false);
  const [error, setError]                       = useState(null);
  const [language, setLanguage]                 = useState('en');
  const [selectedChip, setSelectedChip]         = useState(null);
  const recognitionRef = React.useRef(null);

  const handleTextChange = (e) => setInputText(e.target.value);

  const startVoiceInput = () => {
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
      setError('Speech recognition not supported in this browser'); return;
    }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.lang           = language === 'hi' ? 'hi-IN' : 'en-IN';
    recognition.continuous     = false;
    recognition.interimResults = false;
    recognition.onstart  = () => { setIsListening(true); setError(null); };
    recognition.onresult = (e) => setInputText(e.results[0][0].transcript);
    recognition.onerror  = (e) => { setError(`Speech error: ${e.error}`); setIsListening(false); };
    recognition.onend    = () => setIsListening(false);
    recognitionRef.current = recognition;
    recognition.start();
  };

  const stopVoiceInput = () => { recognitionRef.current?.stop(); setIsListening(false); };

  const handleTranslate = async () => {
    if (!inputText.trim()) { setError('Please enter some text'); return; }
    try {
      setError(null);
      setSelectedChip(null);
      const response = await axios.post(`${API_URL}/api/text-to-sign`, { text: inputText, language });
      if (response.data.success) {
        setGestureSequence(response.data.gesture_sequence);
        setAnimationData(response.data.animation_data);
        setIsPlaying(true);
        await axios.post(`${API_URL}/api/history`, { type:'text-to-sign', input_text:inputText, timestamp:new Date().toISOString() });
      }
    } catch (err) {
      setError('Translation failed. Please try again.');
    }
  };

  const handleReset = () => {
    setInputText(''); setGestureSequence([]); setAnimationData(null);
    setIsPlaying(false); setError(null); setSelectedChip(null);
  };

  // Preview a specific gesture when chip is clicked
  const handleChipClick = (gesture, index) => {
    setSelectedChip(selectedChip === index ? null : index);
    // Play just this gesture
    setAnimationData({
      animations: [{
        word:       gesture.word,
        gesture_id: gesture.gesture_id,
        frames:     gesture.animation_sequence,
        duration:   gesture.animation_sequence.length * 0.5,
        category:   gesture.category,
      }],
      total_duration: gesture.animation_sequence.length * 0.5,
      word_count: 1,
    });
    setIsPlaying(true);
  };

  const handlePlayAll = () => {
    if (!animationData) return;
    // rebuild full animation from gesture sequence
    const animations = gestureSequence.map(g => ({
      word:       g.word,
      gesture_id: g.gesture_id,
      frames:     g.animation_sequence,
      duration:   g.animation_sequence.length * 0.5,
      category:   g.category,
    }));
    setAnimationData({ animations, total_duration: animations.reduce((s,a) => s+a.duration,0), word_count: animations.length });
    setIsPlaying(true);
    setSelectedChip(null);
  };

  return (
    <div className="page-container">
      <div className="text-to-sign-page">
        <div className="page-header">
          <h1 className="page-title" data-testid="page-title">Text to Sign Translation</h1>
          <p className="page-subtitle" data-testid="page-subtitle">
            Type or speak — see animated ISL signs with step-by-step instructions
          </p>
        </div>

        <div className="content-grid">
          {/* ── Input column ── */}
          <div className="input-section">
            <div className="card input-card" data-testid="input-card">

              <div className="card-header-row">
                <h3>Enter Your Message</h3>
                <div className="language-selector" data-testid="language-selector">
                  <button className={`lang-btn ${language==='en'?'active':''}`} onClick={()=>setLanguage('en')}>🇬🇧 English</button>
                  <button className={`lang-btn ${language==='hi'?'active':''}`} onClick={()=>setLanguage('hi')}>🇮🇳 हिंदी</button>
                </div>
              </div>

              <div className="input-wrapper">
                <textarea
                  className="text-input"
                  placeholder={language==='hi' ? 'अपना संदेश हिंदी में टाइप करें…' : 'Type your message in English…'}
                  value={inputText}
                  onChange={handleTextChange}
                  rows={4}
                  data-testid="text-input"
                />
              </div>

              <div className="input-controls">
                <button
                  className={`btn ${isListening?'btn-danger':'btn-secondary'}`}
                  onClick={isListening ? stopVoiceInput : startVoiceInput}
                  data-testid="voice-input-button"
                >
                  {isListening ? <MicOff size={20}/> : <Mic size={20}/>}
                  {isListening ? 'Stop Listening' : `Voice (${language==='hi'?'Hindi':'English'})`}
                </button>

                <button
                  className="btn btn-primary"
                  onClick={handleTranslate}
                  disabled={!inputText.trim()}
                  data-testid="translate-button"
                >
                  <Send size={20}/> Translate to ISL
                </button>

                {inputText && (
                  <button className="btn-icon" onClick={handleReset} title="Reset" data-testid="reset-button">
                    <RotateCcw size={20}/>
                  </button>
                )}
              </div>

              {error && <div className="error-message" data-testid="error-message">{error}</div>}
            </div>

            {/* Gesture chips */}
            {gestureSequence.length > 0 && (
              <div className="card sequence-card" data-testid="sequence-card">
                <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:12}}>
                  <h3 style={{margin:0}}>ISL Sign Sequence</h3>
                  <button className="btn btn-primary btn-sm" onClick={handlePlayAll}>
                    <Volume2 size={14}/> Play All
                  </button>
                </div>

                <p style={{fontSize:'0.8rem',color:'#64748b',marginBottom:12,display:'flex',alignItems:'center',gap:6}}>
                  <Info size={14}/> Click any sign below to preview it individually
                </p>

                <div className="gesture-chips">
                  {gestureSequence.map((gesture, index) => {
                    const info = SIGN_INFO[gesture.gesture_id];
                    const isSelected = selectedChip === index;
                    return (
                      <div
                        key={index}
                        className="gesture-chip"
                        data-testid={`gesture-chip-${index}`}
                        onClick={() => handleChipClick(gesture, index)}
                        style={{
                          cursor:'pointer',
                          background: isSelected ? '#e0f2fe' : 'white',
                          border: isSelected ? '2px solid #0ea5e9' : '1px solid rgba(168,85,247,0.2)',
                          flexDirection:'column', alignItems:'flex-start',
                          padding:'10px 14px', gap:4,
                          minWidth:100,
                        }}
                      >
                        <div style={{display:'flex',alignItems:'center',gap:8,width:'100%'}}>
                          {info && <span style={{fontSize:'1.2rem'}}>{info.emoji}</span>}
                          <span className="chip-number">{index+1}</span>
                          <span className="chip-text" style={{fontWeight:700}}>
                            {gesture.word.toUpperCase()}
                          </span>
                          {gesture.gesture_id==='fingerspell' && (
                            <span className="chip-badge">Spelled</span>
                          )}
                        </div>
                        {info && (
                          <p style={{margin:0,fontSize:'0.72rem',color:'#64748b',lineHeight:1.4,paddingLeft:4}}>
                            {info.how}
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* How to use */}
            <div className="card info-card">
              <h4>How to Use</h4>
              <ol className="info-list">
                <li>Select language then type or speak your message</li>
                <li>Click <em>Translate to ISL</em> to generate signs</li>
                <li>The 3D avatar shows each sign with step-by-step instructions below it</li>
                <li>Click any sign chip to preview that specific sign</li>
                <li>Unknown words are automatically fingerspelled letter by letter</li>
              </ol>
              {language==='hi' && (
                <div className="supported-words">
                  <h5>Supported Hindi words:</h5>
                  <p>{HINDI_EXAMPLES}</p>
                </div>
              )}
            </div>
          </div>

          {/* ── Avatar column ── */}
          <div className="avatar-section">
            <div className="card avatar-card" data-testid="avatar-card" style={{padding:'1.5rem'}}>
              <div className="avatar-header">
                <h3>ISL Avatar</h3>
                {animationData && gestureSequence.length > 1 && (
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={handlePlayAll}
                    data-testid="play-animation-button"
                  >
                    <Volume2 size={16}/> Play All Signs
                  </button>
                )}
              </div>

              <ISLAvatar
                animationData={animationData}
                isPlaying={isPlaying}
                onAnimationComplete={() => setIsPlaying(false)}
              />

              {animationData && (
                <div className="animation-info" data-testid="animation-info" style={{marginTop:12}}>
                  <p>Duration: {animationData.total_duration.toFixed(1)}s</p>
                  <p>Signs: {animationData.word_count}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default TextToSign;