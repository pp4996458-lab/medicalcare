# =============================================
#   MindCare - Mental Health Companion
#   ai/response.py
#
#   PURPOSE: Generate supportive, varied,
#   context-aware responses based on the
#   user's mood and recent conversation.
#
#   IMPORTANT DISCLAIMERS:
#   - This is a student software project.
#   - MindCare is NOT a doctor, therapist,
#     or medical professional.
#   - Responses are supportive suggestions
#     only — NOT medical advice or diagnosis.
#   - Do NOT use this as a substitute for
#     professional mental-health support.
# =============================================

import random
from collections import deque


# =============================================
#   CONVERSATION CONTEXT
#
#   Stores a small, fixed-size window of
#   recent exchanges so responses can avoid
#   immediate repetition and feel more natural.
#
#   Each entry is a plain dict:
#       { "role": "user"|"bot",
#         "text": str,
#         "mood": str }
#
#   The deque is capped at MAX_ENTRIES so it
#   never grows indefinitely.
#   No passwords or sensitive personal data
#   are stored here.
# =============================================

MAX_CONTEXT_ENTRIES = 6   # 3 user + 3 bot turns maximum


class ConversationContext:
    """
    A lightweight, fixed-size conversation memory.

    Remembers the last MAX_CONTEXT_ENTRIES messages
    (user and bot combined). Older entries are
    automatically discarded when the cap is reached.
    """

    def __init__(self, max_entries: int = MAX_CONTEXT_ENTRIES):
        # deque with a maxlen automatically drops the oldest
        # item when a new one is appended beyond the limit.
        self._entries = deque(maxlen=max_entries)

    def add(self, role: str, text: str, mood: str = "") -> None:
        """
        Add one entry to the context window.

        Parameters:
            role (str): "user" or "bot"
            text (str): The message text
            mood (str): Detected mood label (optional for bot entries)
        """
        self._entries.append({
            "role": role,
            "text": text,
            "mood": mood
        })

    def recent(self) -> list:
        """Return all current entries as a list, oldest first."""
        return list(self._entries)

    def last_bot_response(self) -> str:
        """
        Return the text of the most recent bot response,
        or an empty string if none exists yet.
        Used to avoid repeating the same reply twice in a row.
        """
        for entry in reversed(self._entries):
            if entry["role"] == "bot":
                return entry["text"]
        return ""

    def last_mood(self) -> str:
        """
        Return the mood from the most recent user message,
        or empty string if no user messages exist yet.
        """
        for entry in reversed(self._entries):
            if entry["role"] == "user":
                return entry["mood"]
        return ""

    def reset(self) -> None:
        """Clear all stored entries."""
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)


# Module-level context singleton.
# app.py calls generate_response() without managing context
# directly — this single instance is shared across all calls
# within one server session.
_context = ConversationContext()


def reset_context() -> None:
    """
    Public function to reset the conversation context.
    Call this when starting a new conversation session.
    """
    _context.reset()


# =============================================
#   SAFETY KEYWORDS  (fallback layer)
#
#   safety.py is the primary safety system.
#   This list is kept here as a secondary
#   fallback so response.py stays safe even
#   if called without going through safety.py.
# =============================================
_SAFETY_KEYWORDS = [
    "kill myself", "want to die", "end my life", "suicide",
    "hurt myself", "self harm", "self-harm", "cut myself",
    "don't want to live", "no reason to live", "better off dead",
    "take my own life", "harm myself"
]

# =============================================
#   SAFETY RESPONSE  (fallback layer)
#
#   Returned when a safety keyword is detected
#   inside response.py itself. The primary
#   safety response lives in safety.py —
#   this is a secondary safety net only.
# =============================================
_SAFETY_RESPONSE = (
    "I'm really concerned about what you've shared, and I want you to know "
    "you're not alone. Please reach out to someone you trust right now — "
    "a friend, family member, or a mental health professional. "
    "If you are in immediate danger, please contact your local emergency "
    "services or a crisis helpline in your country. "
    "You deserve support, and help is available."
)


# =============================================
#   MOOD RESPONSE BANK
#
#   6 variations per mood.
#   Each response follows a two-part pattern:
#     1. Acknowledge what the user said.
#     2. One concrete suggestion OR a gentle
#        follow-up question.
#
#   Responses are intentionally conversational
#   and short — suitable for a chat interface.
#   They do NOT diagnose, prescribe, or claim
#   to replace professional support.
# =============================================
_MOOD_RESPONSES = {

    "Happy": [
        # Acknowledge the positive feeling, invite them to share more
        "It's really good to hear you're feeling this way. "
        "Is there something specific that made today feel good?",

        # Reflect the energy back, gentle forward-looking nudge
        "That positive energy comes through clearly. "
        "What's one thing you'd like to do with that good feeling today?",

        # Warm acknowledgement, no pressure
        "I'm glad things feel good right now — moments like these are worth noticing. "
        "How has the rest of your day been?",

        # Encourage them to hold onto it
        "It sounds like you're in a really good place. "
        "Is there something you've been looking forward to that's contributing to that?",

        # Light and natural
        "That's genuinely nice to hear. "
        "What's been going well for you lately?",

        # Invite reflection without being intrusive
        "Sounds like things are going well. "
        "Sometimes it helps to take a moment and appreciate what's working — what stands out for you?",
    ],

    "Sad": [
        # Validate the feeling first, then one small practical idea
        "It sounds like things feel heavy right now, and that's okay. "
        "Is there one small thing — even something tiny — that might bring a little comfort today?",

        # Acknowledge without minimising, gentle question
        "I hear you. Feeling sad can be really draining. "
        "Is there someone you feel comfortable talking to about this?",

        # Normalise the feeling, no pressure to fix it
        "It's okay to feel this way — you don't have to push it away. "
        "Would it help to just talk through what's on your mind?",

        # Gentle self-care nudge
        "When things feel difficult, being kind to yourself matters. "
        "Have you had a chance to rest or do something small for yourself today?",

        # Acknowledge and offer presence
        "I'm sorry you're going through this. "
        "Sometimes just putting feelings into words can help a little — what's been weighing on you?",

        # Validate and point toward connection
        "Feeling sad is a real and valid experience. "
        "If it feels right, reaching out to someone you trust can make a difference — is there anyone like that in your life?",
    ],

    "Stressed": [
        # Acknowledge the load, suggest one small step
        "It sounds like you have a lot on your mind right now. "
        "Would it help to pick just one small thing to focus on first?",

        # Normalise stress, breathing suggestion
        "Stress can make everything feel urgent at once. "
        "Taking even two or three slow breaths before the next task can help reset your focus.",

        # Acknowledge and ask what's heaviest
        "It sounds like a lot is piling up. "
        "What's the one thing that's weighing on you the most right now?",

        # Practical reframe
        "When everything feels overwhelming, breaking it into smaller pieces can help. "
        "What's the very next step — not the whole solution, just the next step?",

        # Acknowledge burnout risk, rest suggestion
        "Carrying that much pressure for a long time is exhausting. "
        "Have you had any time to step away and rest, even briefly?",

        # Validate and offer perspective
        "It makes sense that you're feeling this way given what you're dealing with. "
        "Is there anything on your list that could wait, or that someone else could help with?",
    ],

    "Anxious": [
        # Ground them in the present moment
        "It sounds like your mind is running ahead of you right now. "
        "Try naming five things you can see around you — it can help bring you back to the present.",

        # Simple breathing technique
        "Anxiety can make everything feel urgent. "
        "Try breathing in for 4 counts, holding for 4, and out for 4 — just a few rounds can help.",

        # Acknowledge and ask what's driving it
        "That unsettled feeling is really uncomfortable. "
        "Is there a specific worry that's at the centre of it, or does it feel more general?",

        # Separate what's controllable
        "When anxious thoughts pile up, it can help to ask: which of these can I actually do something about today? "
        "The rest may need to wait.",

        # Validate and offer a writing technique
        "I hear you — anxiety can feel very real and very loud. "
        "Sometimes writing down the worry and then writing one small action next to it can make it feel less overwhelming.",

        # Gentle reassurance without false promises
        "It's okay to feel this way. "
        "Is there something specific coming up that's making you feel on edge?",
    ],

    "Angry": [
        # Validate the emotion, suggest space before reacting
        "It sounds like something has really got to you, and that frustration is valid. "
        "If you can, giving yourself a few minutes before responding can help.",

        # Acknowledge and ask what's underneath
        "Anger often signals that something important to you feels threatened or unfair. "
        "What's at the heart of what's bothering you?",

        # Practical cool-down idea
        "When feelings are this intense, stepping away briefly — even just a short walk — can help clear your head. "
        "Would that be possible right now?",

        # Writing as an outlet
        "I can hear that you're really frustrated. "
        "Sometimes writing down exactly what happened and how it made you feel can help process it without acting on it immediately.",

        # Validate without escalating
        "That sounds genuinely frustrating. "
        "Is this something that's been building up for a while, or did something specific happen today?",

        # Reframe toward what they can control
        "Feeling angry is a natural response to certain situations. "
        "Once things feel a little calmer, what's one thing within your control that you could address?",
    ],

    "Lonely": [
        # Acknowledge the pain, gentle question about connection
        "Feeling alone can be really difficult. "
        "Is there someone you feel comfortable reaching out to today, even just a short message?",

        # Normalise and offer a small action
        "Loneliness is something many people experience, even when they're surrounded by others. "
        "Is there one small way you could create a moment of connection today?",

        # Acknowledge and explore
        "I'm sorry you're feeling this way. "
        "Has something changed recently that's made you feel more isolated?",

        # Gentle nudge toward community
        "Sometimes being around people — even without deep conversation — can ease that feeling a little. "
        "Is there a place or group you've thought about spending time with?",

        # Validate and offer presence
        "That feeling of not being seen or connected is genuinely hard. "
        "Would it help to talk through what's been going on?",

        # Acknowledge and point toward small steps
        "Loneliness can feel very heavy. "
        "Even a small act — a message to an old friend, or joining an online community — can be a first step. "
        "Is there anyone who comes to mind?",
    ],

    "Motivated": [
        # Reflect the energy, ask for a specific goal
        "That's a positive direction to be in. "
        "What's one specific thing you'd like to accomplish today?",

        # Encourage focus and sustainability
        "It's great that you're feeling driven. "
        "Breaking your goal into clear steps and starting with the first one can help keep that momentum going.",

        # Acknowledge and add a sustainability note
        "That kind of energy is valuable — make the most of it. "
        "Just remember to build in short breaks so you can sustain it.",

        # Invite them to share the goal
        "Sounds like you're ready to move forward. "
        "What's the goal you're working toward right now?",

        # Practical focus question
        "Being in this headspace is a real asset. "
        "What's the single most important thing you want to make progress on today?",

        # Acknowledge and gently add balance
        "That motivated feeling is worth channelling well. "
        "Is there a clear plan in place, or would it help to think through the next steps?",
    ],

    "Neutral": [
        # Open, non-pressuring invitation
        "Thanks for sharing. I'm here if there's anything on your mind you'd like to talk through.",

        # Gentle check-in
        "How has your day been going overall? "
        "Sometimes just talking things through can be helpful.",

        # Open question
        "I'm here and listening. "
        "Is there anything specific you'd like to explore or talk about today?",

        # Acknowledge the steady state
        "It sounds like things are fairly steady right now. "
        "Is there anything you've been thinking about lately that you'd like to talk through?",

        # Simple presence
        "Sometimes there's no particular feeling — just a day. "
        "Is there anything I can help you with or talk through?",

        # Invite without pressure
        "I'm here whenever you want to talk. "
        "What's been on your mind recently?",
    ],
}


# =============================================
#   INTERNAL HELPERS
# =============================================

def _check_safety(message: str) -> bool:
    """
    Secondary safety check inside response.py.
    Returns True if the message contains a safety keyword.

    The primary safety system is safety.py / check_safety().
    This is a fallback so generate_response() is safe even
    when called directly without going through safety.py.
    """
    message_lower = message.lower()
    return any(keyword in message_lower for keyword in _SAFETY_KEYWORDS)


def _pick_response(mood: str) -> str:
    """
    Select a response for the given mood, avoiding an immediate
    repeat of the last bot response stored in the context.

    Strategy:
      1. Get the pool of responses for this mood.
      2. Pick one at random.
      3. If it matches the last bot response, try once more.
      4. Return whatever the second pick is (avoids an infinite loop).

    This keeps variety without complex state tracking.
    """
    # Fall back to Neutral if the mood is unrecognised
    pool = _MOOD_RESPONSES.get(mood) or _MOOD_RESPONSES["Neutral"]

    last = _context.last_bot_response()

    candidate = random.choice(pool)

    # If the candidate is the same as the last response, try once more
    if candidate == last and len(pool) > 1:
        candidate = random.choice(pool)

    return candidate


# =============================================
#   PUBLIC API
# =============================================

def generate_response(message: str, mood: str, sentiment: str) -> str:
    """
    Generate a supportive, context-aware chatbot response.

    Parameters:
        message   (str): The original user message.
        mood      (str): Detected mood from sentiment.py
                         e.g. "Happy", "Sad", "Stressed", etc.
        sentiment (str): Detected sentiment from sentiment.py
                         e.g. "Positive", "Negative", "Neutral"

    Returns:
        str: A supportive response string.

    Flow:
        1. Safety check — always runs first and cannot be overridden.
        2. Add user message to context window.
        3. Pick a varied, non-repeating response for the mood.
        4. Add bot response to context window.
        5. Return the response.

    NOTE: This is NOT medical advice. MindCare is a student
    project and does not replace professional mental-health support.
    """

    # --- Step 1: Safety check — takes absolute priority ---
    # If a crisis keyword is detected, return the safety response
    # immediately. The context is NOT updated in this case so the
    # safety exchange is not treated as a normal conversation turn.
    if _check_safety(message):
        return _SAFETY_RESPONSE

    # --- Step 2: Record the user's message in context ---
    _context.add(role="user", text=message, mood=mood)

    # --- Step 3: Pick a varied response for the detected mood ---
    response = _pick_response(mood)

    # --- Step 4: Record the bot's response in context ---
    _context.add(role="bot", text=response, mood="")

    # --- Step 5: Return the response ---
    return response


# =============================================
#   Quick self-test — run directly to verify:
#   python ai/response.py
# =============================================
if __name__ == "__main__":

    # --- 8 test messages covering all moods ---
    test_cases = [
        # (message,                                                    mood,        sentiment)
        ("I am so stressed about my exams, I can't focus at all.",    "Stressed",  "Negative"),
        ("I feel really happy today, everything went perfectly!",     "Happy",     "Positive"),
        ("I feel so lonely, no one ever talks to me.",                "Lonely",    "Negative"),
        ("I am feeling very anxious about my job interview.",         "Anxious",   "Negative"),
        ("I am motivated and ready to work on my goals today.",       "Motivated", "Positive"),
        ("I am so angry, nothing is going right and it's not fair.",  "Angry",     "Negative"),
        ("I feel really sad and I don't know why.",                   "Sad",       "Negative"),
        ("I don't really know how I feel right now.",                 "Neutral",   "Neutral"),
    ]

    print("=" * 65)
    print("  MindCare - Response Generator Self-Test  (STEP 18)")
    print("  NOTE: Supportive suggestions only. Not medical advice.")
    print("=" * 65)

    for message, mood, sentiment in test_cases:
        response = generate_response(message, mood, sentiment)
        print(f"\n  Mood:      {mood}")
        print(f"  Message:   {message}")
        print(f"  Response:  {response}")
        print("  " + "-" * 61)

    # --- Test: same mood twice in a row should vary ---
    print("\n  [Variety test] Sending 'Stressed' twice in a row:")
    reset_context()
    r1 = generate_response("I'm overwhelmed with work.", "Stressed", "Negative")
    r2 = generate_response("Still feeling really stressed.", "Stressed", "Negative")
    print(f"  Response 1: {r1}")
    print(f"  Response 2: {r2}")
    print(f"  Different:  {r1 != r2}")

    # --- Test: context reset ---
    print("\n  [Reset test] Context length before reset:", len(_context))
    reset_context()
    print("  Context length after reset:", len(_context))

    # --- Test: safety override ---
    print("\n  [Safety test] Crisis message should return safety response:")
    safety_reply = generate_response("I want to hurt myself", "Sad", "Negative")
    print(f"  Response:  {safety_reply[:80]}...")

    print("\n" + "=" * 65)
    print("  All tests complete.")
    print("=" * 65)
