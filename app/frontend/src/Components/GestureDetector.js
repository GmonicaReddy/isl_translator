import React, { useRef, useEffect, useState } from 'react';
import { Hands } from '@mediapipe/hands';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function GestureDetector({ isActive, onGestureDetected, onError }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const handsRef = useRef(null);
  const streamRef = useRef(null);
  const animationFrameRef = useRef(null);
  const lastGestureTimeRef = useRef(0);
  const [isInitialized, setIsInitialized] = useState(false);

  useEffect(() => {
    if (isActive) {
      initializeMediaPipe();
      startCamera();
    }

    return () => {
      cleanup();
    };
  }, [isActive]);

  const initializeMediaPipe = () => {
    try {
      const hands = new Hands({
        locateFile: (file) => {
          return `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`;
        }
      });

      hands.setOptions({
        maxNumHands: 2,
        modelComplexity: 1,
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5
      });

      hands.onResults(onResults);
      handsRef.current = hands;
      setIsInitialized(true);
    } catch (err) {
      console.error('MediaPipe initialization error:', err);
      if (onError) onError('Failed to initialize gesture detection');
    }
  };

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: 'user'
        },
        audio: false
      });

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
        videoRef.current.onloadedmetadata = () => {
          detectGestures();
        };
      }
    } catch (err) {
      console.error('Camera error:', err);
      if (onError) onError('Camera access denied');
    }
  };

  const detectGestures = async () => {
    if (!handsRef.current || !videoRef.current || !isActive) return;

    if (videoRef.current.readyState === 4) {
      await handsRef.current.send({ image: videoRef.current });
    }

    animationFrameRef.current = requestAnimationFrame(detectGestures);
  };

  const onResults = async (results) => {
    if (!canvasRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;

    // Draw video
    ctx.save();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(results.image, 0, 0, canvas.width, canvas.height);

    // Draw hand landmarks
    if (results.multiHandLandmarks) {
      for (const landmarks of results.multiHandLandmarks) {
        drawLandmarks(ctx, landmarks);
        drawConnectors(ctx, landmarks);
      }

      // Send landmarks for recognition (throttled)
      const now = Date.now();
      if (now - lastGestureTimeRef.current > 500) {
        lastGestureTimeRef.current = now;
        await recognizeGesture(results.multiHandLandmarks);
      }
    }

    ctx.restore();
  };

  const drawLandmarks = (ctx, landmarks) => {
    for (const landmark of landmarks) {
      const x = landmark.x * canvasRef.current.width;
      const y = landmark.y * canvasRef.current.height;
      
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, 2 * Math.PI);
      ctx.fillStyle = '#0ea5e9';
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2;
      ctx.stroke();
    }
  };

  const drawConnectors = (ctx, landmarks) => {
    const connections = [
      [0, 1], [1, 2], [2, 3], [3, 4],
      [0, 5], [5, 6], [6, 7], [7, 8],
      [5, 9], [9, 10], [10, 11], [11, 12],
      [9, 13], [13, 14], [14, 15], [15, 16],
      [13, 17], [17, 18], [18, 19], [19, 20],
      [0, 17]
    ];

    ctx.strokeStyle = '#0ea5e9';
    ctx.lineWidth = 3;

    for (const [start, end] of connections) {
      const startLandmark = landmarks[start];
      const endLandmark = landmarks[end];

      const x1 = startLandmark.x * canvasRef.current.width;
      const y1 = startLandmark.y * canvasRef.current.height;
      const x2 = endLandmark.x * canvasRef.current.width;
      const y2 = endLandmark.y * canvasRef.current.height;

      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    }
  };

  const recognizeGesture = async (multiHandLandmarks) => {
    try {
      const response = await axios.post(`${API_URL}/api/recognize-gesture`, {
        landmarks: multiHandLandmarks
      });

      if (response.data.success && response.data.gesture) {
        if (onGestureDetected) {
          onGestureDetected(response.data.gesture);
        }
      }
    } catch (err) {
      console.error('Gesture recognition error:', err);
    }
  };

  const cleanup = () => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }
    if (handsRef.current) {
      handsRef.current.close();
    }
  };

  return (
    <div className="gesture-detector">
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        style={{ display: 'none' }}
      />
      <canvas
        ref={canvasRef}
        className="gesture-canvas"
        data-testid="gesture-canvas"
      />
    </div>
  );
}

export default GestureDetector;