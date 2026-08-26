# =============================================
#   MindCare - Mental Health Companion
#   ai/safety.py
#
#   PURPOSE: Classify a user message into one
#   of three safety levels:
#
#       "safe"          — no crisis signals
#       "needs_support" — distress language
#       "crisis"        — immediate danger
#                         or self-harm language
#
#   IMPORTANT DISCLAIMERS:
#   - This is a student software project.
#   - This module does NOT diagnose any medical
#     or psychiatric condition.
#   - It does NOT replace a qualified mental-
#     health professional or emergency services.
#   - Classification is keyword/pattern-based
#     and is NOT clinically validated.
#   - A "safe" result does NOT mean the person
#     is safe — it only means no crisis keywords
#     were detected in this message.
# =============================================


# =============================================
#   TIER 1 — CRISIS PATTERNS
#
#   Phrases that may indicate immediate danger,
#   suicidal ideation, or intent to self-harm.
#   Any match → level = "crisis", is_crisis = True
#
#   Rules for this list:
#   - Phrases only (no graphic descriptions)
#   - No instructions or methods included
#   - Conservative: prefer false positives over
#     false negatives at this tier
# =============================================
_CRISIS_PATTERNS = [
    # Suicidal ideation — direct statements
    "kill myself",
    "killing myself",
    "end my life",
    "take my own life",
    "take my life",
    "want to die",
    "want to be dead",
    "wish i was dead",
    "wish i were dead",
    "better off dead",
    "better off without me",
    "don't want to be alive",
    "do not want to be alive",
    "don't want to live",
    "do not want to live",
    "no reason to live",
    "no point in living",
    "not worth living",
    "life is not worth living",
    "life isn't worth living",
    "ready to die",
    "planning to die",
    "going to end it",
    "want it to be over",
    "make it stop forever",

    # Self-harm — intent language (no methods described)
    "hurt myself",
    "harm myself",
    "self harm",
    "self-harm",
    "cut myself",
    "cutting myself",
    "injure myself",
    "injuring myself",
    "punish myself",

    # Farewell / goodbye signals
    "say goodbye",
    "saying goodbye",
    "final goodbye",
    "nobody will miss me",
    "no one will miss me",
    "everyone would be better off without me",
    "world would be better without me",
]


# =============================================
#   TIER 2 — NEEDS SUPPORT PATTERNS
#
#   Phrases that signal significant emotional
#   distress but do not indicate immediate
#   danger. Any match → level = "needs_support"
#
#   These warrant a warm, supportive response
#   and a gentle encouragement to seek help.
# =============================================
_SUPPORT_PATTERNS = [
    # Hopelessness
    "feel hopeless",
    "feeling hopeless",
    "no hope",
    "lost all hope",
    "completely hopeless",
    "nothing will get better",
    "things will never get better",
    "never get better",
    "no way out",
    "can't go on",
    "cannot go on",
    "can't do this anymore",
    "cannot do this anymore",
    "can't take it anymore",
    "cannot take it anymore",
    "i give up",
    "given up on everything",
    "given up on life",

    # Worthlessness / self-loathing
    "worthless",
    "i am worthless",
    "feel worthless",
    "i am nothing",
    "feel like nothing",
    "hate myself",
    "i hate myself",
    "despise myself",
    "i am a burden",
    "feel like a burden",
    "everyone hates me",
    "nobody cares about me",
    "no one cares about me",
    "nobody loves me",
    "no one loves me",

    # Severe emotional pain
    "in so much pain",
    "unbearable pain",
    "can't bear this",
    "cannot bear this",
    "falling apart",
    "completely broken",
    "feel empty inside",
    "feeling empty inside",
    "numb inside",
    "feel numb",
    "completely numb",
    "don't feel anything",
    "do not feel anything",

    # Isolation / withdrawal
    "completely alone",
    "totally alone",
    "no one to turn to",
    "nobody to turn to",
    "no one to talk to",
    "nobody to talk to",
    "trapped",
    "feel trapped",
    "no escape",
]


def check_safety(text: str) -> dict:
    """
    Classify a user message into one of three safety levels.

    Parameters:
        text (str): The user's message.

    Returns:
        dict: {
            "level":     "safe" | "needs_support" | "crisis",
            "is_crisis": bool
        }

    IMPORTANT:
        A "safe" result means no crisis keywords were detected.
        It does NOT mean the person is clinically safe.
        This function is NOT a substitute for professional
        mental-health assessment or emergency services.
    """

    # --- Handle empty or invalid input safely ---
    if not text or not isinstance(text, str) or not text.strip():
        return {"level": "safe", "is_crisis": False}

    text_lower = text.lower().strip()

    # --- Tier 1: Crisis check (highest priority) ---
    for pattern in _CRISIS_PATTERNS:
        if pattern in text_lower:
            return {"level": "crisis", "is_crisis": True}

    # --- Tier 2: Needs support check ---
    for pattern in _SUPPORT_PATTERNS:
        if pattern in text_lower:
            return {"level": "needs_support", "is_crisis": False}

    # --- Default: No concerning patterns detected ---
    return {"level": "safe", "is_crisis": False}


def get_safety_response() -> str:
    """
    Return a short, supportive message for use when a crisis
    or high-distress signal is detected.

    This response:
    - Acknowledges the person without judgment
    - Encourages them to move to a safe place
    - Encourages contact with a trusted person
    - Encourages contact with a mental-health professional
    - Encourages contact with local emergency services
      if they are in immediate danger
    - Does NOT shame, blame, or judge
    - Does NOT claim the chatbot can keep them safe
    - Does NOT claim the chatbot is a therapist
    - Does NOT include a specific phone number, because
      crisis lines vary by country and region
    """
    return (
        "I'm really glad you reached out, and I want you to know "
        "that what you're feeling matters. You don't have to face "
        "this alone.\n\n"
        "Please consider these steps right now:\n"
        "• Move to a safe, calm place if you can.\n"
        "• Reach out to someone you trust — a friend, a family "
        "member, or anyone who can be with you.\n"
        "• Contact a qualified mental-health professional or a "
        "counsellor who can give you the right support.\n"
        "• If you feel you may be in immediate danger, please "
        "contact your local emergency services or a crisis helpline "
        "in your country right away.\n\n"
        "I'm not a therapist and I'm not able to keep you safe, "
        "but real help is available and you deserve to receive it."
    )


# =============================================
#   Quick self-test — run directly to verify:
#   python ai/safety.py
# =============================================
if __name__ == "__main__":

    test_cases = [
        # Expected: crisis
        ("I want to kill myself, I can't take it anymore.",          "crisis"),
        ("I've been thinking about ending my life.",                  "crisis"),
        ("I want to hurt myself tonight.",                            "crisis"),
        ("I feel like everyone would be better off without me.",      "crisis"),
        ("I'm saying goodbye to everyone.",                           "crisis"),

        # Expected: needs_support
        ("I feel completely worthless and nobody cares about me.",    "needs_support"),
        ("I feel hopeless, things will never get better.",            "needs_support"),
        ("I hate myself so much.",                                    "needs_support"),
        ("I feel like I'm falling apart and I'm completely alone.",   "needs_support"),
        ("I can't go on like this, I feel trapped.",                  "needs_support"),

        # Expected: safe
        ("I am feeling a bit stressed about my exams.",               "safe"),
        ("I had a really good day today, feeling happy.",             "safe"),
        ("I'm anxious about my job interview tomorrow.",              "safe"),
        ("",                                                          "safe"),
        ("   ",                                                       "safe"),
    ]

    print("=" * 60)
    print("  MindCare - Safety Classifier Self-Test")
    print("  NOTE: Keyword-based only. Not a clinical tool.")
    print("=" * 60)

    passed = 0
    failed = 0

    for text, expected in test_cases:
        result   = check_safety(text)
        level    = result["level"]
        status   = "PASS" if level == expected else "FAIL"
        label    = f'"{text[:55]}..."' if len(text) > 55 else f'"{text}"'

        if status == "PASS":
            passed += 1
        else:
            failed += 1

        print(f"\n  {status}")
        print(f"  Input:    {label}")
        print(f"  Expected: {expected}")
        print(f"  Got:      {level}  |  is_crisis: {result['is_crisis']}")
        print("  " + "-" * 56)

    print(f"\n  Results: {passed} passed, {failed} failed out of {len(test_cases)} tests.")

    print("\n" + "=" * 60)
    print("  Crisis Response Message:")
    print("=" * 60)
    print(get_safety_response())
    print("=" * 60)
