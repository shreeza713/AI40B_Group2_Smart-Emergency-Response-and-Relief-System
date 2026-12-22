"""Emergency icon catalog and instruction cards for bilingual templates.

Used by the guide pages, the dashboard, and components/icon_instructions.html.
"""

SVG_PATHS = {
    "earthquake": '<path d="M2 12h4l2-7 4 14 3-9 2 2h5"></path>',
    "flood": (
        '<path d="M3 14c2 0 2-2 4.5-2s2.5 2 4.5 2 2-2 4.5-2 2.5 2 4.5 2"></path>'
        '<path d="M3 18c2 0 2-2 4.5-2s2.5 2 4.5 2 2-2 4.5-2 2.5 2 4.5 2"></path>'
        '<path d="M12 3v6M9 6l3-3 3 3"></path>'
    ),
    "fire": (
        '<path d="M12 2s5 4 5 9a5 5 0 0 1-10 0c0-2 1-4 2-5 0 2 1 3 2 3 0-3 1-5 1-7z"></path>'
    ),
    "landslide": (
        '<path d="M3 20l6-9 4 5 3-4 5 8z"></path>'
        '<circle cx="16" cy="5" r="2"></circle>'
    ),
    "storm": (
        '<path d="M17 17a4 4 0 0 0 0-8 6 6 0 0 0-11.5-1.5A4.5 4.5 0 0 0 6 17z"></path>'
        '<path d="M12 12l-2 4h3l-1 4"></path>'
    ),
    "accident": (
        '<path d="M3 16h18M5 16l1.5-5h11L19 16"></path>'
        '<circle cx="7" cy="17" r="1.5"></circle>'
        '<circle cx="17" cy="17" r="1.5"></circle>'
        '<path d="M12 3v6M8 5l8 0"></path>'
    ),
    "general": (
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>'
        '<path d="M12 8v4M12 16h.01"></path>'
    ),
    "sos": (
        '<path d="M12 2l10 18H2z"></path>'
        '<path d="M12 9v5M12 17h.01"></path>'
    ),
    "report": (
        '<path d="M4 4h16v16H4z"></path>'
        '<path d="M8 9h8M8 13h8M8 17h5"></path>'
    ),
    "map": (
        '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>'
        '<circle cx="12" cy="10" r="3"></circle>'
    ),
    "alerts": (
        '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>'
        '<path d="M13.73 21a2 2 0 0 1-3.46 0"></path>'
    ),
    "guides": (
        '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path>'
        '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path>'
    ),
}

ICONS = {
    "Earthquake": {
        "key": "earthquake",
        "theme": "coral",
        "en": {"label": "Earthquake", "icon_label": "Earthquake safety icon"},
        "ne": {"label": "भूकम्प", "icon_label": "भूकम्प सुरक्षा प्रतिमा"},
    },
    "Flood": {
        "key": "flood",
        "theme": "blue",
        "en": {"label": "Flood", "icon_label": "Flood safety icon"},
        "ne": {"label": "बाढी", "icon_label": "बाढी सुरक्षा प्रतिमा"},
    },
    "Fire": {
        "key": "fire",
        "theme": "amber",
        "en": {"label": "Fire", "icon_label": "Fire safety icon"},
        "ne": {"label": "आगलागी", "icon_label": "आगलागी सुरक्षा प्रतिमा"},
    },
    "Landslide": {
        "key": "landslide",
        "theme": "amber",
        "en": {"label": "Landslide", "icon_label": "Landslide safety icon"},
        "ne": {"label": "पहिरो", "icon_label": "पहिरो सुरक्षा प्रतिमा"},
    },
    "Storm and Extreme Weather": {
        "key": "storm",
        "theme": "blue",
        "en": {
            "label": "Storm and Extreme Weather",
            "icon_label": "Storm and extreme weather safety icon",
        },
        "ne": {"label": "आँधीबेहरी", "icon_label": "आँधीबेहरी सुरक्षा प्रतिमा"},
    },
    "Road Accident": {
        "key": "accident",
        "theme": "coral",
        "en": {"label": "Road Accident", "icon_label": "Road accident safety icon"},
        "ne": {"label": "सडक दुर्घटना", "icon_label": "सडक दुर्घटना सुरक्षा प्रतिमा"},
    },
    "General Emergency Preparedness": {
        "key": "general",
        "theme": "green",
        "en": {
            "label": "General Emergency Preparedness",
            "icon_label": "General emergency preparedness icon",
        },
        "ne": {"label": "सामान्य आपतकालीन तयारी", "icon_label": "सामान्य आपतकालीन तयारी प्रतिमा"},
    },
}

ALIASES = {
    "storm": "Storm and Extreme Weather",
    "storm and extreme weather": "Storm and Extreme Weather",
    "road accident": "Road Accident",
    "general": "General Emergency Preparedness",
    "general emergency preparedness": "General Emergency Preparedness",
}


def _finalize(key, meta):
    icon = dict(meta)
    icon["svg_markup"] = SVG_PATHS.get(icon["key"], SVG_PATHS["general"])
    icon["icon_label"] = icon["en"]["icon_label"]
    return icon


def get_emergency_icon(name):
    """Return icon metadata for a disaster category or emergency type."""
    label = (name or "").strip()
    meta = ICONS.get(label)
    if meta is None:
        canonical = ALIASES.get(label.lower())
        meta = ICONS.get(canonical) if canonical else None
    if meta is None:
        meta = ICONS["General Emergency Preparedness"]
    return _finalize(label or meta["key"], meta)


INSTRUCTION_CARDS = (
    {
        "key": "sos",
        "theme": "coral",
        "icon_key": "sos",
        "en": {
            "label": "SOS",
            "badge": "Immediate danger",
            "title": "Send an SOS alert",
            "description": "Send your location and emergency type to responders in one tap.",
            "action_text": "Open SOS",
        },
        "ne": {
            "label": "SOS",
            "badge": "तत्काल खतरा",
            "title": "SOS अलर्ट पठाउनुहोस्",
            "description": "एकै ट्यापमा आफ्नो स्थान र आपतकालीन प्रकार प्रतिकार्यकर्तालाई पठाउनुहोस्।",
            "action_text": "SOS खोल्नुहोस्",
        },
        "action_route": "report.sos",
        "action_params": {},
    },
    {
        "key": "report",
        "theme": "amber",
        "icon_key": "report",
        "en": {
            "label": "Report",
            "badge": "Hazard spotted",
            "title": "Report an emergency",
            "description": "Share what happened and where so response teams can act.",
            "action_text": "Report incident",
        },
        "ne": {
            "label": "रिपोर्ट",
            "badge": "खतरा देखियो",
            "title": "आपतकालीन घटना रिपोर्ट गर्नुहोस्",
            "description": "प्रतिकार्य टोलीले कारबाही गर्न सकून् भनेर के भयो र कहाँ भयो साझा गर्नुहोस्।",
            "action_text": "घटना रिपोर्ट गर्नुहोस्",
        },
        "action_route": "report.emergency",
        "action_params": {},
    },
    {
        "key": "map",
        "theme": "blue",
        "icon_key": "map",
        "en": {
            "label": "Map",
            "badge": "Plan a route",
            "title": "Check the live map",
            "description": "See active incidents, blocked roads, and safe routes near you.",
            "action_text": "Open map",
        },
        "ne": {
            "label": "नक्सा",
            "badge": "मार्ग योजना",
            "title": "प्रत्यक्ष नक्सा हेर्नुहोस्",
            "description": "नजिकैका सक्रिय घटना, अवरूद्ध सडक र सुरक्षित मार्ग हेर्नुहोस्।",
            "action_text": "नक्सा खोल्नुहोस्",
        },
        "action_route": "map.index",
        "action_params": {},
    },
    {
        "key": "alerts",
        "theme": "green",
        "icon_key": "alerts",
        "en": {
            "label": "Alerts",
            "badge": "Stay informed",
            "title": "Check official alerts",
            "description": "Read warnings and mark yourself safe for your emergency contacts.",
            "action_text": "Open alerts",
        },
        "ne": {
            "label": "अलर्टहरू",
            "badge": "जानकारीमा रहनुहोस्",
            "title": "आधिकारिक अलर्ट हेर्नुहोस्",
            "description": "चेतावनी पढ्नुहोस् र आपतकालीन सम्पर्कलाई सुरक्षित छु भनी जनाउनुहोस्।",
            "action_text": "अलर्ट खोल्नुहोस्",
        },
        "action_route": "alerts.index",
        "action_params": {},
    },
    {
        "key": "guides",
        "theme": "navy",
        "icon_key": "guides",
        "en": {
            "label": "Guides",
            "badge": "Be prepared",
            "title": "Learn safety steps",
            "description": "Read preparedness guides and watch training videos offline.",
            "action_text": "Open guides",
        },
        "ne": {
            "label": "मार्गदर्शिका",
            "badge": "तयार रहनुहोस्",
            "title": "सुरक्षा कदम सिक्नुहोस्",
            "description": "तयारी मार्गदर्शिका पढ्नुहोस् र प्रशिक्षण भिडियो अफलाइन हेर्नुहोस्।",
            "action_text": "मार्गदर्शिका खोल्नुहोस्",
        },
        "action_route": "guides.index",
        "action_params": {},
    },
)

UI_TEXT = {
    "en": {
        "heading": "Icon-Based Emergency Instructions",
        "subtitle": "Recognizable visual life-safety steps for immediate action",
        "cta_guides": "All Safety Guides",
        "list_aria_label": "Emergency icon-based instructions",
    },
    "ne": {
        "heading": "आइकनमा आधारित आपतकालीन निर्देशनहरू",
        "subtitle": "तत्काल सुरक्षित कदमका लागि सजिलै चिनिने दृश्य जीवन-रक्षा निर्देशनहरू",
        "cta_guides": "सबै सुरक्षा गाइडहरू",
        "list_aria_label": "आपतकालीन आइकनमा आधारित निर्देशनहरू",
    },
}


def get_icon_instructions_ui(lang="en"):
    """Return the localized labels for the icon instructions section."""
    text = UI_TEXT.get(lang, UI_TEXT["en"])
    return dict(text)


def get_icon_instructions(lang="en"):
    """Return localized instruction card items for the active language."""
    cards = []
    for card in INSTRUCTION_CARDS:
        en = card["en"]
        ne = card["ne"]
        active = ne if lang == "ne" else en
        item = {
            "key": card["key"],
            "theme": card["theme"],
            "en": en,
            "ne": ne,
            "label": active["label"],
            "badge": active["badge"],
            "title": active["title"],
            "description": active["description"],
            "action_text": active["action_text"],
            "action_route": card["action_route"],
            "action_params": card["action_params"],
        }
        cards.append(item)
    return cards
