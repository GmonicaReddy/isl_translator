import numpy as np
import mediapipe as mp
import cv2

class MediaPipeProcessor:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
    
    def process_frame(self, frame):
        """Process a single frame and extract hand landmarks"""
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        landmarks_data = []
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                landmarks = []
                for landmark in hand_landmarks.landmark:
                    landmarks.append({
                        'x': landmark.x,
                        'y': landmark.y,
                        'z': landmark.z
                    })
                landmarks_data.append(landmarks)
        
        return landmarks_data
    
    def extract_features(self, landmarks):
        """Extract feature vector from landmarks"""
        if not landmarks:
            return np.zeros(63)  # 21 landmarks * 3 coordinates
        
        # Flatten landmarks to feature vector
        features = []
        for landmark in landmarks:
            features.extend([landmark['x'], landmark['y'], landmark['z']])
        
        return np.array(features)
    
    def normalize_landmarks(self, landmarks):
        """Normalize landmarks relative to wrist position"""
        if not landmarks or len(landmarks) == 0:
            return landmarks
        
        wrist = landmarks[0]  # Wrist is always the first landmark
        normalized = []
        
        for landmark in landmarks:
            normalized.append({
                'x': landmark['x'] - wrist['x'],
                'y': landmark['y'] - wrist['y'],
                'z': landmark['z'] - wrist['z']
            })
        
        return normalized
    
    def calculate_hand_distance(self, landmarks):
        """Calculate distance between key points"""
        if not landmarks or len(landmarks) < 21:
            return 0
        
        # Distance between wrist and middle finger tip
        wrist = landmarks[0]
        middle_tip = landmarks[12]
        
        distance = np.sqrt(
            (middle_tip['x'] - wrist['x'])**2 +
            (middle_tip['y'] - wrist['y'])**2 +
            (middle_tip['z'] - wrist['z'])**2
        )
        
        return distance
    
    def close(self):
        """Release resources"""
        self.hands.close()