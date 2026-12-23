"""Bilingual (English & Nepali) emergency icon definitions and instruction registry."""

from __future__ import annotations

from app.utils.translations import SUPPORTED_LANGUAGES, normalize_language

# Recognizable inline SVG path primitives (rendered inside a 24x24 viewBox).
ICON_SVG_SHAPES: dict[str, str] = {
    "fire": (
        '<path d="M12 2.5c1.9 3.1 4.8 5.4 4.8 9.4a4.8 4.8 0 1 1-9.6 0c0-2.3 1-4.3 2.2-5.8'
        ' .1 1.6 1.1 2.6 2.2 2.6 0-2 .2-4.1.4-6.2z"></path>'
        '<path d="M12 13.2c1 1.2 1.6 2.1 1.6 3.2a1.6 1.6 0 1 1-3.2 0c0-.8.5-1.7 1.6-3.2z"></path>'
        '<path d="M4.5 21h15"></path>'
    ),
    "earthquake": (
        '<path d="M3 12h3.2l2.1-5.5 3.1 10.5 2.7-7.5 1.9 4.5H21"></path>'
        '<path d="M4 20h16"></path>'
        '<path d="M7 4.5L9.5 3l2.5 1.5"></path>'
    ),
    "flood": (
        '<path d="M3 14.5c2-1.6 4-1.6 6 0s4 1.6 6 0 4-1.6 6 0"></path>'
        '<path d="M3 19c2-1.6 4-1.6 6 0s4 1.6 6 0 4-1.6 6 0"></path>'
        '<path d="M12 10.5V3.5"></path>'
        '<polyline points="8.5 7 12 3.5 15.5 7"></polyline>'
    ),
    "first_aid": (
        '<rect x="3" y="6" width="18" height="14" rx="2.5"></rect>'
        '<path d="M9 6V4.5A1.5 1.5 0 0 1 10.5 3h3A1.5 1.5 0 0 1 15 4.5V6"></path>'
        '<path d="M12 9.5v7"></path>'
        '<path d="M8.5 13h7"></path>'
    ),
    "evacuation": (
        '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path>'
        '<polyline points="15 17 20 12 15 7"></polyline>'
        '<line x1="20" y1="12" x2="8.5" y2="12"></line>'
    ),
    "safe_shelter": (
        '<path d="M3 10.5L12 3l9 7.5"></path>'
        '<path d="M5.5 9.5V20h13V9.5"></path>'
        '<path d="M9.5 14.5l1.8 1.8 3.5-3.8"></path>'
    ),
    "landslide": (
        '<path d="M3 20l6-12 4 6 3-4 5 10H3z"></path>'
        '<circle cx="17.5" cy="5.5" r="1.5"></circle>'
    ),
    "storm": (
        '<path d="M17.5 15a4 4 0 0 0 .5-7.9A5.5 5.5 0 0 0 7.2 8.3 3.5 3.5 0 0 0 6.5 15"></path>'
        '<polyline points="13 13 10.5 17.5 13.5 17.5 11 21.5"></polyline>'
    ),
    "road_accident": (
        '<path d="M5 17h14l-1.5-6.5a2 2 0 0 0-2-1.5h-7a2 2 0 0 0-2 1.5L5 17z"></path>'
        '<circle cx="7.5" cy="17.5" r="1.5"></circle>'
        '<circle cx="16.5" cy="17.5" r="1.5"></circle>'
        '<path d="M12 3v3"></path>'
    ),
    "preparedness": (
        '<path d="M12 2.5l7.5 3.3v5.5c0 4.9-3.2 9.2-7.5 10.5-4.3-1.3-7.5-5.6-7.5-10.5V5.8L12 2.5z"></path>'
        '<path d="M9.5 12l1.8 1.8 3.7-3.8"></path>'
    ),
    "bleeding": (
        '<path d="M12 3s5.5 6.2 5.5 10.2a5.5 5.5 0 1 1-11 0C6.5 9.2 12 3 12 3z"></path>'
        '<path d="M12 11.5v4"></path>'
        '<path d="M10 13.5h4"></path>'
    ),
    "burns": (
        '<path d="M12 2.5c1.7 2.8 4.2 4.9 4.2 8.2a4.2 4.2 0 1 1-8.4 0c0-1.9.8-3.6 1.8-5 .1 1.3.9 2.1 1.8 2.1 0-1.7.2-3.4.6-5.3z"></path>'
        '<path d="M5 19.5c1.8-1 3.5-1 5.2 0s3.4 1 5.2 0 3.4-1 3.6 0"></path>'
    ),
    "fractures": (
        '<path d="M7.5 4.5a2 2 0 0 0-3 2.5l1.2 1.2L15.8 18.3l1.2 1.2a2 2 0 1 0 2.5-3l-.7-.7.7-.7a2 2 0 0 0-2.8-2.8l-.7.7L8.2 5.2z"></path>'
        '<path d="M9 12l6-6"></path>'
        '<path d="M10.5 16.5l5-5"></path>'
    ),
    "fainting": (
        '<circle cx="12" cy="6.5" r="2.5"></circle>'
        '<path d="M4 17.5c1.5-2.5 4-4 8-4s6.5 1.5 8 4"></path>'
        '<path d="M3 10.5h3l1.5-2.5 1.5 5 1.5-2.5H13"></path>'
    ),
    "choking": (
        '<circle cx="12" cy="6" r="2.5"></circle>'
        '<path d="M7 12c0-2 2.2-3.5 5-3.5s5 1.5 5 3.5"></path>'
        '<path d="M9 15.5h6"></path>'
        '<path d="M12 12.5v7"></path>'
        '<polyline points="9.5 17 12 19.5 14.5 17"></polyline>'
    ),
    "cpr_cardiac": (
        '<path d="M12 20.5s-7-4.5-7-9.8a4.2 4.2 0 0 1 7-3.1 4.2 4.2 0 0 1 7 3.1c0 5.3-7 9.8-7 9.8z"></path>'
        '<path d="M7 12h2.2l1.3-2.5 2 5 1.5-2.5H17"></path>'
    ),
    "earthquake_injuries": (
        '<path d="M3 19h18"></path>'
        '<path d="M4.5 15.5l3-5 3.5 4 3.5-6.5 3 7.5"></path>'
        '<path d="M12 4.5v4"></path>'
        '<path d="M10 6.5h4"></path>'
    ),
}

ICON_INSTRUCTIONS_SECTION_TEXT: dict[str, dict[str, str]] = {
    "en": {
        "heading": "Icon-Based Emergency Instructions",
        "subtitle": "Recognizable visual life-safety steps for immediate action",
        "cta_guides": "All Safety Guides",
        "list_aria_label": "Emergency icon-based instructions",
        "badge_guides_title": "Preparedness Guides & Training",
        "badge_guides_subtitle": "Disaster safety guides, training videos, and offline downloads",
        "open_guide": "Read Guide",
        "find_shelter": "Find Shelter",
    },
    "ne": {
        "heading": "आइकनमा आधारित आपतकालीन निर्देशनहरू",
        "subtitle": "तत्काल सुरक्षित कदमका लागि सजिलै चिनिने दृश्य जीवन-रक्षा निर्देशनहरू",
        "cta_guides": "सबै सुरक्षा गाइडहरू",
        "list_aria_label": "आपतकालीन आइकनमा आधारित निर्देशनहरू",
        "badge_guides_title": "पूर्वतयारी गाइड तथा तालिम",
        "badge_guides_subtitle": "विपद् सुरक्षा गाइड, तालिम भिडियो र अफलाइन डाउनलोड",
        "open_guide": "गाइड पढ्नुहोस्",
        "find_shelter": "आश्रय खोज्नुहोस्",
    },
}

# Core six US 5.4 Commit 3 icon-based emergency instructions.
EMERGENCY_ICON_INSTRUCTIONS: tuple[dict, ...] = (
    {
        "key": "fire",
        "theme": "fire",
        "guide_category": "Fire",
        "action_route": "guides.index",
        "action_params": {"category": "Fire"},
        "en": {
            "label": "Fire",
            "badge": "FIRE · 101",
            "icon_label": "Fire emergency icon",
            "title": "Stay Low & Exit Quickly",
            "description": "Crawl beneath smoke, use stairs instead of elevators, and call 101 once outside.",
            "action_text": "Fire Safety Guide",
        },
        "ne": {
            "label": "आगो",
            "badge": "आगो · १०१",
            "icon_label": "आगो आपतकालीन आइकन",
            "title": "तल निहुरिएर छिटो बाहिर निस्कनुहोस्",
            "description": "धुवाँमुनि घस्रिएर हिँड्नुहोस्, लिफ्टको सट्टा सिँढी प्रयोग गर्नुहोस् र बाहिर पुगेपछि १०१ मा फोन गर्नुहोस्।",
            "action_text": "आगो सुरक्षा गाइड",
        },
    },
    {
        "key": "earthquake",
        "theme": "earthquake",
        "guide_category": "Earthquake",
        "action_route": "guides.index",
        "action_params": {"category": "Earthquake"},
        "en": {
            "label": "Earthquake",
            "badge": "EARTHQUAKE",
            "icon_label": "Earthquake emergency icon",
            "title": "Drop, Cover & Hold On",
            "description": "Drop to the floor, take cover under sturdy furniture away from glass, and hold on until shaking stops.",
            "action_text": "Earthquake Guide",
        },
        "ne": {
            "label": "भूकम्प",
            "badge": "भूकम्प",
            "icon_label": "भूकम्प आपतकालीन आइकन",
            "title": "झुक्नुहोस्, ओत लाग्नुहोस् र समात्नुहोस्",
            "description": "भुइँमा झुक्नुहोस्, सिसा र झ्यालबाट टाढा बलियो टेबलमुनि ओत लाग्नुहोस् र कम्पन नरोकिएसम्म समात्नुहोस्।",
            "action_text": "भूकम्प गाइड",
        },
    },
    {
        "key": "flood",
        "theme": "flood",
        "guide_category": "Flood",
        "action_route": "guides.index",
        "action_params": {"category": "Flood"},
        "en": {
            "label": "Flood",
            "badge": "FLOOD · 1155",
            "icon_label": "Flood emergency icon",
            "title": "Move to High Ground",
            "description": "Turn off main electricity, avoid walking or driving through floodwater, and climb to higher ground.",
            "action_text": "Flood Safety Guide",
        },
        "ne": {
            "label": "बाढी",
            "badge": "बाढी · ११५५",
            "icon_label": "बाढी आपतकालीन आइकन",
            "title": "उच्च सुरक्षित स्थानमा जानुहोस्",
            "description": "मुख्य बिजुली बन्द गर्नुहोस्, बगेको पानीमा नहिँड्नुहोस् वा सवारी नचलाउनुहोस् र अग्लो स्थानमा जानुहोस्।",
            "action_text": "बाढी सुरक्षा गाइड",
        },
    },
    {
        "key": "first_aid",
        "theme": "first_aid",
        "guide_category": "General Emergency Preparedness",
        "action_route": "first_aid.index",
        "action_params": {},
        "en": {
            "label": "First Aid",
            "badge": "FIRST AID · 102",
            "icon_label": "First aid emergency icon",
            "title": "Check Breathing & Stop Bleeding",
            "description": "Check responsiveness and breathing, press firmly on bleeding wounds with clean cloth, and call 102.",
            "action_text": "Step-by-Step First Aid",
        },
        "ne": {
            "label": "प्राथमिक उपचार",
            "badge": "प्राथमिक उपचार · १०२",
            "icon_label": "प्राथमिक उपचार आपतकालीन आइकन",
            "title": "श्वास जाँच्नुहोस् र रक्तस्राव रोक्नुहोस्",
            "description": "बिरामीको होस र श्वास जाँच्नुहोस्, सफा कपडाले घाउ थिचेर रगत रोक्नुहोस् र एम्बुलेन्स १०२ मा फोन गर्नुहोस्।",
            "action_text": "चरणबद्ध प्राथमिक उपचार",
        },
    },
    {
        "key": "evacuation",
        "theme": "evacuation",
        "guide_category": "General Emergency Preparedness",
        "action_route": "report.sos",
        "action_params": {},
        "en": {
            "label": "Evacuation",
            "badge": "EVACUATION",
            "icon_label": "Evacuation route icon",
            "title": "Follow Marked Exit Routes",
            "description": "Leave danger zones calmly using marked exits, keep emergency kit ready, and assist children or elders.",
            "action_text": "SOS & Exit Help",
        },
        "ne": {
            "label": "सुरक्षित निकास",
            "badge": "निकासी",
            "icon_label": "सुरक्षित निकास आइकन",
            "title": "तोकिएको निकास मार्ग पछ्याउनुहोस्",
            "description": "शान्त भई निकास चिन्ह पछ्याउँदै जोखिम क्षेत्र छोड्नुहोस्, आपतकालीन झोला साथ राख्नुहोस् र वृद्ध तथा बालबालिकालाई सघाउनुहोस्।",
            "action_text": "SOS र निकास मद्दत",
        },
    },
    {
        "key": "safe_shelter",
        "theme": "safe_shelter",
        "guide_category": "General Emergency Preparedness",
        "action_route": "map.index",
        "action_params": {},
        "en": {
            "label": "Safe Shelter",
            "badge": "SAFE SHELTER",
            "icon_label": "Safe shelter icon",
            "title": "Reach Designated Safe Shelter",
            "description": "Head to an open assembly point or verified safe shelter away from damaged buildings and power lines.",
            "action_text": "Nearby Shelters",
        },
        "ne": {
            "label": "सुरक्षित आश्रय",
            "badge": "सुरक्षित आश्रय",
            "icon_label": "सुरक्षित आश्रय आइकन",
            "title": "तोकिएको सुरक्षित आश्रयमा पुग्नुहोस्",
            "description": "क्षतिग्रस्त भवन र बिजुलीको तारबाट टाढा खुला मैदान वा प्रमाणित सुरक्षित आश्रय स्थलमा जानुहोस्।",
            "action_text": "नजिकको आश्रय नक्सा",
        },
    },
)

CATEGORY_ICON_MAP: dict[str, dict] = {
    "Fire": {
        "key": "fire",
        "theme": "fire",
        "en": {"label": "Fire", "icon_label": "Fire emergency icon"},
        "ne": {"label": "आगो", "icon_label": "आगो आपतकालीन आइकन"},
    },
    "Earthquake": {
        "key": "earthquake",
        "theme": "earthquake",
        "en": {"label": "Earthquake", "icon_label": "Earthquake emergency icon"},
        "ne": {"label": "भूकम्प", "icon_label": "भूकम्प आपतकालीन आइकन"},
    },
    "Flood": {
        "key": "flood",
        "theme": "flood",
        "en": {"label": "Flood", "icon_label": "Flood emergency icon"},
        "ne": {"label": "बाढी", "icon_label": "बाढी आपतकालीन आइकन"},
    },
    "First Aid": {
        "key": "first_aid",
        "theme": "first_aid",
        "en": {"label": "First Aid", "icon_label": "First aid emergency icon"},
        "ne": {"label": "प्राथमिक उपचार", "icon_label": "प्राथमिक उपचार आपतकालीन आइकन"},
    },
    "Medical Emergency": {
        "key": "first_aid",
        "theme": "first_aid",
        "en": {"label": "First Aid", "icon_label": "First aid emergency icon"},
        "ne": {"label": "प्राथमिक उपचार", "icon_label": "प्राथमिक उपचार आपतकालीन आइकन"},
    },
    "Evacuation": {
        "key": "evacuation",
        "theme": "evacuation",
        "en": {"label": "Evacuation", "icon_label": "Evacuation route icon"},
        "ne": {"label": "सुरक्षित निकास", "icon_label": "सुरक्षित निकास आइकन"},
    },
    "Safe Shelter": {
        "key": "safe_shelter",
        "theme": "safe_shelter",
        "en": {"label": "Safe Shelter", "icon_label": "Safe shelter icon"},
        "ne": {"label": "सुरक्षित आश्रय", "icon_label": "सुरक्षित आश्रय आइकन"},
    },
    "Landslide": {
        "key": "landslide",
        "theme": "landslide",
        "en": {"label": "Landslide", "icon_label": "Landslide hazard icon"},
        "ne": {"label": "पहिरो", "icon_label": "पहिरो जोखिम आइकन"},
    },
    "Storm and Extreme Weather": {
        "key": "storm",
        "theme": "storm",
        "en": {"label": "Storm & Extreme Weather", "icon_label": "Storm emergency icon"},
        "ne": {"label": "आँधी र प्रतिकूल मौसम", "icon_label": "आँधी आपतकालीन आइकन"},
    },
    "Road Accident": {
        "key": "road_accident",
        "theme": "road_accident",
        "en": {"label": "Road Accident", "icon_label": "Road accident emergency icon"},
        "ne": {"label": "सडक दुर्घटना", "icon_label": "सडक दुर्घटना आइकन"},
    },
    "General Emergency Preparedness": {
        "key": "preparedness",
        "theme": "preparedness",
        "en": {"label": "General Preparedness", "icon_label": "General emergency preparedness icon"},
        "ne": {"label": "सामान्य पूर्वतयारी", "icon_label": "सामान्य आपतकालीन पूर्वतयारी आइकन"},
    },
    "Bleeding": {
        "key": "bleeding",
        "theme": "fire",
        "en": {"label": "Bleeding", "icon_label": "Bleeding first aid icon"},
        "ne": {"label": "रक्तस्राव", "icon_label": "रक्तस्राव प्राथमिक उपचार आइकन"},
    },
    "Burns": {
        "key": "burns",
        "theme": "evacuation",
        "en": {"label": "Burns", "icon_label": "Burns first aid icon"},
        "ne": {"label": "जलन (पोलाइ)", "icon_label": "जलन प्राथमिक उपचार आइकन"},
    },
    "Fractures": {
        "key": "fractures",
        "theme": "earthquake",
        "en": {"label": "Fractures", "icon_label": "Fractures immobilization icon"},
        "ne": {"label": "हड्डी भाँचिएको", "icon_label": "हड्डी भाँचिएको प्राथमिक उपचार आइकन"},
    },
    "Fainting and unconsciousness": {
        "key": "fainting",
        "theme": "flood",
        "en": {"label": "Fainting & Unconsciousness", "icon_label": "Fainting recovery position icon"},
        "ne": {"label": "बेहोस वा मूर्च्छा", "icon_label": "बेहोस प्राथमिक उपचार आइकन"},
    },
    "Choking": {
        "key": "choking",
        "theme": "storm",
        "en": {"label": "Choking", "icon_label": "Choking airway rescue icon"},
        "ne": {"label": "घाँटी अड्किएको", "icon_label": "घाँटी अड्किएको प्राथमिक उपचार आइकन"},
    },
    "CPR and cardiac emergencies": {
        "key": "cpr_cardiac",
        "theme": "fire",
        "en": {"label": "CPR & Cardiac Emergencies", "icon_label": "CPR and cardiac emergency icon"},
        "ne": {"label": "सीपीआर र हृदय आपतकाल", "icon_label": "सीपीआर र हृदय आपतकालीन आइकन"},
    },
    "Earthquake-related injuries": {
        "key": "earthquake_injuries",
        "theme": "earthquake",
        "en": {"label": "Earthquake Injuries", "icon_label": "Earthquake injuries first aid icon"},
        "ne": {"label": "भूकम्प चोटपटक", "icon_label": "भूकम्प चोटपटक प्राथमिक उपचार आइकन"},
    },
}


def get_emergency_icon_instructions(lang: str = "en") -> list[dict]:
    """Return the six icon-based emergency instructions localized for `lang`."""
    active_lang = normalize_language(lang)
    items: list[dict] = []
    for entry in EMERGENCY_ICON_INSTRUCTIONS:
        loc = entry[active_lang]
        items.append(
            {
                "key": entry["key"],
                "theme": entry["theme"],
                "svg_markup": ICON_SVG_SHAPES[entry["key"]],
                "guide_category": entry["guide_category"],
                "action_route": entry["action_route"],
                "action_params": entry["action_params"],
                "label": loc["label"],
                "badge": loc["badge"],
                "icon_label": loc["icon_label"],
                "title": loc["title"],
                "description": loc["description"],
                "action_text": loc["action_text"],
                "en": entry["en"],
                "ne": entry["ne"],
            }
        )
    return items


def get_icon_for_category(category: str | None, lang: str = "en") -> dict:
    """Resolve icon metadata and bilingual accessible labels for a guide or emergency category."""
    active_lang = normalize_language(lang)
    meta = CATEGORY_ICON_MAP.get(
        (category or "").strip(),
        CATEGORY_ICON_MAP["General Emergency Preparedness"],
    )
    key = meta["key"]
    loc = meta[active_lang]
    return {
        "key": key,
        "theme": meta["theme"],
        "svg_markup": ICON_SVG_SHAPES[key],
        "label": loc["label"],
        "icon_label": loc["icon_label"],
        "en": meta["en"],
        "ne": meta["ne"],
    }


def get_icon_instructions_ui(lang: str = "en") -> dict[str, str]:
    """Return localized UI strings for the icon-based instructions component."""
    active_lang = normalize_language(lang)
    return ICON_INSTRUCTIONS_SECTION_TEXT[active_lang]


def get_emergency_icon(name: str | None = None, lang: str = "en") -> dict:
    """Compatibility wrapper: return localized icon metadata for a category."""
    return get_icon_for_category(name, lang)


def get_icon_instructions(lang: str = "en") -> list[dict]:
    """Compatibility wrapper: return localized emergency instruction cards."""
    return get_emergency_icon_instructions(lang)
