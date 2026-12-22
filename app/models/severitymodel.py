import re


class SeverityClassifier:
    LEVELS = ["low", "medium", "high", "critical"]
    RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    LABELS = {
        "low": "Low",
        "medium": "Medium",
        "high": "High",
        "critical": "Critical",
    }

    # Base levels cover the old lowercase types and the current structured report types.
    BASE = {
        "medical": ("high", 72),
        "fire": ("high", 76),
        "accident": ("high", 72),
        "crime": ("medium", 65),
        "disaster": ("high", 78),
        "not-sure": ("low", 42),
        "Medical Emergency": ("high", 72),
        "Fire": ("high", 76),
        "Road Accident": ("high", 72),
        "Flood": ("high", 78),
        "Landslide": ("high", 76),
        "Earthquake": ("high", 80),
        "Building Collapse": ("high", 80),
        "Rescue Required": ("high", 74),
        "Other": ("low", 42),
    }

    CRITICAL_WORDS = {
        "unconscious",
        "not breathing",
        "no pulse",
        "cardiac arrest",
        "heart attack",
        "severe bleeding",
        "heavy bleeding",
        "bleeding heavily",
        "trapped",
        "collapsed",
        "collapse",
        "explosion",
        "exploded",
        "gas leak",
        "armed",
        "weapon",
        "gun",
        "knife",
        "stabbing",
        "shot",
        "fire spreading",
        "spreading fire",
        "building on fire",
        "earthquake",
        "flood",
        "landslide",
        "drowning",
        "multiple injuries",
        "mass casualty",
        "life threatening",
        "life-threatening",
        "passed out",
        "seizure",
        "stroke",
        "choking",
        "electrocuted",
        "overdose",
        "not responding",
        "unresponsive",
        "no response",
        "dead",
    }

    HIGH_WORDS = {
        "bleeding",
        "injury",
        "injured",
        "pain",
        "chest pain",
        "broken",
        "fracture",
        "burn",
        "burns",
        "smoke",
        "fire",
        "accident",
        "collision",
        "crash",
        "crashed",
        "collided",
        "injuries",
        "burned",
        "fractured",
        "attack",
        "attacked",
        "robbery",
        "robbed",
        "stabbed",
        "wounded",
        "assault",
        "fight",
        "dizzy",
        "vomiting",
        "pregnant",
        "elderly",
        "disabled",
        "stuck",
        "blocked",
        "sparks",
        "electrical",
        "child",
        "baby",
        "infant",
    }

    MEDIUM_WORDS = {
        "theft",
        "stole",
        "stolen",
        "lost",
        "moderate",
        "possible",
        "maybe",
        "unsure",
        "not sure",
        "someone",
        "suspicious",
    }

    LOW_WORDS = {
        "small",
        "mild",
        "slight",
        "safe",
        "contained",
        "under control",
        "no danger",
        "no injury",
        "no injuries",
        "just",
        "only",
    }

    @classmethod
    def classify(cls, emergency_type, description):
        text = (description or "").lower()
        level, confidence = cls.BASE.get(emergency_type, ("medium", 55))
        score = cls.RANK[level]

        critical_hits = cls._count(text, cls.CRITICAL_WORDS)
        high_hits = cls._count(text, cls.HIGH_WORDS)
        medium_hits = cls._count(text, cls.MEDIUM_WORDS)
        low_hits = cls._count(text, cls.LOW_WORDS)

        if critical_hits:
            score = 4
            confidence += min(24, critical_hits * 12)
        elif high_hits:
            score = max(score, 3)
            confidence += min(16, high_hits * 8)
            if low_hits > high_hits:
                score = max(1, score - 1)
                confidence -= 6
        elif medium_hits:
            score = max(score, 2)
            confidence += min(12, medium_hits * 6)
        elif low_hits:
            score = max(1, score - 1)
            confidence -= min(12, low_hits * 6)

        if not text.strip():
            confidence -= 18

        # Keep the score inside a readable range for dispatchers.
        confidence = max(35, min(98, confidence))
        return cls.LEVELS[score - 1], confidence

    @classmethod
    def _count(cls, text, words):
        return sum(1 for word in words if cls._has(text, word))

    @staticmethod
    def _has(text, phrase):
        if " " in phrase:
            pattern = re.escape(phrase)
        else:
            pattern = r"\b" + re.escape(phrase) + r"\b"
        for match in re.finditer(pattern, text):
            before = text[max(0, match.start() - 12):match.start()]
            if re.search(r"\b(no|not|without)\s+$", before):
                continue
            return True
        return False
