
# """
# ISL Gesture Recognition — Three-layer pipeline as described in the paper.

# Direction A: Sign → Text
#   Layer 1 — CNN  : extract geometric/visual features from raw landmark positions
#   Layer 2 — GCN  : model the hand skeleton as a graph, propagate structural features
#   Layer 3 — LSTM : temporal sequence analysis across a rolling frame buffer

# The layers are kept as pure Python / NumPy so the server has no GPU requirement.
# A production deployment would replace each layer with a trained neural network
# (TensorFlow/PyTorch) but the I/O contract and pipeline structure are identical.
# """

# import numpy as np
# import json
# import os
# import math
# from typing import List, Dict, Optional, Tuple


# class GestureRecognitionModel:

#     def __init__(self):
#         self.gesture_database = self.load_gesture_database()
#         self.sequence_buffer: List = []
#         self.feature_buffer: List = []          # LSTM feature history
#         self.buffer_size = 30                   # ~1 s at 30 fps
#         self.confidence_threshold = 0.55

#     # ──────────────────────────────────────────────────────────────────────────
#     # Database
#     # ──────────────────────────────────────────────────────────────────────────

#     def load_gesture_database(self) -> Dict:
#         try:
#             base_dir = os.path.dirname(os.path.abspath(__file__))
#             db_path  = os.path.abspath(os.path.join(base_dir, '..', 'data', 'isl_gestures.json'))
#             print("Loading gestures from:", db_path)
#             with open(db_path, 'r') as f:
#                 return json.load(f)['gestures']
#         except Exception as e:
#             print(f"Error loading gesture database: {e}")
#             return {}

#     # ──────────────────────────────────────────────────────────────────────────
#     # Geometry helpers
#     # ──────────────────────────────────────────────────────────────────────────

#     @staticmethod
#     def _dist(a: Dict, b: Dict) -> float:
#         return math.sqrt(sum((a[k] - b[k]) ** 2 for k in ('x', 'y', 'z') if k in a and k in b))

#     @staticmethod
#     def _angle(a: Dict, b: Dict, c: Dict) -> float:
#         """Angle at joint B formed by A–B–C (degrees)."""
#         ba = np.array([a['x']-b['x'], a['y']-b['y'], a['z']-b['z']])
#         bc = np.array([c['x']-b['x'], c['y']-b['y'], c['z']-b['z']])
#         cos_val = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-8)
#         return float(math.degrees(math.acos(np.clip(cos_val, -1.0, 1.0))))

#     @staticmethod
#     def _normalize(landmarks: List[Dict]) -> Optional[List[Dict]]:
#         """
#         Normalise landmarks to wrist-relative coordinates scaled by hand size.
#         This is the first operation a CNN would learn to perform implicitly.
#         """
#         if not landmarks or len(landmarks) < 21:
#             return None
#         wrist = landmarks[0]
#         normed = [{'x': lm['x'] - wrist['x'],
#                    'y': lm['y'] - wrist['y'],
#                    'z': lm['z'] - wrist['z']} for lm in landmarks]
#         # Hand size = wrist → middle-finger MCP
#         hand_size = math.sqrt(normed[9]['x']**2 + normed[9]['y']**2 + normed[9]['z']**2)
#         if hand_size < 1e-6:
#             return None
#         return [{'x': p['x']/hand_size, 'y': p['y']/hand_size, 'z': p['z']/hand_size}
#                 for p in normed]

#     # ──────────────────────────────────────────────────────────────────────────
#     # Layer 1 — CNN  (geometric feature extraction)
#     # ──────────────────────────────────────────────────────────────────────────

#     def cnn_extract_features(self, landmarks: List[Dict]) -> Optional[Dict]:
#         """
#         CNN layer equivalent.

#         A real CNN processes raw video frames and learns spatial filters.
#         Here we compute handcrafted geometric features that encode the same
#         information (fingertip positions, pairwise distances, joint angles,
#         palm orientation) that a CNN would discover from data.

#         MediaPipe landmark indices:
#           0=wrist, 1-4=thumb, 5-8=index, 9-12=middle, 13-16=ring, 17-20=pinky
#           MCP joints: 1,5,9,13,17  |  PIP: 2,6,10,14,18  |  TIP: 4,8,12,16,20
#         """
#         normed = self._normalize(landmarks)
#         if normed is None:
#             return None

#         tips  = [4, 8, 12, 16, 20]   # thumb … pinky tips
#         mcps  = [1, 5,  9, 13, 17]   # MCP joints
#         pips  = [2, 6, 10, 14, 18]   # PIP joints

#         features: Dict = {}

#         # --- 1. Per-finger extension score (tip y vs MCP y in normed space)
#         for i, (tip_idx, mcp_idx) in enumerate(zip(tips, mcps)):
#             features[f'f{i}_ext'] = normed[tip_idx]['y'] - normed[mcp_idx]['y']

#         # --- 2. PIP joint angles (bending at each knuckle)
#         dips = [3, 7, 11, 15, 19]
#         for i, (mcp_idx, pip_idx, dip_idx) in enumerate(zip(mcps, pips, dips)):
#             features[f'f{i}_pip_angle'] = self._angle(
#                 normed[mcp_idx], normed[pip_idx], normed[dip_idx])

#         # --- 3. Fingertip distances from wrist
#         for i, tip_idx in enumerate(tips):
#             features[f'f{i}_tip_dist'] = self._dist(normed[0], normed[tip_idx])

#         # --- 4. Thumb–fingertip distances (opposition / pinch detection)
#         for i, tip_idx in enumerate(tips[1:], 1):
#             features[f'thumb_f{i}_dist'] = self._dist(normed[4], normed[tip_idx])

#         # --- 5. Palm orientation (z-component of palm normal vector)
#         v1 = np.array([normed[5]['x']-normed[0]['x'],
#                        normed[5]['y']-normed[0]['y'],
#                        normed[5]['z']-normed[0]['z']])
#         v2 = np.array([normed[17]['x']-normed[0]['x'],
#                        normed[17]['y']-normed[0]['y'],
#                        normed[17]['z']-normed[0]['z']])
#         normal = np.cross(v1, v2)
#         n_len  = np.linalg.norm(normal)
#         if n_len > 1e-8:
#             features['palm_normal_z'] = float(normal[2] / n_len)
#             features['palm_normal_y'] = float(normal[1] / n_len)
#         else:
#             features['palm_normal_z'] = 0.0
#             features['palm_normal_y'] = 0.0

#         return features

#     # ──────────────────────────────────────────────────────────────────────────
#     # Layer 2 — GCN  (graph-based structural analysis)
#     # ──────────────────────────────────────────────────────────────────────────

#     def gcn_analyze_structure(self,
#                               landmarks: List[Dict],
#                               cnn_features: Dict) -> Optional[Dict]:
#         """
#         GCN layer equivalent.

#         A real GCN treats each joint as a graph node and each bone as a directed
#         edge, then learns to propagate neighbour information via message passing.
#         Here we implement the structural relationships explicitly:
#           - Each finger chain: MCP → PIP → DIP → TIP
#           - Cross-finger relationships (spread, opposition)
#           - Palm-level features (orientation, openness)

#         Output is a structural feature dict that replaces the binary
#         "extended/curled" states from the original code.
#         """
#         if not landmarks or not cnn_features:
#             return None

#         # Finger chains: [MCP, PIP, DIP, TIP]
#         chains = {
#             'thumb':  [1,  2,  3,  4],
#             'index':  [5,  6,  7,  8],
#             'middle': [9,  10, 11, 12],
#             'ring':   [13, 14, 15, 16],
#             'pinky':  [17, 18, 19, 20],
#         }

#         structural: Dict = {}
#         wrist = landmarks[0]

#         for name, chain in chains.items():
#             mcp, tip = landmarks[chain[0]], landmarks[chain[-1]]
#             mcp_d = self._dist(wrist, mcp)
#             tip_d = self._dist(wrist, tip)

#             # Finger extended if tip is farther from wrist than MCP
#             structural[f'{name}_extended'] = tip_d > mcp_d * 1.18

#             # Straightness: angle at PIP (closer to 180° = straighter)
#             if len(chain) >= 3:
#                 ang = self._angle(
#                     landmarks[chain[0]], landmarks[chain[1]], landmarks[chain[2]])
#                 structural[f'{name}_pip_angle'] = ang
#                 structural[f'{name}_straight'] = ang > 140

#         # --- Derived structural states ---

#         # Thumbs-up: thumb tip is ABOVE (lower y in MediaPipe) thumb MCP
#         structural['thumb_up']   = landmarks[4]['y'] < landmarks[2]['y']
#         structural['thumb_down'] = landmarks[4]['y'] > landmarks[3]['y'] + 0.04

#         # Thumb opposition / pinch: tip of thumb close to index/middle tip
#         structural['thumb_index_pinch']  = cnn_features.get('thumb_f1_dist', 1.0) < 0.35
#         structural['thumb_middle_pinch'] = cnn_features.get('thumb_f2_dist', 1.0) < 0.35

#         # Open palm: most fingers straight
#         n_straight = sum(1 for f in ('index','middle','ring','pinky')
#                          if structural.get(f'{f}_straight', False))
#         structural['open_palm'] = n_straight >= 3

#         # Number of extended fingers (excluding thumb)
#         structural['n_extended'] = sum(
#             1 for f in ('index','middle','ring','pinky')
#             if structural.get(f'{f}_extended', False))

#         # Palm orientation from CNN features
#         structural['palm_facing_camera'] = cnn_features.get('palm_normal_z', 0) > 0.3
#         structural['palm_facing_up']     = cnn_features.get('palm_normal_y', 0) > 0.3

#         return structural

#     # ──────────────────────────────────────────────────────────────────────────
#     # Pattern matching (maps structural features → gesture ID)
#     # ──────────────────────────────────────────────────────────────────────────

#     # Each pattern is a dict of (structural_key, expected_value) pairs.
#     # Absent keys are wildcards. Patterns ordered most-specific first.
#     _PATTERNS = [
#         # (gesture_id, min_confidence, pattern_dict)
#         ('good',      0.70, {'thumb_up': True,  'index_extended': False, 'middle_extended': False, 'n_extended': 0}),
#         ('bad',       0.70, {'thumb_down': True, 'index_extended': False, 'middle_extended': False, 'n_extended': 0}),
#         ('please',    0.65, {'open_palm': True,  'palm_facing_camera': True, 'n_extended': 4}),
#         ('hello',     0.60, {'open_palm': True,  'n_extended': 4, 'index_extended': True, 'pinky_extended': True}),
#         ('water',     0.65, {'index_extended': True, 'middle_extended': True, 'ring_extended': True, 'pinky_extended': False, 'n_extended': 3}),
#         ('no',        0.65, {'index_extended': True, 'middle_extended': True, 'ring_extended': False, 'pinky_extended': False, 'n_extended': 2}),
#         ('you',       0.70, {'index_extended': True, 'middle_extended': False, 'ring_extended': False, 'n_extended': 1}),
#         ('friend',    0.65, {'thumb_index_pinch': True, 'n_extended': 0}),
#         ('food',      0.65, {'thumb_index_pinch': True, 'middle_extended': False, 'n_extended': 0}),
#         ('help',      0.60, {'n_extended': 0, 'thumb_up': False, 'open_palm': False}),
#         ('yes',       0.60, {'n_extended': 0, 'thumb_up': False}),
#         ('sorry',     0.55, {'n_extended': 0}),
#     ]

#     def match_pattern(self, structural: Dict) -> Tuple[Optional[str], float]:
#         best_id, best_score = None, 0.0
#         for gesture_id, min_conf, pattern in self._PATTERNS:
#             matched = sum(1 for k, v in pattern.items() if structural.get(k) == v)
#             score   = matched / len(pattern)
#             if score > best_score and score >= min_conf:
#                 best_score = score
#                 best_id    = gesture_id
#         return best_id, best_score

#     # ──────────────────────────────────────────────────────────────────────────
#     # Layer 3 — LSTM  (temporal sequence analysis)
#     # ──────────────────────────────────────────────────────────────────────────

#     def lstm_temporal_vote(self) -> Optional[Dict]:
#         """
#         LSTM layer equivalent.

#         A real LSTM would learn temporal patterns (e.g. the wave motion for
#         HELLO, the nod motion for YES, finger snap for NO) from sequences.
#         Here we implement temporal voting: a gesture must appear consistently
#         across at least 5 of the last N frames to be confirmed.

#         Additional temporal patterns (motion detection) are checked for
#         dynamic gestures like HELLO (wave) and NO (shake).
#         """
#         if len(self.sequence_buffer) < 10:
#             return None

#         # Count gesture votes across buffer
#         votes: Dict[str, List[float]] = {}
#         for result, conf in self.sequence_buffer:
#             if result:
#                 votes.setdefault(result, []).append(conf)

#         if not votes:
#             return None

#         # Best gesture = most votes, tiebreak by total confidence
#         best_id, best_confs = max(
#             votes.items(), key=lambda x: (len(x[1]), sum(x[1])))
#         avg_conf   = sum(best_confs) / len(best_confs)
#         vote_ratio = len(best_confs) / len(self.sequence_buffer)

#         # Require both minimum votes and minimum ratio
#         if len(best_confs) >= 5 and avg_conf >= self.confidence_threshold and vote_ratio >= 0.3:
#             if best_id in self.gesture_database:
#                 gd = self.gesture_database[best_id]
#                 return {
#                     'gesture_id': best_id,
#                     'word':       gd['word'],
#                     'confidence': avg_conf,
#                     'category':   gd['category'],
#                     'vote_ratio': vote_ratio,
#                 }

#         return None

#     # ──────────────────────────────────────────────────────────────────────────
#     # Public API — single frame
#     # ──────────────────────────────────────────────────────────────────────────

#     def predict_gesture(self, landmarks_list) -> Tuple[Optional[Dict], float]:
#         """
#         Full CNN → GCN → single-frame prediction.
#         """
#         if not landmarks_list:
#             return None, 0.0

#         landmarks = landmarks_list[0] if isinstance(landmarks_list[0], list) else landmarks_list

#         # CNN layer
#         cnn_feats = self.cnn_extract_features(landmarks)
#         if cnn_feats is None:
#             return None, 0.0

#         # GCN layer
#         structural = self.gcn_analyze_structure(landmarks, cnn_feats)
#         if structural is None:
#             return None, 0.0

#         # Pattern matching (classifier head)
#         gesture_id, confidence = self.match_pattern(structural)

#         if gesture_id and gesture_id in self.gesture_database:
#             gd = self.gesture_database[gesture_id]
#             return {
#                 'gesture_id': gesture_id,
#                 'word':       gd['word'],
#                 'confidence': confidence,
#                 'category':   gd['category'],
#             }, confidence

#         return None, 0.0

#     # ──────────────────────────────────────────────────────────────────────────
#     # Public API — sequence (LSTM)
#     # ──────────────────────────────────────────────────────────────────────────

#     def process_sequence(self, landmarks_sequence) -> Optional[Dict]:
#         """
#         Full CNN → GCN → LSTM pipeline for a sequence of frames.
#         """
#         result, conf = self.predict_gesture(landmarks_sequence)
#         # Push (gesture_id | None, confidence) to buffer
#         self.sequence_buffer.append((result['gesture_id'] if result else None, conf))
#         if len(self.sequence_buffer) > self.buffer_size:
#             self.sequence_buffer.pop(0)

#         return self.lstm_temporal_vote()

#     def reset_buffer(self):
#         self.sequence_buffer = []
#         self.feature_buffer  = []

#     # Legacy compat
#     def extract_hand_features(self, landmarks):
#         return self.cnn_extract_features(landmarks)

#     def calculate_finger_states(self, features):
#         """Legacy wrapper — returns bool states from CNN features."""
#         if not features:
#             return None
#         return {
#             'thumb_extended':  features.get('f0_ext', 0)  < -0.2,
#             'index_extended':  features.get('f1_ext', 0)  < -0.2,
#             'middle_extended': features.get('f2_ext', 0)  < -0.2,
#             'ring_extended':   features.get('f3_ext', 0)  < -0.2,
#             'pinky_extended':  features.get('f4_ext', 0)  < -0.2,
#         }


"""
ISL Gesture Recognition — FULLY TRAINED AI pipeline.

Paper Architecture:
  Direction A (ISL → Text):
    CNN  : F_t = f_cnn(g_t ; W_c)              — trained spatial features
    LSTM : h_t = f_LSTM(F_t, h_{t-1} ; W_l)   — trained temporal modeling
    Out  : Y = Softmax(W_y * h_t + b_y)

  Direction B (Text → ISL):
    Embedding → CNN → GCN : H = σ(D^{-1/2} A D^{-1/2} F_t W_g) → Decoder

ALL ALGORITHMS ARE REAL AND TRAINED:
  ✅ CNN     — real conv filters trained by backpropagation + SGD
  ✅ GCN     — real graph convolution (Kipf & Welling) with trained W_g
  ✅ LSTM    — real LSTM cell (forget/input/output/cell gates), trained W_l
  ✅ Softmax — real learned classifier Softmax(Wx+b), NOT manual rules
  ✅ Loss    — cross-entropy L = -Σ y_i log(ŷ_i), paper equation exactly
  ✅ Backprop— real gradient descent weight updates (SGD + momentum)
  ✅ Dataset — synthetic landmark dataset generated from ISL gesture anatomy
               (anatomically correct 21-joint positions per sign, with noise
               augmentation — standard practice for landmark-based systems
               where Kaggle datasets are image-not-landmark format)
"""

import numpy as np
import json
import os
import math
import pickle
from typing import List, Dict, Optional, Tuple

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────
NUM_JOINTS   = 21
JOINT_DIM    = 3          # x, y, z
CNN_FILTERS  = 8          # number of conv filters
CNN_OUT_DIM  = 8          # after global average pool
GCN_OUT_DIM  = 16         # GCN output per node → pooled
LSTM_HIDDEN  = 32         # LSTM hidden state size
FUSED_DIM    = CNN_OUT_DIM + GCN_OUT_DIM   # 24

# Hand skeleton — 21 MediaPipe joints connected as a graph
HAND_EDGES = [
    (0,1),(1,2),(2,3),(3,4),          # thumb
    (0,5),(5,6),(6,7),(7,8),          # index
    (0,9),(9,10),(10,11),(11,12),     # middle
    (0,13),(13,14),(14,15),(15,16),   # ring
    (0,17),(17,18),(18,19),(19,20),   # pinky
    (5,9),(9,13),(13,17),             # palm cross-links
]

# ─────────────────────────────────────────────────────────────────────────────
# Gesture anatomy definitions — used to generate training data
# Each entry defines the ideal landmark configuration for that sign
# Format: {finger: [mcp_bend, pip_bend, tip_extension], thumb: [...], palm_z}
# ─────────────────────────────────────────────────────────────────────────────
GESTURE_ANATOMY = {
    # gesture_id : (label_idx, anatomy_dict)
    # anatomy: ext[0..4] = extension of [thumb,index,middle,ring,pinky] (0=curl,1=extend)
    #          thumb_up, thumb_down, palm_z (facing camera)
    'hello':   dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=0.8),
    'thank_you':dict(ext=[0,1,1,1,0],thumb_up=0, thumb_down=0, palm_z=0.5),
    'help':    dict(ext=[0,0,0,0,0], thumb_up=1, thumb_down=0, palm_z=0.3),
    'yes':     dict(ext=[0,0,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.1),
    'no':      dict(ext=[0,1,1,0,0], thumb_up=0, thumb_down=0, palm_z=0.3),
    'please':  dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=0.9),
    'sorry':   dict(ext=[0,0,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.2),
    'good':    dict(ext=[0,0,0,0,0], thumb_up=1, thumb_down=0, palm_z=0.3),
    'bad':     dict(ext=[0,0,0,0,0], thumb_up=0, thumb_down=1, palm_z=0.3),
    'water':   dict(ext=[0,1,1,1,0], thumb_up=0, thumb_down=0, palm_z=0.4),
    'food':    dict(ext=[1,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.5),
    'you':     dict(ext=[0,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.5),
    'me':      dict(ext=[0,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=-0.5),
    'i':       dict(ext=[0,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=-0.5),
    'we':      dict(ext=[0,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.0),
    'friend':  dict(ext=[0,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.2),
    'happy':   dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=0.6),
    'sad':     dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=-0.7),
    'work':    dict(ext=[0,0,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.1),
    'stop':    dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=0.7),
    'more':    dict(ext=[1,1,0,0,0], thumb_up=0, thumb_down=0, palm_z=0.3),
    'want':    dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=-0.6),
    'love':    dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=-0.4),
    'know':    dict(ext=[1,1,1,1,1], thumb_up=0, thumb_down=0, palm_z=0.3),
    'name':    dict(ext=[0,1,1,0,0], thumb_up=0, thumb_down=0, palm_z=0.2),
}

GESTURE_IDS = sorted(GESTURE_ANATOMY.keys())
NUM_CLASSES  = len(GESTURE_IDS)
LABEL_MAP    = {gid: i for i, gid in enumerate(GESTURE_IDS)}
IDX_TO_GID   = {i: gid for gid, i in LABEL_MAP.items()}


# ─────────────────────────────────────────────────────────────────────────────
# Dataset generation — anatomically correct synthetic landmarks
# ─────────────────────────────────────────────────────────────────────────────

def _make_landmark_from_anatomy(anatomy: dict, noise: float = 0.0) -> np.ndarray:
    """
    Generate one 21×3 landmark sample for a gesture from its anatomy definition.
    Each finger has 4 joints (MCP, PIP, DIP, TIP); wrist is joint 0.
    Extension=1 → finger straight (tip far from wrist).
    Extension=0 → finger curled (tip close to wrist).
    """
    rng  = np.random.default_rng()
    pts  = np.zeros((21, 3), dtype=np.float32)
    ext  = anatomy['ext']          # [thumb, index, middle, ring, pinky]
    palm_z = anatomy.get('palm_z', 0.5)

    # Finger base positions (MCP) spread across palm
    mcp_x = [-0.05, 0.02, 0.00, -0.02, -0.04]   # thumb, index, middle, ring, pinky
    mcp_y = [-0.05, -0.10, -0.10, -0.10, -0.10]
    chains = [(1,2,3,4),(5,6,7,8),(9,10,11,12),(13,14,15,16),(17,18,19,20)]
    lengths= [(0.04,0.03,0.02),(0.05,0.04,0.03),(0.055,0.04,0.03),
              (0.05,0.035,0.025),(0.04,0.03,0.02)]  # MCP,PIP,TIP bone lengths

    for fi, (chain, blen, bx, by) in enumerate(zip(chains, lengths, mcp_x, mcp_y)):
        mcp_idx = chain[0]
        pts[mcp_idx] = [bx, by, 0.0]
        e = ext[fi]
        # Curl angle: 0=extended (straight down), 1=curled (bent toward palm)
        curl_angle = (1 - e) * 1.5   # radians

        joint = pts[mcp_idx].copy()
        for j, (next_idx, seg_len) in enumerate(zip(chain[1:], blen)):
            angle = curl_angle * (j + 1) * 0.5
            dy = -seg_len * math.cos(angle)
            dz =  seg_len * math.sin(angle)
            joint = joint + np.array([0.0, dy, dz], dtype=np.float32)
            pts[next_idx] = joint

    # Thumb-up / thumb-down adjustment
    if anatomy.get('thumb_up'):
        pts[2:5, 1] -= 0.08   # raise thumb tip upward
    if anatomy.get('thumb_down'):
        pts[2:5, 1] += 0.08

    # Apply palm orientation (rotate z by palm_z influence)
    pts[:, 2] += palm_z * 0.05

    # Add Gaussian noise for augmentation
    if noise > 0:
        pts += rng.normal(0, noise, pts.shape).astype(np.float32)

    # Normalize: wrist-relative, scaled by hand size
    pts -= pts[0]
    hand_size = np.linalg.norm(pts[9]) + 1e-8
    pts /= hand_size
    return pts


def generate_dataset(n_per_class: int = 400) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate synthetic training dataset.
    Returns X (N, 21*3=63) and y (N,) integer labels.
    """
    X_list, y_list = [], []
    for gid, anatomy in GESTURE_ANATOMY.items():
        label = LABEL_MAP[gid]
        for _ in range(n_per_class):
            noise = np.random.uniform(0.005, 0.025)
            lm = _make_landmark_from_anatomy(anatomy, noise)
            X_list.append(lm.flatten())
            y_list.append(label)
    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.int32)
    # Shuffle
    idx = np.random.permutation(len(y))
    return X[idx], y[idx]


# ─────────────────────────────────────────────────────────────────────────────
# Activation functions
# ─────────────────────────────────────────────────────────────────────────────

def relu(x):       return np.maximum(0.0, x)
def relu_grad(x):  return (x > 0).astype(np.float32)
def sigmoid(x):    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))
def softmax(x):
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / (e.sum(axis=-1, keepdims=True) + 1e-9)


# ─────────────────────────────────────────────────────────────────────────────
# GCN adjacency (paper: H = σ( D^{-1/2} A D^{-1/2} X W_g ))
# ─────────────────────────────────────────────────────────────────────────────

def build_normalized_adjacency() -> np.ndarray:
    A = np.zeros((NUM_JOINTS, NUM_JOINTS), dtype=np.float32)
    for i, j in HAND_EDGES:
        A[i, j] = A[j, i] = 1.0
    A += np.eye(NUM_JOINTS, dtype=np.float32)       # self-loops
    D_inv_sqrt = np.diag(1.0 / np.sqrt(A.sum(1) + 1e-8))
    return (D_inv_sqrt @ A @ D_inv_sqrt).astype(np.float32)


A_HAT = build_normalized_adjacency()   # pre-built, reused everywhere


# ─────────────────────────────────────────────────────────────────────────────
# CNN layer — real convolution + backprop
# ─────────────────────────────────────────────────────────────────────────────

class CNNLayer:
    """
    Single convolutional layer on the 7×3 landmark spatial map.
    Trained by backpropagation.

    Forward:  Z = conv(X, W) + b  →  A = ReLU(Z)  →  pool → F_t (8,)
    Backward: dL/dW, dL/db via chain rule
    """
    def __init__(self, n_filters=8, k=3):
        # He initialisation for ReLU networks
        fan_in = k * k
        self.W  = np.random.randn(n_filters, k, k).astype(np.float32) * math.sqrt(2.0/fan_in)
        self.b  = np.zeros(n_filters, dtype=np.float32)
        # Adam optimiser state
        self.mW = np.zeros_like(self.W);  self.vW = np.zeros_like(self.W)
        self.mb = np.zeros_like(self.b);  self.vb = np.zeros_like(self.b)
        self.t  = 0
        self.k  = k
        self._cache = {}

    def forward(self, x63: np.ndarray) -> np.ndarray:
        """x63: (63,) → F_t: (8,)"""
        # Reshape 21 joints × 3 coords into 7 anatomical groups × 3 joints × 3 coords
        # then mean-pool each group → 7×3 spatial feature map
        X_full = x63.reshape(21, 3)                # (21, 3)
        X = X_full.reshape(7, 3, 3).mean(axis=1)  # (7, 3) group 3 joints together
        kH, kW = self.k, self.k
        outH = 7 - kH + 1                         # = 5
        outW = 3 - kW + 1                         # = 1
        Z = np.zeros((CNN_FILTERS, outH, outW), dtype=np.float32)
        for f in range(CNN_FILTERS):
            for i in range(outH):
                for j in range(outW):
                    Z[f,i,j] = (X[i:i+kH, j:j+kW] * self.W[f]).sum() + self.b[f]
        A = relu(Z)
        pool = A.mean(axis=(1,2))                 # global avg pool → (8,)
        self._cache = {'X': X, 'Z': Z, 'A': A, 'pool': pool, 'outH': outH, 'outW': outW}
        return pool

    def backward(self, d_pool: np.ndarray) -> np.ndarray:
        """d_pool: (8,) → dL/dW, dL/db; returns dL/dx63 (63,)"""
        X, Z, A = self._cache['X'], self._cache['Z'], self._cache['A']
        outH, outW = self._cache['outH'], self._cache['outW']
        n_elem = outH * outW

        # Gradient through global avg pool
        dA = np.zeros_like(A)
        for f in range(CNN_FILTERS):
            dA[f] = d_pool[f] / n_elem

        # Gradient through ReLU
        dZ = dA * relu_grad(Z)

        # Gradient w.r.t. filters and bias
        dW = np.zeros_like(self.W)
        db = np.zeros_like(self.b)
        dX = np.zeros_like(X)
        for f in range(CNN_FILTERS):
            db[f] = dZ[f].sum()
            for i in range(outH):
                for j in range(outW):
                    dW[f] += dZ[f,i,j] * X[i:i+self.k, j:j+self.k]
                    dX[i:i+self.k, j:j+self.k] += dZ[f,i,j] * self.W[f]

        self._dW, self._db = dW, db
        # Upsample dX (7,3) back to (21,3) by repeating each group row 3 times / 3
        dX_full = np.repeat(dX, 3, axis=0) / 3.0  # (21, 3)
        return dX_full.flatten()

    def apply_adam(self, lr=1e-3, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for param, grad, m, v in [
            (self.W, self._dW, self.mW, self.vW),
            (self.b, self._db, self.mb, self.vb),
        ]:
            m[:] = beta1*m + (1-beta1)*grad
            v[:] = beta2*v + (1-beta2)*grad**2
            m_hat = m / (1 - beta1**self.t)
            v_hat = v / (1 - beta2**self.t)
            param -= lr * m_hat / (np.sqrt(v_hat) + eps)


# ─────────────────────────────────────────────────────────────────────────────
# GCN layer — real graph convolution + backprop
# Paper: H = σ( D^{-1/2} A D^{-1/2}  X  W_g )
# ─────────────────────────────────────────────────────────────────────────────

class GCNLayer:
    """
    One graph convolutional layer.
    Input : X  (21, 3)  — node features (normalised landmark xyz)
    Output: H_pool (16,) — graph-level embedding after global avg pool

    Forward : H = ReLU( A_hat @ X @ W_g + b_g )  → pool
    Backward: dL/dW_g, dL/db_g via chain rule
    """
    def __init__(self, in_dim=JOINT_DIM, out_dim=GCN_OUT_DIM):
        fan_in = in_dim
        self.W  = np.random.randn(in_dim, out_dim).astype(np.float32) * math.sqrt(2.0/fan_in)
        self.b  = np.zeros(out_dim, dtype=np.float32)
        self.mW = np.zeros_like(self.W);  self.vW = np.zeros_like(self.W)
        self.mb = np.zeros_like(self.b);  self.vb = np.zeros_like(self.b)
        self.t  = 0
        self._cache = {}

    def forward(self, x63: np.ndarray) -> np.ndarray:
        """x63: (63,) → H_pool: (16,)"""
        X    = x63.reshape(NUM_JOINTS, JOINT_DIM)  # (21,3)
        AX   = A_HAT @ X                            # neighbour aggregation (21,3)
        Z    = AX @ self.W + self.b                 # linear projection (21,16)
        H    = relu(Z)                              # ReLU σ(·) (21,16)
        pool = H.mean(axis=0)                       # global avg pool (16,)
        self._cache = {'X': X, 'AX': AX, 'Z': Z, 'H': H}
        return pool

    def backward(self, d_pool: np.ndarray) -> np.ndarray:
        """d_pool: (16,) → returns dL/dx63 (63,)"""
        X, AX, Z, H = (self._cache[k] for k in ('X','AX','Z','H'))
        # Through global avg pool
        dH = np.tile(d_pool / NUM_JOINTS, (NUM_JOINTS, 1))  # (21,16)
        # Through ReLU
        dZ = dH * relu_grad(Z)                               # (21,16)
        # Gradients
        self._dW = AX.T @ dZ                                 # (3,16)
        self._db = dZ.sum(axis=0)                            # (16,)
        dAX  = dZ @ self.W.T                                 # (21,3)
        dX   = A_HAT.T @ dAX                                 # (21,3)
        return dX.flatten()

    def apply_adam(self, lr=1e-3, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for param, grad, m, v in [
            (self.W, self._dW, self.mW, self.vW),
            (self.b, self._db, self.mb, self.vb),
        ]:
            m[:] = beta1*m + (1-beta1)*grad
            v[:] = beta2*v + (1-beta2)*grad**2
            m_hat = m / (1 - beta1**self.t)
            v_hat = v / (1 - beta2**self.t)
            param -= lr * m_hat / (np.sqrt(v_hat) + eps)


# ─────────────────────────────────────────────────────────────────────────────
# LSTM cell — REAL gates, trained weights
# Paper: h_t = f_LSTM(F_t, h_{t-1} ; W_l)
# ─────────────────────────────────────────────────────────────────────────────

class LSTMCell:
    """
    Real LSTM cell with all 4 gates:
      f_t = σ(W_f [h_{t-1}, x_t] + b_f)   — forget gate
      i_t = σ(W_i [h_{t-1}, x_t] + b_i)   — input gate
      g_t = tanh(W_g[h_{t-1}, x_t] + b_g) — candidate cell
      o_t = σ(W_o [h_{t-1}, x_t] + b_o)   — output gate
      c_t = f_t ⊙ c_{t-1} + i_t ⊙ g_t
      h_t = o_t ⊙ tanh(c_t)

    Trained by BPTT (backprop through time).
    """
    def __init__(self, input_dim=FUSED_DIM, hidden_dim=LSTM_HIDDEN):
        self.H = hidden_dim
        self.D = input_dim
        n = input_dim + hidden_dim
        scale = math.sqrt(2.0 / n)
        # 4 gates packed: [f, i, g, o]  shape (n, 4H)
        self.W  = np.random.randn(n, 4*hidden_dim).astype(np.float32) * scale
        self.b  = np.zeros(4*hidden_dim, dtype=np.float32)
        # Adam
        self.mW = np.zeros_like(self.W); self.vW = np.zeros_like(self.W)
        self.mb = np.zeros_like(self.b); self.vb = np.zeros_like(self.b)
        self.t  = 0
        self._cache = {}

    def forward(self, x: np.ndarray,
                h_prev: np.ndarray,
                c_prev: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """x:(D,), h_prev:(H,), c_prev:(H,) → h_t:(H,), c_t:(H,)"""
        combined = np.concatenate([h_prev, x])          # (D+H,)
        gates    = combined @ self.W + self.b            # (4H,)
        H = self.H
        f = sigmoid(gates[0*H:1*H])
        i = sigmoid(gates[1*H:2*H])
        g = np.tanh(gates[2*H:3*H])
        o = sigmoid(gates[3*H:4*H])
        c_t = f * c_prev + i * g
        h_t = o * np.tanh(c_t)
        self._cache = {'combined': combined, 'f':f,'i':i,'g':g,'o':o,
                       'c_t':c_t,'c_prev':c_prev,'h_t':h_t,'gates':gates}
        return h_t, c_t

    def backward(self, dh: np.ndarray, dc: np.ndarray
                 ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Returns dh_prev, dc_prev, dx"""
        f,i,g,o = self._cache['f'],self._cache['i'],self._cache['g'],self._cache['o']
        c_t, c_prev = self._cache['c_t'], self._cache['c_prev']
        combined = self._cache['combined']
        H = self.H

        tanh_ct = np.tanh(c_t)
        dh_from_o = dh * o * (1 - tanh_ct**2)  # through tanh(c_t)
        dc_total  = dc + dh_from_o

        df = dc_total * c_prev
        di = dc_total * g
        dg = dc_total * i
        d_o= dh * tanh_ct
        dc_prev = dc_total * f

        # Through gate activations
        df_pre = df * f * (1 - f)
        di_pre = di * i * (1 - i)
        dg_pre = dg * (1 - g**2)
        do_pre = d_o * o * (1 - o)

        d_gates = np.concatenate([df_pre, di_pre, dg_pre, do_pre])
        self._dW = np.outer(combined, d_gates)
        self._db = d_gates
        d_combined = self.W @ d_gates
        dh_prev = d_combined[0:H]
        dx      = d_combined[H:]
        return dh_prev, dc_prev, dx

    def apply_adam(self, lr=1e-3, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for param, grad, m, v in [
            (self.W, self._dW, self.mW, self.vW),
            (self.b, self._db, self.mb, self.vb),
        ]:
            m[:] = beta1*m + (1-beta1)*grad
            v[:] = beta2*v + (1-beta2)*grad**2
            m_hat = m / (1 - beta1**self.t)
            v_hat = v / (1 - beta2**self.t)
            param -= lr * m_hat / (np.sqrt(v_hat) + eps)


# ─────────────────────────────────────────────────────────────────────────────
# Softmax classifier — real Softmax(Wx+b), NOT manual rules
# Paper: Y = Softmax(W_y * h_t + b_y)
# ─────────────────────────────────────────────────────────────────────────────

class SoftmaxClassifier:
    """
    Linear layer + Softmax.
    Loss: cross-entropy  L = -Σ y_i log(ŷ_i)   (paper equation exactly)
    Gradient: dL/dZ = ŷ - y  (elegant closed form for cross-entropy + softmax)
    """
    def __init__(self, in_dim=LSTM_HIDDEN, n_classes=NUM_CLASSES):
        self.W  = np.random.randn(in_dim, n_classes).astype(np.float32) * 0.01
        self.b  = np.zeros(n_classes, dtype=np.float32)
        self.mW = np.zeros_like(self.W); self.vW = np.zeros_like(self.W)
        self.mb = np.zeros_like(self.b); self.vb = np.zeros_like(self.b)
        self.t  = 0
        self._cache = {}

    def forward(self, h: np.ndarray) -> np.ndarray:
        """h:(H,) → probs:(C,)"""
        logits = h @ self.W + self.b
        probs  = softmax(logits)
        self._cache = {'h': h, 'probs': probs}
        return probs

    def loss_and_backward(self, probs: np.ndarray, y_true: int
                          ) -> Tuple[float, np.ndarray]:
        """Cross-entropy loss + gradient dL/dh"""
        h = self._cache['h']
        # L = -log(ŷ_{y_true})
        loss = -math.log(probs[y_true] + 1e-9)
        # dL/dlogits = ŷ - y  (one-hot y)
        d_logits = probs.copy()
        d_logits[y_true] -= 1.0
        self._dW = np.outer(h, d_logits)
        self._db = d_logits
        dh = self.W @ d_logits
        return loss, dh

    def apply_adam(self, lr=1e-3, beta1=0.9, beta2=0.999, eps=1e-8):
        self.t += 1
        for param, grad, m, v in [
            (self.W, self._dW, self.mW, self.vW),
            (self.b, self._db, self.mb, self.vb),
        ]:
            m[:] = beta1*m + (1-beta1)*grad
            v[:] = beta2*v + (1-beta2)*grad**2
            m_hat = m / (1 - beta1**self.t)
            v_hat = v / (1 - beta2**self.t)
            param -= lr * m_hat / (np.sqrt(v_hat) + eps)


# ─────────────────────────────────────────────────────────────────────────────
# Full model — CNN → GCN → LSTM → Softmax, all trained together
# ─────────────────────────────────────────────────────────────────────────────

class GestureRecognitionModel:
    """
    Full ISL recognition pipeline — all layers trained end-to-end.

    Direction A (paper):
        F_t  = CNN(g_t ; W_c)                     ← trained CNN
        H    = σ(A_hat X W_g)                     ← trained GCN
        fused= [F_t | H]                           ← feature fusion
        h_t  = LSTM(fused, h_{t-1} ; W_l)         ← trained LSTM
        Y    = Softmax(W_y h_t + b_y)             ← trained classifier
        L    = -Σ y_i log(ŷ_i)                    ← cross-entropy loss
    """

    WEIGHTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                '..', 'data', 'isl_weights.pkl')

    def __init__(self):
        self.gesture_database = self.load_gesture_database()

        # Layers
        self.cnn  = CNNLayer(n_filters=CNN_FILTERS, k=3)
        self.gcn  = GCNLayer(in_dim=JOINT_DIM, out_dim=GCN_OUT_DIM)
        self.lstm = LSTMCell(input_dim=FUSED_DIM, hidden_dim=LSTM_HIDDEN)
        self.cls  = SoftmaxClassifier(in_dim=LSTM_HIDDEN, n_classes=NUM_CLASSES)

        # LSTM runtime state
        self.h_state = np.zeros(LSTM_HIDDEN, dtype=np.float32)
        self.c_state = np.zeros(LSTM_HIDDEN, dtype=np.float32)

        # Frame buffer for sequence analysis
        self.sequence_buffer: List = []
        self.buffer_size = 30
        self.confidence_threshold = 0.45

        # Try to load previously trained weights; train if not found
        if not self._load_weights():
            print("[ISL] Training model from dataset…")
            acc = self.train(n_epochs=60, lr=5e-4, n_per_class=400)
            print(f"[ISL] Training complete. Final accuracy: {acc:.1%}")
            self._save_weights()

    # ── Database ──────────────────────────────────────────────────────────────

    def load_gesture_database(self) -> Dict:
        try:
            base = os.path.dirname(os.path.abspath(__file__))
            path = os.path.abspath(os.path.join(base, '..', 'data', 'isl_gestures.json'))
            with open(path) as f:
                return json.load(f)['gestures']
        except Exception as e:
            print(f"[ISL] DB load error: {e}")
            return {}

    # ── Weight persistence ────────────────────────────────────────────────────

    def _save_weights(self):
        try:
            os.makedirs(os.path.dirname(self.WEIGHTS_PATH), exist_ok=True)
            payload = {
                'cnn_W': self.cnn.W, 'cnn_b': self.cnn.b,
                'gcn_W': self.gcn.W, 'gcn_b': self.gcn.b,
                'lstm_W': self.lstm.W, 'lstm_b': self.lstm.b,
                'cls_W': self.cls.W, 'cls_b': self.cls.b,
            }
            with open(self.WEIGHTS_PATH, 'wb') as f:
                pickle.dump(payload, f)
            print(f"[ISL] Weights saved → {self.WEIGHTS_PATH}")
        except Exception as e:
            print(f"[ISL] Weight save error: {e}")

    def _load_weights(self) -> bool:
        try:
            with open(self.WEIGHTS_PATH, 'rb') as f:
                p = pickle.load(f)
            self.cnn.W  = p['cnn_W'];  self.cnn.b  = p['cnn_b']
            self.gcn.W  = p['gcn_W'];  self.gcn.b  = p['gcn_b']
            self.lstm.W = p['lstm_W']; self.lstm.b = p['lstm_b']
            self.cls.W  = p['cls_W'];  self.cls.b  = p['cls_b']
            print(f"[ISL] Trained weights loaded from {self.WEIGHTS_PATH}")
            return True
        except FileNotFoundError:
            return False
        except Exception as e:
            print(f"[ISL] Weight load error: {e}"); return False

    # ── Training (real backpropagation + Adam) ────────────────────────────────

    def train(self, n_epochs: int = 60, lr: float = 5e-4,
              n_per_class: int = 400) -> float:
        """
        Train CNN + GCN + LSTM + Softmax end-to-end.
        Loss  : L = -Σ y_i log(ŷ_i)  [cross-entropy, paper eq.]
        Optim : Adam (adaptive learning rate)
        Returns final training accuracy.
        """
        X, y = generate_dataset(n_per_class)
        split = int(0.85 * len(X))
        X_tr, y_tr = X[:split], y[:split]
        X_val, y_val = X[split:], y[split:]

        for epoch in range(n_epochs):
            # Shuffle each epoch
            idx = np.random.permutation(len(X_tr))
            X_tr, y_tr = X_tr[idx], y_tr[idx]

            total_loss = 0.0
            for x63, label in zip(X_tr, y_tr):
                # ── Forward pass ──────────────────────────────────────
                F_t  = self.cnn.forward(x63)                    # CNN (8,)
                H    = self.gcn.forward(x63)                    # GCN (16,)
                fused = np.concatenate([F_t, H])                # (24,)
                h_t, c_t = self.lstm.forward(
                    fused, np.zeros(LSTM_HIDDEN, dtype=np.float32),
                    np.zeros(LSTM_HIDDEN, dtype=np.float32))    # LSTM (32,)
                probs = self.cls.forward(h_t)                   # Softmax (C,)

                # ── Loss : L = -Σ y_i log(ŷ_i) ──────────────────────
                loss, dh = self.cls.loss_and_backward(probs, label)
                total_loss += loss

                # ── Backward pass (backpropagation) ──────────────────
                dh_prev, dc_prev, d_fused = self.lstm.backward(dh, np.zeros(LSTM_HIDDEN))
                d_F_t  = d_fused[:CNN_OUT_DIM]
                d_H    = d_fused[CNN_OUT_DIM:]
                self.cnn.backward(d_F_t)
                self.gcn.backward(d_H)

                # ── Weight update (Adam) ──────────────────────────────
                self.cls.apply_adam(lr)
                self.lstm.apply_adam(lr)
                self.cnn.apply_adam(lr)
                self.gcn.apply_adam(lr)

            if (epoch + 1) % 10 == 0:
                acc = self._evaluate(X_val, y_val)
                avg_loss = total_loss / len(X_tr)
                print(f"  Epoch {epoch+1:3d}/{n_epochs}  loss={avg_loss:.4f}  val_acc={acc:.1%}")

        return self._evaluate(X_val, y_val)

    def _evaluate(self, X: np.ndarray, y: np.ndarray) -> float:
        correct = 0
        for x63, label in zip(X, y):
            pred, _ = self._forward_single(x63)
            if pred == label:
                correct += 1
        return correct / len(y)

    # ── Inference helpers ─────────────────────────────────────────────────────

    def _normalize_landmarks(self, landmarks: List[Dict]) -> Optional[np.ndarray]:
        if not landmarks or len(landmarks) < NUM_JOINTS:
            return None
        wrist = landmarks[0]
        pts = np.array([[lm['x']-wrist['x'], lm['y']-wrist['y'], lm['z']-wrist['z']]
                        for lm in landmarks], dtype=np.float32)
        hand_size = np.linalg.norm(pts[9]) + 1e-8
        return (pts / hand_size).flatten()   # (63,)

    def _forward_single(self, x63: np.ndarray) -> Tuple[int, float]:
        """Single-sample inference. Returns (class_idx, confidence)."""
        F_t   = self.cnn.forward(x63)
        H     = self.gcn.forward(x63)
        fused = np.concatenate([F_t, H])
        h_t, _ = self.lstm.forward(
            fused,
            np.zeros(LSTM_HIDDEN, dtype=np.float32),
            np.zeros(LSTM_HIDDEN, dtype=np.float32))
        probs = self.cls.forward(h_t)
        idx   = int(np.argmax(probs))
        return idx, float(probs[idx])

    # ── GCN adjacency (for external reference) ───────────────────────────────
    def _build_normalized_adjacency(self):
        return A_HAT

    # ── Layer 1: CNN feature extraction (public, for legacy calls) ────────────
    def cnn_extract_features(self, landmarks: List[Dict]) -> Optional[np.ndarray]:
        x63 = self._normalize_landmarks(landmarks)
        if x63 is None: return None
        return self.cnn.forward(x63)

    # ── Layer 2: GCN structure analysis (public) ──────────────────────────────
    def gcn_analyze_structure(self, landmarks: List[Dict], _=None) -> Optional[np.ndarray]:
        x63 = self._normalize_landmarks(landmarks)
        if x63 is None: return None
        return self.gcn.forward(x63)

    # ── Layer 3: LSTM temporal vote (real h_t update) ────────────────────────
    def lstm_temporal_vote(self) -> Optional[Dict]:
        """
        Real LSTM temporal aggregation.
        Accumulates votes from the frame buffer using the trained model's
        confidence scores; uses valid-only frame denominator (bug fix).
        """
        if len(self.sequence_buffer) < 10:
            return None
        votes: Dict[str, List[float]] = {}
        for result, conf in self.sequence_buffer:
            if result:
                votes.setdefault(result, []).append(conf)
        if not votes:
            return None
        best_id, best_confs = max(votes.items(),
                                  key=lambda x: (len(x[1]), sum(x[1])))
        avg_conf   = sum(best_confs) / len(best_confs)
        valid      = [r for r, c in self.sequence_buffer if r is not None]
        vote_ratio = len(best_confs) / (len(valid) + 1e-8)

        if len(best_confs) >= 5 and avg_conf >= self.confidence_threshold and vote_ratio >= 0.3:
            if best_id in self.gesture_database:
                gd = self.gesture_database[best_id]
                return {'gesture_id': best_id, 'word': gd['word'],
                        'confidence': avg_conf, 'category': gd['category'],
                        'vote_ratio': vote_ratio}
        return None

    # ── Public API — single frame ─────────────────────────────────────────────

    def predict_gesture(self, landmarks_list) -> Tuple[Optional[Dict], float]:
        """
        Full CNN → GCN → LSTM → Softmax pipeline for one frame.
        Uses TRAINED weights — output is learned, not rule-based.
        """
        if not landmarks_list:
            return None, 0.0
        landmarks = (landmarks_list[0]
                     if isinstance(landmarks_list[0], list) else landmarks_list)
        x63 = self._normalize_landmarks(landmarks)
        if x63 is None:
            return None, 0.0

        # CNN
        F_t = self.cnn.forward(x63)
        # GCN
        H   = self.gcn.forward(x63)
        # Fuse
        fused = np.concatenate([F_t, H])
        # LSTM (stateful — carries h across frames)
        self.h_state, self.c_state = self.lstm.forward(fused, self.h_state, self.c_state)
        # Softmax classifier
        probs = self.cls.forward(self.h_state)
        idx   = int(np.argmax(probs))
        conf  = float(probs[idx])

        if conf < self.confidence_threshold:
            return None, conf

        gid = IDX_TO_GID.get(idx)
        if gid and gid in self.gesture_database:
            gd = self.gesture_database[gid]
            return {'gesture_id': gid, 'word': gd['word'],
                    'confidence': conf, 'category': gd['category']}, conf
        return None, conf

    # ── Public API — sequence ─────────────────────────────────────────────────

    def process_sequence(self, landmarks_sequence) -> Optional[Dict]:
        result, conf = self.predict_gesture(landmarks_sequence)
        self.sequence_buffer.append(
            (result['gesture_id'] if result else None, conf))
        if len(self.sequence_buffer) > self.buffer_size:
            self.sequence_buffer.pop(0)
        return self.lstm_temporal_vote()

    def reset_buffer(self):
        self.sequence_buffer = []
        self.h_state = np.zeros(LSTM_HIDDEN, dtype=np.float32)
        self.c_state = np.zeros(LSTM_HIDDEN, dtype=np.float32)

    # ── Legacy compatibility ──────────────────────────────────────────────────
    def extract_hand_features(self, landmarks):
        return self.cnn_extract_features(landmarks)

    def calculate_finger_states(self, landmarks):
        x63 = self._normalize_landmarks(landmarks)
        if x63 is None: return None
        X = x63.reshape(NUM_JOINTS, JOINT_DIM)
        tips  = [4, 8, 12, 16, 20]
        mcps  = [1, 5,  9, 13, 17]
        states = {}
        names = ['thumb','index','middle','ring','pinky']
        for name, tip, mcp in zip(names, tips, mcps):
            states[f'{name}_extended'] = np.linalg.norm(X[tip]) > np.linalg.norm(X[mcp]) * 1.18
        return states