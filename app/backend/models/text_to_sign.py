# """
# TextToSignConverter — Direction B pipeline (paper Section 1).

# NLP Processing:
#   1. Language detection (Devanagari vs Latin)
#   2. ISL Gloss conversion — remove function words, apply topic-comment grammar
#   3. Word → gesture_id lookup (300+ English words, 100+ Hindi words)
#   4. Fingerspell fallback for unknown words
# """

# import json, os, re
# from typing import List, Dict

# # ──────────────────────────────────────────────────────────────────────────────
# # ENGLISH → gesture_id   (300+ entries)
# # ──────────────────────────────────────────────────────────────────────────────
# EN = {
#   # pronouns
#   'i':'i','me':'me','my':'me','myself':'me','mine':'me',
#   'you':'you','your':'you','yours':'you','yourself':'you',
#   'we':'we','our':'we','us':'we','ours':'we',
#   'he':'he','him':'he','his':'he',
#   'she':'her','her':'she','hers':'she',
#   'they':'they','them':'they','their':'they','theirs':'they',

#   # greetings
#   'hello':'hello','hi':'hello','hey':'hello','greetings':'hello',
#   'namaste':'hello','howdy':'hello','sup':'hello',

#   # courtesy
#   'thank':'thank_you','thanks':'thank_you','thankyou':'thank_you',
#   'thank_you':'thank_you','grateful':'thank_you','appreciate':'thank_you',
#   'please':'please','kindly':'please','request':'please',
#   'sorry':'sorry','apologize':'sorry','apology':'sorry',
#   'forgive':'sorry','excuse':'sorry','pardon':'sorry','regret':'sorry',
#   'welcome':'hello',

#   # responses
#   'yes':'yes','ok':'yes','okay':'yes','sure':'yes','yep':'yes',
#   'yup':'yes','correct':'yes','right':'yes','agree':'yes',
#   'absolutely':'yes','definitely':'yes','affirmative':'yes','fine':'yes',
#   'no':'no','nope':'no','nah':'no','never':'no','disagree':'no','negative':'no',

#   # questions
#   'what':'what','whats':"what",'whatever':'what',
#   'where':'where','wherever':'where',
#   'when':'when','whenever':'when',
#   'how':'how','however':'how',
#   'who':'who','whoever':'who',
#   'why':'why','name':'name','named':'name','call':'name',

#   # actions - meeting/movement
#   'meet':'meet','meeting':'meet','met':'meet','greet':'meet','encounter':'meet',
#   'come':'come','came':'come','coming':'come','arrive':'come','return':'come',
#   'go':'go','went':'go','going':'go','leave':'go','depart':'go',
#   'walk':'walk','walking':'walk','run':'walk','move':'walk',
#   'stop':'stop','stopped':'stop','halt':'stop','end':'stop','quit':'stop',
#   'wait':'wait','waiting':'wait','hold':'wait','pause':'wait',

#   # actions - communication
#   'speak':'speak','talk':'speak','say':'speak','tell':'speak','said':'speak',
#   'ask':'speak','asking':'speak','discuss':'speak','chat':'speak',
#   'see':'see','look':'see','watch':'see','saw':'see','looking':'see',
#   'hear':'hear','listen':'hear','heard':'hear','listening':'hear',
#   'understand':'understand','understood':'understand','comprehend':'understand',
#   'know':'know','knew':'know','knowledge':'know','aware':'know',
#   'think':'think','thought':'think','believe':'think','consider':'think',

#   # actions - daily
#   'eat':'food','eating':'food','ate':'food','have':'food','had':'food',
#   'drink':'water','drinking':'water','drank':'water','thirsty':'water',
#   'sleep':'sleep','sleeping':'sleep','slept':'sleep','rest':'sleep','nap':'sleep',
#   'work':'work','working':'work','worked':'work','job':'work','task':'work',
#   'study':'study','learn':'study','studying':'study','read':'study','write':'study',
#   'help':'help','assist':'help','support':'help','aid':'help','need':'help',
#   'want':'want','wanted':'want','wish':'want','desire':'want','need':'want',
#   'like':'like','liked':'like','enjoy':'like','prefer':'like','love':'love',
#   'hate':'bad','dislike':'bad','hate':'bad',

#   # time
#   'now':'now','right_now':'now','currently':'now','immediately':'now',
#   'later':'later','after':'later','soon':'later','eventually':'later',
#   'today':'today','tonight':'today',
#   'tomorrow':'tomorrow','next':'tomorrow',
#   'yesterday':'yesterday','last':'yesterday','before':'yesterday','ago':'yesterday',
#   'morning':'morning','morning':'morning','early':'morning',
#   'night':'night','evening':'night','tonight':'night','midnight':'night',
#   'time':'time','clock':'time','hour':'time','minute':'time','second':'time',
#   'day':'today','week':'today','month':'today','year':'today',

#   # emotions
#   'happy':'happy','joy':'happy','joyful':'happy','glad':'happy',
#   'excited':'happy','cheerful':'happy','delighted':'happy','pleased':'happy',
#   'sad':'sad','unhappy':'sad','upset':'sad','cry':'sad','crying':'sad',
#   'tears':'sad','depressed':'sad','miserable':'sad','miss':'sad',
#   'good':'good','great':'good','nice':'good','excellent':'good',
#   'wonderful':'good','fantastic':'good','awesome':'good','perfect':'good',
#   'best':'good','better':'good','positive':'good','beautiful':'good',
#   'bad':'bad','awful':'bad','terrible':'bad','horrible':'bad',
#   'worse':'bad','worst':'bad','ugly':'bad','poor':'bad','wrong':'bad',

#   # descriptors
#   'big':'big','large':'big','huge':'big','tall':'big','giant':'big',
#   'small':'small','little':'small','tiny':'small','short':'small','mini':'small',
#   'fast':'fast','quick':'fast','quickly':'fast','speed':'fast','rapid':'fast',
#   'slow':'slow','slowly':'slow','gradually':'slow',
#   'hot':'hot','warm':'hot','heat':'hot','fire':'hot',
#   'cold':'cold','cool':'cold','freeze':'cold','ice':'cold','winter':'cold',
#   'more':'more','much':'more','many':'more','lots':'more','extra':'more',
#   'finish':'finish','done':'finish','complete':'finish','over':'finish',

#   # needs / food
#   'food':'food','meal':'food','dinner':'food','lunch':'food','breakfast':'food',
#   'hungry':'food','hunger':'food','cook':'food','cooking':'food','rice':'food',
#   'bread':'food','eat':'food','snack':'food','fruit':'food',
#   'water':'water','juice':'water','tea':'water','coffee':'water','milk':'water',

#   # places
#   'home':'home','house':'home','room':'home','building':'home',
#   'school':'school','college':'school','university':'school','class':'school',
#   'hospital':'hospital','clinic':'hospital','doctor':'hospital','nurse':'hospital',
#   'office':'office','work':'work','shop':'home','market':'home',

#   # family / relations
#   'family':'family','mother':'mother','mom':'mother','mum':'mother','mama':'mother',
#   'father':'father','dad':'father','papa':'father','daddy':'father',
#   'brother':'brother','bro':'brother','sister':'sister','sis':'sister',
#   'son':'son','daughter':'daughter','child':'son','children':'son','kid':'son',
#   'friend':'friend','buddy':'friend','pal':'friend','mate':'friend',
#   'colleague':'friend','partner':'friend',

#   # numbers (words)
#   'one':'number_one','first':'number_one',
#   'two':'number_two','second':'number_two',
#   'three':'number_three','third':'number_three',
# }

# # ──────────────────────────────────────────────────────────────────────────────
# # HINDI → gesture_id   (100+ entries)
# # ──────────────────────────────────────────────────────────────────────────────
# HI = {
#   # pronouns
#   'मैं':'i','मुझे':'me','मेरा':'me','मेरी':'me','मेरे':'me','मुझको':'me',
#   'तुम':'you','तुमको':'you','आप':'you','तू':'you','तुम्हारा':'you','आपका':'you',
#   'हम':'we','हमारा':'we','हमें':'we',
#   'वह':'he','वो':'he','उसे':'he','उसका':'he',
#   'वे':'they','उन्हें':'they',

#   # greetings
#   'नमस्ते':'hello','नमस्कार':'hello','हेलो':'hello','हाय':'hello','प्रणाम':'hello',
#   'धन्यवाद':'thank_you','शुक्रिया':'thank_you','आभार':'thank_you','शुक्र':'thank_you',
#   'कृपया':'please','प्लीज':'please',
#   'माफ':'sorry','माफ़':'sorry','क्षमा':'sorry','खेद':'sorry','माफी':'sorry',

#   # responses
#   'हाँ':'yes','हां':'yes','जी':'yes','ठीक':'yes','सही':'yes','बिल्कुल':'yes',
#   'अच्छा':'yes','ज़रूर':'yes','हाँजी':'yes',
#   'नहीं':'no','नही':'no','मत':'no','ना':'no','नहीं':'no',

#   # questions
#   'क्या':'what','कैसे':'how','कैसा':'how','कैसी':'how',
#   'कहाँ':'where','कहां':'where',
#   'कब':'when','कभी':'when',
#   'कौन':'who','किसका':'who',
#   'क्यों':'why','क्यूं':'why',
#   'नाम':'name','नाम?':'name',

#   # actions
#   'मिलो':'meet','मिलना':'meet','मिले':'meet','मिलते':'meet',
#   'आओ':'come','आना':'come','आया':'come','आई':'come','आइए':'come',
#   'जाओ':'go','जाना':'go','गया':'go','गई':'go','चलो':'go',
#   'रुको':'stop','रुकना':'stop','बंद':'stop','खत्म':'finish',
#   'खाना':'food','खाओ':'food','खाया':'food','खाई':'food','भोजन':'food','भूख':'food',
#   'पानी':'water','पीना':'water','पीओ':'water',
#   'सोना':'sleep','सोओ':'sleep','आराम':'sleep','नींद':'sleep',
#   'काम':'work','कार्य':'work','नौकरी':'work',
#   'पढ़ना':'study','पढ़ो':'study','सीखना':'study','लिखना':'study',
#   'मदद':'help','सहायता':'help','बचाओ':'help',
#   'चाहिए':'want','चाहता':'want','चाहती':'want','चाहना':'want',

#   # time
#   'अभी':'now','अभी':'now','इस वक्त':'now','तुरंत':'now',
#   'बाद':'later','बाद में':'later','बाद में':'later','जल्दी':'later',
#   'आज':'today','आजकल':'today',
#   'कल':'tomorrow','अगला':'tomorrow',
#   'कल था':'yesterday','पहले':'yesterday','पिछला':'yesterday',
#   'सुबह':'morning','शाम':'night','रात':'night','शाम':'night',
#   'समय':'time','वक्त':'time','घंटा':'time','मिनट':'time',

#   # emotions
#   'खुश':'happy','प्रसन्न':'happy','खुशी':'happy','हर्षित':'happy',
#   'दुखी':'sad','उदास':'sad','रोना':'sad','दुःखी':'sad','दुख':'sad',
#   'अच्छा':'good','बढ़िया':'good','शानदार':'good','बेहतर':'good','सुंदर':'good',
#   'बुरा':'bad','खराब':'bad','बेकार':'bad','गलत':'bad',

#   # descriptors
#   'बड़ा':'big','बड़ी':'big','बड़े':'big','विशाल':'big',
#   'छोटा':'small','छोटी':'small','छोटे':'small',
#   'तेज':'fast','जल्दी':'fast','तेज़':'fast',
#   'धीरे':'slow','आहिस्ता':'slow','धीमा':'slow',
#   'गरम':'hot','गर्म':'hot',
#   'ठंडा':'cold','ठंडी':'cold','सर्दी':'cold',
#   'और':'more','ज़्यादा':'more','अधिक':'more',

#   # family
#   'माँ':'mother','मम्मी':'mother','माता':'mother','अम्मा':'mother',
#   'पिता':'father','पापा':'father','बाबा':'father','डैडी':'father',
#   'भाई':'brother','भैया':'brother','दादा':'brother',
#   'बहन':'sister','दीदी':'sister',
#   'बेटा':'son','बेटी':'daughter','बच्चा':'son','बच्चे':'son',
#   'परिवार':'family','कुटुम्ब':'family','घरवाले':'family',
#   'दोस्त':'friend','मित्र':'friend','यार':'friend','सखा':'friend',

#   # places
#   'घर':'home','घरेलू':'home',
#   'स्कूल':'school','विद्यालय':'school','कॉलेज':'school',
#   'अस्पताल':'hospital','डॉक्टर':'hospital',
#   'दफ्तर':'office','ऑफिस':'office',
# }

# # Hindi stop words — drop these, they carry no sign
# HI_STOP = {
#   'है','हैं','था','थी','थे','हो','हूँ','हूं','एक','की','का','के',
#   'में','को','से','पर','और','या','भी','तो','ने','यह','इस','उस',
#   'जो','जब','कि','की','अपना','अपनी','अपने','जैसे','लेकिन','परंतु',
#   'तथा','एवं','व','साथ','लिए','लिये','ही','तक','पर','पर','ऐसे','वैसे',
# }

# class TextToSignConverter:
#     def __init__(self):
#         self.gesture_database = self._load_db()
#         self.word_map = self._build_map()

#     def _load_db(self):
#         try:
#             base = os.path.dirname(os.path.abspath(__file__))
#             p = os.path.abspath(os.path.join(base,'..','data','isl_gestures.json'))
#             print("TextToSign loading:", p)
#             with open(p) as f:
#                 return json.load(f)['gestures']
#         except Exception as e:
#             print(f"DB load error: {e}"); return {}

#     def _build_map(self):
#         m = {}
#         # Canonical DB words
#         for gid, gdata in self.gesture_database.items():
#             m[gdata['word'].lower()] = gdata
#         # English aliases
#         for word, gid in EN.items():
#             if gid in self.gesture_database:
#                 m[word] = self.gesture_database[gid]
#         # Hindi aliases
#         for word, gid in HI.items():
#             if gid in self.gesture_database:
#                 m[word] = self.gesture_database[gid]
#         return m

#     # ── Language detection ────────────────────────────────────────────────────
#     def _is_hindi(self, text):
#         return any('\u0900' <= c <= '\u097F' for c in text)

#     # ── NLP: English ISL Gloss ────────────────────────────────────────────────
#     def _en_gloss(self, text):
#         text = text.lower().strip()
#         # Strip function words (ISL drops these)
#         drop = r'\b(is|am|are|was|were|will|shall|can|could|would|should|may|might|must|do|does|did|have|has|had|get|got|been|be|going|the|a|an|of|in|on|at|to|for|with|by|from|about|into|onto|upon|that|this|these|those|it|its|which|very|just|so|then|still|yet|also|even|only|both|either|neither|each|every|any|some|no|not|as|than|though|although|because|since|while|if|unless|until|after|before|during|without|within|between|among|through|across|over|under|above|below|behind|beside|along|against|around|near|far|here|there|now|then|again|always|never|often|sometimes|usually|already|soon|still|yet|finally|first|next|last|back)\b'
#         text = re.sub(drop, ' ', text)
#         tokens = [t for t in text.split() if t.strip()]

#         # ISL grammar reordering (topic-comment)
#         if 'what' in tokens and 'name' in tokens:
#             rest = [t for t in tokens if t not in ('what','name')]
#             return rest + ['name','what']
#         if 'what' in tokens and 'you' in tokens:
#             return ['you','what']
#         if 'how' in tokens and 'you' in tokens:
#             return ['you','how']
#         if 'where' in tokens and 'you' in tokens:
#             return ['you','where']
#         if 'when' in tokens and 'you' in tokens:
#             return ['you','when']
#         if 'who' in tokens:
#             return tokens + ['who']
#         if 'why' in tokens:
#             return tokens + ['why']
#         if 'you' in tokens and any(t in tokens for t in ('meet','want','like','go','come')):
#             rest = [t for t in tokens if t != 'you']
#             return ['you'] + rest
#         return tokens

#     # ── NLP: Hindi ISL Gloss ──────────────────────────────────────────────────
#     def _hi_gloss(self, text):
#         text = re.sub(r'[^\w\s\u0900-\u097F।?]', '', text)
#         tokens = [t for t in text.split() if t.strip()]
#         tokens = [t for t in tokens if t not in HI_STOP]

#         # Hindi ISL reordering
#         if 'नाम' in tokens and 'क्या' in tokens:
#             rest = [t for t in tokens if t not in ('नाम','क्या')]
#             return rest + ['नाम','क्या']
#         if 'क्या' in tokens and ('तुम' in tokens or 'आप' in tokens):
#             sub = 'तुम' if 'तुम' in tokens else 'आप'
#             rest = [t for t in tokens if t not in ('क्या', sub)]
#             return [sub] + rest + ['क्या']
#         return tokens

#     # ── Main conversion ───────────────────────────────────────────────────────
#     def text_to_gesture_sequence(self, text: str) -> List[Dict]:
#         is_hi = self._is_hindi(text)
#         tokens = self._hi_gloss(text) if is_hi else self._en_gloss(text)
#         seq = []

#         for token in tokens:
#             key = token if is_hi else token.lower()
#             # Remove punctuation from key
#             key_clean = re.sub(r'[^\w\u0900-\u097F]', '', key)

#             if key_clean in self.word_map and self.word_map[key_clean]:
#                 gd = self.word_map[key_clean]
#                 seq.append({
#                     'word':             token,
#                     'gesture_id':       gd.get('id', key_clean),
#                     'animation_sequence': gd.get('animation_sequence', ['neutral']),
#                     'category':         gd.get('category', 'unknown'),
#                 })
#             elif key_clean.isdigit():
#                 seq.append({
#                     'word':             token,
#                     'gesture_id':       'number',
#                     'animation_sequence': [f'number_{d}' for d in key_clean],
#                     'category':         'number',
#                 })
#             else:
#                 # Fingerspell — each character separately
#                 chars = [c for c in key_clean if c.isalpha() or '\u0900' <= c <= '\u097F']
#                 if chars:
#                     seq.append({
#                         'word':             token,
#                         'gesture_id':       'fingerspell',
#                         'animation_sequence': [f'letter_{c.lower()}' for c in chars],
#                         'category':         'fingerspelling',
#                     })
#         return seq

#     def get_animation_data(self, gesture_sequence: List[Dict]) -> Dict:
#         animations = []
#         for g in gesture_sequence:
#             animations.append({
#                 'word':       g['word'],
#                 'gesture_id': g['gesture_id'],
#                 'frames':     g['animation_sequence'],
#                 'duration':   len(g['animation_sequence']) * 0.5,
#                 'category':   g['category'],
#             })
#         return {
#             'animations':     animations,
#             'total_duration': sum(a['duration'] for a in animations),
#             'word_count':     len(gesture_sequence),
#         }

#     # Legacy compat
#     def tokenize_text(self, text):
#         return text.split()
#     def convert_to_isl_grammar(self, tokens):
#         return tokens
#     def convert_to_isl_gloss(self, text):
#         return self._hi_gloss(text) if self._is_hindi(text) else self._en_gloss(text)
#     def load_gesture_database(self):
#         return self._load_db()
#     def create_word_mapping(self):
#         return self._build_map()



"""
TextToSignConverter — Direction B pipeline (paper Section V-B).

NLP Processing:
  1. Language detection (Devanagari vs Latin)
  2. ISL Gloss conversion — remove function words, apply topic-comment grammar
  3. Word → gesture_id lookup (300+ English words, 100+ Hindi words)
  4. Fingerspell fallback for unknown words

FIX: 'call' now correctly maps to gesture_id 'call' (Y-handshape near ear —
     the real ISL phone/call sign), NOT to 'name' (H-finger tap).
"""

import json, os, re
from typing import List, Dict

# ─────────────────────────────────────────────────────────────────────────────
# ENGLISH → gesture_id   (300+ entries)
# ─────────────────────────────────────────────────────────────────────────────
EN = {
  # pronouns
  'i':'i','me':'me','my':'me','myself':'me','mine':'me',
  'you':'you','your':'you','yours':'you','yourself':'you',
  'we':'we','our':'we','us':'we','ours':'we',
  'he':'he','him':'he','his':'he',
  'she':'her','her':'she','hers':'she',
  'they':'they','them':'they','their':'they','theirs':'they',

  # greetings
  'hello':'hello','hi':'hello','hey':'hello','greetings':'hello',
  'namaste':'hello','howdy':'hello','sup':'hello',

  # courtesy
  'thank':'thank_you','thanks':'thank_you','thankyou':'thank_you',
  'thank_you':'thank_you','grateful':'thank_you','appreciate':'thank_you',
  'please':'please','kindly':'please','request':'please',
  'sorry':'sorry','apologize':'sorry','apology':'sorry',
  'forgive':'sorry','excuse':'sorry','pardon':'sorry','regret':'sorry',
  'welcome':'hello',

  # responses
  'yes':'yes','ok':'yes','okay':'yes','sure':'yes','yep':'yes',
  'yup':'yes','correct':'yes','right':'yes','agree':'yes',
  'absolutely':'yes','definitely':'yes','affirmative':'yes','fine':'yes',
  'no':'no','nope':'no','nah':'no','never':'no','disagree':'no','negative':'no',

  # questions
  'what':'what','whats':"what",'whatever':'what',
  'where':'where','wherever':'where',
  'when':'when','whenever':'when',
  'how':'how','however':'how',
  'who':'who','whoever':'who',
  'why':'why',
  # FIX: 'name' stays as 'name'; 'call' now maps to correct ISL 'call' sign
  'name':'name','named':'name',
  'call':'call','calling':'call','called':'call','phone':'call','ring':'call',

  # actions - meeting/movement
  'meet':'meet','meeting':'meet','met':'meet','greet':'meet','encounter':'meet',
  'come':'come','came':'come','coming':'come','arrive':'come','return':'come',
  'go':'go','went':'go','going':'go','leave':'go','depart':'go',
  'walk':'walk','walking':'walk','run':'walk','move':'walk',
  'stop':'stop','stopped':'stop','halt':'stop','end':'stop','quit':'stop',
  'wait':'wait','waiting':'wait','hold':'wait','pause':'wait',

  # actions - communication
  'speak':'speak','talk':'speak','say':'speak','tell':'speak','said':'speak',
  'ask':'speak','asking':'speak','discuss':'speak','chat':'speak',
  'see':'see','look':'see','watch':'see','saw':'see','looking':'see',
  'hear':'hear','listen':'hear','heard':'hear','listening':'hear',
  'understand':'understand','understood':'understand','comprehend':'understand',
  'know':'know','knew':'know','knowledge':'know','aware':'know',
  'think':'think','thought':'think','believe':'think','consider':'think',

  # actions - daily
  'eat':'food','eating':'food','ate':'food','have':'food','had':'food',
  'drink':'water','drinking':'water','drank':'water','thirsty':'water',
  'sleep':'sleep','sleeping':'sleep','slept':'sleep','rest':'sleep','nap':'sleep',
  'work':'work','working':'work','worked':'work','job':'work','task':'work',
  'study':'study','learn':'study','studying':'study','read':'study','write':'study',
  'help':'help','assist':'help','support':'help','aid':'help','need':'help',
  'want':'want','wanted':'want','wish':'want','desire':'want',
  'like':'like','liked':'like','enjoy':'like','prefer':'like','love':'love',
  'hate':'bad','dislike':'bad',

  # time
  'now':'now','right_now':'now','currently':'now','immediately':'now',
  'later':'later','after':'later','soon':'later','eventually':'later',
  'today':'today','tonight':'today',
  'tomorrow':'tomorrow','next':'tomorrow',
  'yesterday':'yesterday','last':'yesterday','before':'yesterday','ago':'yesterday',
  'morning':'morning','early':'morning',
  'night':'night','evening':'night','midnight':'night',
  'time':'time','clock':'time','hour':'time','minute':'time','second':'time',
  'day':'today','week':'today','month':'today','year':'today',

  # emotions
  'happy':'happy','joy':'happy','joyful':'happy','glad':'happy',
  'excited':'happy','cheerful':'happy','delighted':'happy','pleased':'happy',
  'sad':'sad','unhappy':'sad','upset':'sad','cry':'sad','crying':'sad',
  'tears':'sad','depressed':'sad','miserable':'sad','miss':'sad',
  'good':'good','great':'good','nice':'good','excellent':'good',
  'wonderful':'good','fantastic':'good','awesome':'good','perfect':'good',
  'best':'good','better':'good','positive':'good','beautiful':'good',
  'bad':'bad','awful':'bad','terrible':'bad','horrible':'bad',
  'worse':'bad','worst':'bad','ugly':'bad','poor':'bad','wrong':'bad',

  # descriptors
  'big':'big','large':'big','huge':'big','tall':'big','giant':'big',
  'small':'small','little':'small','tiny':'small','short':'small','mini':'small',
  'fast':'fast','quick':'fast','quickly':'fast','speed':'fast','rapid':'fast',
  'slow':'slow','slowly':'slow','gradually':'slow',
  'hot':'hot','warm':'hot','heat':'hot','fire':'hot',
  'cold':'cold','cool':'cold','freeze':'cold','ice':'cold','winter':'cold',
  'more':'more','much':'more','many':'more','lots':'more','extra':'more',
  'finish':'finish','done':'finish','complete':'finish','over':'finish',

  # needs / food
  'food':'food','meal':'food','dinner':'food','lunch':'food','breakfast':'food',
  'hungry':'food','hunger':'food','cook':'food','cooking':'food','rice':'food',
  'bread':'food','snack':'food','fruit':'food',
  'water':'water','juice':'water','tea':'water','coffee':'water','milk':'water',

  # places
  'home':'home','house':'home','room':'home','building':'home',
  'school':'school','college':'school','university':'school','class':'school',
  'hospital':'hospital','clinic':'hospital','doctor':'hospital','nurse':'hospital',
  'office':'office','shop':'home','market':'home',

  # family / relations
  'family':'family','mother':'mother','mom':'mother','mum':'mother','mama':'mother',
  'father':'father','dad':'father','papa':'father','daddy':'father',
  'brother':'brother','bro':'brother','sister':'sister','sis':'sister',
  'son':'son','daughter':'daughter','child':'son','children':'son','kid':'son',
  'friend':'friend','buddy':'friend','pal':'friend','mate':'friend',
  'colleague':'friend','partner':'friend',

  # numbers (words)
  'one':'number_one','first':'number_one',
  'two':'number_two','second':'number_two',
  'three':'number_three','third':'number_three',
}

# ─────────────────────────────────────────────────────────────────────────────
# HINDI → gesture_id   (100+ entries)
# ─────────────────────────────────────────────────────────────────────────────
HI = {
  # pronouns
  'मैं':'i','मुझे':'me','मेरा':'me','मेरी':'me','मेरे':'me','मुझको':'me',
  'तुम':'you','तुमको':'you','आप':'you','तू':'you','तुम्हारा':'you','आपका':'you',
  'हम':'we','हमारा':'we','हमें':'we',
  'वह':'he','वो':'he','उसे':'he','उसका':'he',
  'वे':'they','उन्हें':'they',

  # greetings
  'नमस्ते':'hello','नमस्कार':'hello','हेलो':'hello','हाय':'hello','प्रणाम':'hello',
  'धन्यवाद':'thank_you','शुक्रिया':'thank_you','आभार':'thank_you','शुक्र':'thank_you',
  'कृपया':'please','प्लीज':'please',
  'माफ':'sorry','माफ़':'sorry','क्षमा':'sorry','खेद':'sorry','माफी':'sorry',

  # responses
  'हाँ':'yes','हां':'yes','जी':'yes','ठीक':'yes','सही':'yes','बिल्कुल':'yes',
  'अच्छा':'yes','ज़रूर':'yes','हाँजी':'yes',
  'नहीं':'no','नही':'no','मत':'no','ना':'no',

  # questions
  'क्या':'what','कैसे':'how','कैसा':'how','कैसी':'how',
  'कहाँ':'where','कहां':'where',
  'कब':'when','कभी':'when',
  'कौन':'who','किसका':'who',
  'क्यों':'why','क्यूं':'why',
  'नाम':'name',
  'फ़ोन':'call','कॉल':'call','बुलाओ':'call',

  # actions
  'मिलो':'meet','मिलना':'meet','मिले':'meet','मिलते':'meet',
  'आओ':'come','आना':'come','आया':'come','आई':'come','आइए':'come',
  'जाओ':'go','जाना':'go','गया':'go','गई':'go','चलो':'go',
  'रुको':'stop','रुकना':'stop','बंद':'stop','खत्म':'finish',
  'खाना':'food','खाओ':'food','खाया':'food','खाई':'food','भोजन':'food','भूख':'food',
  'पानी':'water','पीना':'water','पीओ':'water',
  'सोना':'sleep','सोओ':'sleep','आराम':'sleep','नींद':'sleep',
  'काम':'work','कार्य':'work','नौकरी':'work',
  'पढ़ना':'study','पढ़ो':'study','सीखना':'study','लिखना':'study',
  'मदद':'help','सहायता':'help','बचाओ':'help',
  'चाहिए':'want','चाहता':'want','चाहती':'want','चाहना':'want',

  # time
  'अभी':'now','तुरंत':'now',
  'बाद':'later','जल्दी':'later',
  'आज':'today','आजकल':'today',
  'कल':'tomorrow','अगला':'tomorrow',
  'पहले':'yesterday','पिछला':'yesterday',
  'सुबह':'morning','शाम':'night','रात':'night',
  'समय':'time','वक्त':'time','घंटा':'time','मिनट':'time',

  # emotions
  'खुश':'happy','प्रसन्न':'happy','खुशी':'happy','हर्षित':'happy',
  'दुखी':'sad','उदास':'sad','रोना':'sad','दुःखी':'sad','दुख':'sad',
  'बढ़िया':'good','शानदार':'good','बेहतर':'good','सुंदर':'good',
  'बुरा':'bad','खराब':'bad','बेकार':'bad','गलत':'bad',

  # descriptors
  'बड़ा':'big','बड़ी':'big','बड़े':'big','विशाल':'big',
  'छोटा':'small','छोटी':'small','छोटे':'small',
  'तेज':'fast','तेज़':'fast',
  'धीरे':'slow','आहिस्ता':'slow','धीमा':'slow',
  'गरम':'hot','गर्म':'hot',
  'ठंडा':'cold','ठंडी':'cold','सर्दी':'cold',
  'और':'more','ज़्यादा':'more','अधिक':'more',

  # family
  'माँ':'mother','मम्मी':'mother','माता':'mother','अम्मा':'mother',
  'पिता':'father','पापा':'father','बाबा':'father','डैडी':'father',
  'भाई':'brother','भैया':'brother',
  'बहन':'sister','दीदी':'sister',
  'बेटा':'son','बेटी':'daughter','बच्चा':'son','बच्चे':'son',
  'परिवार':'family','कुटुम्ब':'family','घरवाले':'family',
  'दोस्त':'friend','मित्र':'friend','यार':'friend','सखा':'friend',

  # places
  'घर':'home','घरेलू':'home',
  'स्कूल':'school','विद्यालय':'school','कॉलेज':'school',
  'अस्पताल':'hospital','डॉक्टर':'hospital',
  'दफ्तर':'office','ऑफिस':'office',
}

# Hindi stop words — drop these, they carry no ISL sign
HI_STOP = {
  'है','हैं','था','थी','थे','हो','हूँ','हूं','एक','की','का','के',
  'में','को','से','पर','और','या','भी','तो','ने','यह','इस','उस',
  'जो','जब','कि','अपना','अपनी','अपने','जैसे','लेकिन','परंतु',
  'तथा','एवं','व','साथ','लिए','लिये','ही','तक','ऐसे','वैसे',
}


class TextToSignConverter:
    def __init__(self):
        self.gesture_database = self._load_db()
        self.word_map = self._build_map()

    def _load_db(self):
        try:
            base = os.path.dirname(os.path.abspath(__file__))
            p = os.path.abspath(os.path.join(base, '..', 'data', 'isl_gestures.json'))
            print("TextToSign loading:", p)
            with open(p) as f:
                return json.load(f)['gestures']
        except Exception as e:
            print(f"DB load error: {e}"); return {}

    def _build_map(self):
        m = {}
        for gid, gdata in self.gesture_database.items():
            m[gdata['word'].lower()] = gdata
        for word, gid in EN.items():
            if gid in self.gesture_database:
                m[word] = self.gesture_database[gid]
        for word, gid in HI.items():
            if gid in self.gesture_database:
                m[word] = self.gesture_database[gid]
        return m

    # ── Language detection ──────────────────────────────────────────────────
    def _is_hindi(self, text):
        return any('\u0900' <= c <= '\u097F' for c in text)

    # ── NLP: English ISL Gloss ──────────────────────────────────────────────
    def _en_gloss(self, text):
        text = text.lower().strip()
        drop = r'\b(is|am|are|was|were|will|shall|can|could|would|should|may|might|must|do|does|did|have|has|had|get|got|been|be|going|the|a|an|of|in|on|at|to|for|with|by|from|about|into|onto|upon|that|this|these|those|it|its|which|very|just|so|then|still|yet|also|even|only|both|either|neither|each|every|any|some|not|as|than|though|although|because|since|while|if|unless|until|after|before|during|without|within|between|among|through|across|over|under|above|below|behind|beside|along|against|around|near|far|here|there|again|always|never|often|sometimes|usually|already|soon|finally|first|next|last|back)\b'
        text = re.sub(drop, ' ', text)
        tokens = [t for t in text.split() if t.strip()]

        # ISL grammar reordering (topic-comment)
        if 'what' in tokens and 'name' in tokens:
            rest = [t for t in tokens if t not in ('what', 'name')]
            return rest + ['name', 'what']
        if 'what' in tokens and 'you' in tokens:
            return ['you', 'what']
        if 'how' in tokens and 'you' in tokens:
            return ['you', 'how']
        if 'where' in tokens and 'you' in tokens:
            return ['you', 'where']
        if 'when' in tokens and 'you' in tokens:
            return ['you', 'when']
        if 'who' in tokens:
            return tokens + ['who']
        if 'why' in tokens:
            return tokens + ['why']
        if 'you' in tokens and any(t in tokens for t in ('meet', 'want', 'like', 'go', 'come')):
            rest = [t for t in tokens if t != 'you']
            return ['you'] + rest
        return tokens

    # ── NLP: Hindi ISL Gloss ────────────────────────────────────────────────
    def _hi_gloss(self, text):
        text = re.sub(r'[^\w\s\u0900-\u097F।?]', '', text)
        tokens = [t for t in text.split() if t.strip()]
        tokens = [t for t in tokens if t not in HI_STOP]

        if 'नाम' in tokens and 'क्या' in tokens:
            rest = [t for t in tokens if t not in ('नाम', 'क्या')]
            return rest + ['नाम', 'क्या']
        if 'क्या' in tokens and ('तुम' in tokens or 'आप' in tokens):
            sub = 'तुम' if 'तुम' in tokens else 'आप'
            rest = [t for t in tokens if t not in ('क्या', sub)]
            return [sub] + rest + ['क्या']
        return tokens

    # ── Main conversion ─────────────────────────────────────────────────────
    def text_to_gesture_sequence(self, text: str) -> List[Dict]:
        is_hi = self._is_hindi(text)
        tokens = self._hi_gloss(text) if is_hi else self._en_gloss(text)
        seq = []

        for token in tokens:
            key = token if is_hi else token.lower()
            key_clean = re.sub(r'[^\w\u0900-\u097F]', '', key)

            if key_clean in self.word_map and self.word_map[key_clean]:
                gd = self.word_map[key_clean]
                seq.append({
                    'word':               token,
                    'gesture_id':         gd.get('id', key_clean),
                    'animation_sequence': gd.get('animation_sequence', ['neutral']),
                    'category':           gd.get('category', 'unknown'),
                })
            elif key_clean.isdigit():
                seq.append({
                    'word':               token,
                    'gesture_id':         'number',
                    'animation_sequence': [f'number_{d}' for d in key_clean],
                    'category':           'number',
                })
            else:
                chars = [c for c in key_clean if c.isalpha() or '\u0900' <= c <= '\u097F']
                if chars:
                    seq.append({
                        'word':               token,
                        'gesture_id':         'fingerspell',
                        'animation_sequence': [f'letter_{c.lower()}' for c in chars],
                        'category':           'fingerspelling',
                    })
        return seq

    def get_animation_data(self, gesture_sequence: List[Dict]) -> Dict:
        animations = []
        for g in gesture_sequence:
            animations.append({
                'word':       g['word'],
                'gesture_id': g['gesture_id'],
                'frames':     g['animation_sequence'],
                'duration':   len(g['animation_sequence']) * 0.5,
                'category':   g['category'],
            })
        return {
            'animations':     animations,
            'total_duration': sum(a['duration'] for a in animations),
            'word_count':     len(gesture_sequence),
        }

    # Legacy compat
    def tokenize_text(self, text):
        return text.split()
    def convert_to_isl_grammar(self, tokens):
        return tokens
    def convert_to_isl_gloss(self, text):
        return self._hi_gloss(text) if self._is_hindi(text) else self._en_gloss(text)
    def load_gesture_database(self):
        return self._load_db()
    def create_word_mapping(self):
        return self._build_map()