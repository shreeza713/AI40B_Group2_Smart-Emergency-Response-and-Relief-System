import re

from app.models.severitymodel import SeverityClassifier


class ReportAnalyzer:
    # High phrases carry the most urgency weight.
    URGENT_HIGH = {
        "not breathing": 30,
        "can't breathe": 30,
        "cannot breathe": 30,
        "unconscious": 30,
        "dying": 30,
        "life or death": 30,
        "life-threatening": 30,
        "trapped": 30,
        "severe bleeding": 30,
        "bleeding heavily": 30,
        "heart attack": 30,
        "stroke": 30,
        "seizure": 30,
        "choking": 30,
        "drowning": 30,
        "gas leak": 30,
        "explosion": 30,
        "building on fire": 30,
        "fire spreading": 30,
        "spreading fire": 30,
        "armed": 30,
        "weapon": 30,
        "gun": 30,
        "knife": 30,
        "stabbing": 30,
        "shot": 30,
        "collapsed": 30,
        "no pulse": 30,
        "cardiac arrest": 30,
        "urgent": 30,
        "immediately": 30,
        "right now": 30,
        "asap": 30,
        "hurry": 30,
        "hurry up": 30,
        "emergency": 30,
        "help now": 30,
        "please help": 30,
    }

    URGENT_MEDIUM = {
        "fire": 15,
        "bleeding": 15,
        "attack": 15,
        "robbery": 15,
        "accident": 15,
        "injured": 15,
        "injury": 15,
        "chest pain": 15,
        "pregnant": 15,
        "child": 15,
        "baby": 15,
        "elderly": 15,
        "severe": 15,
        "critical": 15,
        "danger": 15,
        "rescue": 15,
    }

    URGENT_LOW = {
        "help": 8,
        "now": 8,
        "need": 8,
        "please": 8,
    }

    # False report wording scores higher than spam wording.
    FALSE_PHRASES = {
        "prank": 45,
        "fake": 45,
        "joke": 45,
        "just testing": 45,
        "test report": 45,
        "testing": 45,
        "not real": 45,
        "no emergency": 45,
        "false alarm": 45,
        "just checking": 45,
        "sorry wrong": 45,
        "wrong number": 45,
        "ignore this": 45,
        "ignore me": 45,
        "demo": 45,
        "sample": 45,
        "lol": 45,
        "haha": 45,
        "jk": 45,
        "just kidding": 45,
        "nothing happened": 45,
        "not urgent": 45,
        "no need": 45,
        "do not send": 45,
        "don't send": 45,
        "cancel this": 45,
    }

    SPAM_PHRASES = {
        "buy": 20,
        "sale": 20,
        "free": 20,
        "offer": 20,
        "click": 20,
        "prize": 20,
        "win": 20,
        "winner": 20,
        "discount": 20,
        "subscribe": 20,
        "promo": 20,
        "advertisement": 20,
        "sponsor": 20,
        "limited time": 20,
        "act now": 20,
        "call now": 20,
        "cash": 20,
        "loan": 20,
        "crypto": 20,
        "bitcoin": 20,
        "follow me": 20,
        "visit": 20,
        "website": 20,
        "dm": 20,
        "whatsapp": 20,
        "telegram": 20,
        "contact me": 20,
        "earn money": 20,
        "work from home": 20,
    }

    LINK_PATTERN = re.compile(
        r"https?://|www\.|\.(com|net|org|info|xyz|ru|link)\b"
    )
    EMAIL_PATTERN = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")
    PHONE_PATTERN = re.compile(r"\+?\d[\d\s-]{7,}\d")
    REPEAT_PATTERN = re.compile(r"(.)\1{3,}")

    @classmethod
    def analyze(cls, emergency_type, description):
        text = (description or "").lower()
        base_level, confidence = SeverityClassifier.classify(
            emergency_type, description
        )

        urgency_score = 0
        for phrase, points in cls.URGENT_HIGH.items():
            if cls._has(text, phrase):
                urgency_score += points
        for phrase, points in cls.URGENT_MEDIUM.items():
            if cls._has(text, phrase):
                urgency_score += points
        for phrase, points in cls.URGENT_LOW.items():
            if cls._has(text, phrase):
                urgency_score += points

        exclamations = text.count("!")
        punctuation = exclamations + text.count("?")
        if exclamations >= 6:
            urgency_score += 20
        elif exclamations >= 3:
            urgency_score += 10
        all_caps = cls._is_all_caps(description)
        if all_caps:
            urgency_score += 10
        urgency_score = max(0, min(100, urgency_score))

        if urgency_score >= 70:
            urgency_label = "High"
        elif urgency_score >= 50:
            urgency_label = "Elevated"
        else:
            urgency_label = "Normal"
        is_urgent = urgency_score >= 50

        spam_score = 0
        flags = []

        false_words = []
        for phrase, points in cls.FALSE_PHRASES.items():
            if cls._has(text, phrase):
                false_words.append(phrase)
                spam_score += points
        if false_words:
            flags.append(
                {
                    "flag_type": "false",
                    "reason": "False report wording: "
                    + ", ".join(false_words[:5]),
                }
            )

        spam_words = []
        for phrase in cls.SPAM_PHRASES:
            if cls._has(text, phrase):
                spam_words.append(phrase)
        if spam_words:
            spam_score += min(60, len(spam_words) * 20)
            flags.append(
                {
                    "flag_type": "spam",
                    "reason": "Spam wording: " + ", ".join(spam_words[:5]),
                }
            )

        if cls.LINK_PATTERN.search(text):
            spam_score += 50
            flags.append({"flag_type": "spam", "reason": "Contains a web link"})
        if cls.EMAIL_PATTERN.search(text):
            spam_score += 35
            flags.append(
                {"flag_type": "spam", "reason": "Contains an email address"}
            )
        if cls.PHONE_PATTERN.search(text):
            spam_score += 20
            flags.append(
                {"flag_type": "spam", "reason": "Contains a phone number"}
            )
        if cls.REPEAT_PATTERN.search(text):
            spam_score += 15
            flags.append(
                {
                    "flag_type": "spam",
                    "reason": "Contains repeated characters",
                }
            )
        if text.strip() and not re.search(r"[a-z0-9]", text):
            spam_score += 35
            flags.append(
                {"flag_type": "spam", "reason": "Contains only symbols"}
            )
        if punctuation >= 5:
            spam_score += 10
            flags.append(
                {"flag_type": "spam", "reason": "Too much punctuation"}
            )
        if all_caps:
            spam_score += 10
            flags.append(
                {"flag_type": "spam", "reason": "Mostly capital letters"}
            )
        if text.strip() and len(text.strip()) < 5:
            spam_score += 10
            flags.append(
                {"flag_type": "spam", "reason": "Very short description"}
            )
        spam_score = max(0, min(100, spam_score))

        is_false = bool(false_words)
        is_spam = spam_score >= 50
        is_flagged = is_false or is_spam

        auto_level = base_level
        escalated = False
        # Only genuine urgent reports move up one severity level.
        if is_urgent and not is_flagged:
            rank = SeverityClassifier.RANK[base_level]
            if rank < 4:
                auto_level = SeverityClassifier.LEVELS[rank]
                escalated = True

        return {
            "auto_severity": SeverityClassifier.LABELS[auto_level],
            "base_severity": SeverityClassifier.LABELS[base_level],
            "confidence": confidence,
            "urgency_score": urgency_score,
            "urgency_label": urgency_label,
            "is_urgent": is_urgent,
            "escalated": escalated,
            "spam_score": spam_score,
            "is_spam": is_spam,
            "is_false": is_false,
            "is_flagged": is_flagged,
            "flags": flags,
        }

    @staticmethod
    def _is_all_caps(text):
        letters = [char for char in (text or "") if char.isalpha()]
        if len(letters) < 4:
            return False
        upper = sum(1 for char in letters if char.isupper())
        return upper / len(letters) >= 0.7

    # Skip a keyword when it appears after words like no or not.
    @staticmethod
    def _has(text, phrase):
        if " " in phrase:
            pattern = re.escape(phrase)
        else:
            pattern = r"\b" + re.escape(phrase) + r"\b"
        for match in re.finditer(pattern, text):
            before = text[max(0, match.start() - 16) : match.start()]
            if re.search(r"\b(no|not|without|never)\s+(a|an|any)?\s*$", before):
                continue
            return True
        return False
