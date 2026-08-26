# ai/sentiment.py — pure Python, no external ML libraries required

_MOOD_KEYWORDS = {
    "Happy":     ["happy", "great", "wonderful", "excited", "joy", "joyful",
                  "fantastic", "amazing", "good", "love", "loved", "cheerful",
                  "delighted", "grateful", "thankful", "blessed", "smile",
                  "laugh", "fun", "pleased", "content", "elated"],

    "Sad":       ["sad", "unhappy", "depressed", "miserable", "heartbroken",
                  "crying", "cry", "tears", "grief", "hopeless", "empty",
                  "down", "blue", "gloomy", "sorrow", "sorrowful", "lost",
                  "hurt", "pain", "broken", "devastated", "alone"],

    "Stressed":  ["stressed", "stress", "overwhelmed", "pressure", "deadline",
                  "exhausted", "burnout", "overloaded", "too much", "cannot cope",
                  "can't cope", "falling apart", "breaking down", "no time",
                  "busy", "hectic", "drained", "tired", "worn out", "exams",
                  "assignments", "responsibilities"],

    "Anxious":   ["anxious", "anxiety", "nervous", "worried", "worry", "fear",
                  "scared", "panic", "panicking", "uneasy", "restless",
                  "overthinking", "what if", "uncertain", "doubt", "dread",
                  "tense", "on edge", "can't sleep", "cannot sleep",
                  "heart racing", "shaking"],

    "Angry":     ["angry", "anger", "furious", "rage", "mad", "frustrated",
                  "frustration", "annoyed", "irritated", "hate", "unfair",
                  "fed up", "sick of", "outraged", "livid", "upset",
                  "resentful", "bitter", "hostile"],

    "Lonely":    ["lonely", "alone", "isolated", "no one", "nobody",
                  "no friends", "left out", "abandoned", "ignored",
                  "invisible", "disconnected", "unwanted", "rejected",
                  "forgotten", "by myself", "no one cares", "miss",
                  "missing", "longing"],

    "Motivated": ["motivated", "determined", "focused", "goal", "goals",
                  "achieve", "achieving", "productive", "progress",
                  "inspired", "inspiration", "driven", "ambitious", "ready",
                  "confident", "strong", "capable", "can do", "will do",
                  "excited to", "looking forward"],
}

_POSITIVE_WORDS = {"happy", "great", "wonderful", "excited", "joy", "joyful",
                   "fantastic", "amazing", "good", "love", "loved", "cheerful",
                   "delighted", "grateful", "thankful", "blessed", "smile",
                   "laugh", "fun", "pleased", "content", "elated", "motivated",
                   "determined", "focused", "inspired", "confident", "strong",
                   "capable", "productive", "progress", "achieved", "proud"}

_NEGATIVE_WORDS = {"sad", "unhappy", "depressed", "miserable", "heartbroken",
                   "crying", "cry", "grief", "hopeless", "empty", "down",
                   "gloomy", "sorrow", "hurt", "pain", "broken", "devastated",
                   "stressed", "stress", "overwhelmed", "exhausted", "burnout",
                   "anxious", "anxiety", "nervous", "worried", "fear", "scared",
                   "panic", "angry", "anger", "furious", "rage", "frustrated",
                   "lonely", "alone", "isolated", "abandoned", "ignored"}


def analyze_sentiment(text: str) -> dict:
    if not text or not isinstance(text, str) or not text.strip():
        return {"sentiment": "Neutral", "mood": "Neutral", "confidence": 0.0}

    text_lower = text.lower()
    words = set(text_lower.split())

    # Mood detection
    mood_scores = {}
    for mood, keywords in _MOOD_KEYWORDS.items():
        count = sum(1 for kw in keywords if kw in text_lower)
        if count > 0:
            mood_scores[mood] = count

    mood = max(mood_scores, key=mood_scores.get) if mood_scores else "Neutral"

    # Sentiment detection
    pos = len(words & _POSITIVE_WORDS)
    neg = len(words & _NEGATIVE_WORDS)

    if pos > neg:
        sentiment, confidence = "Positive", round(0.6 + min(pos * 0.08, 0.35), 2)
    elif neg > pos:
        sentiment, confidence = "Negative", round(0.6 + min(neg * 0.08, 0.35), 2)
    else:
        sentiment, confidence = "Neutral", 0.5

    return {"sentiment": sentiment, "mood": mood, "confidence": confidence}
