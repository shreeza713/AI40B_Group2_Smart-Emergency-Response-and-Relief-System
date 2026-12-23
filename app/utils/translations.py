"""Organized English & Nepali translation strings and lookup helpers for RespONZa."""

from __future__ import annotations

from typing import Any

SUPPORTED_LANGUAGES: tuple[str, ...] = ("en", "ne")
DEFAULT_LANGUAGE: str = "en"
LANGUAGE_COOKIE_NAME: str = "responza_lang"

LANGUAGE_METADATA: dict[str, dict[str, str]] = {
    "en": {
        "code": "EN",
        "name": "English",
        "native_name": "English",
        "subtitle": "Default · International",
    },
    "ne": {
        "code": "ने",
        "name": "Nepali",
        "native_name": "नेपाली",
        "subtitle": "Nepali · स्थानीय भाषा",
    },
}

# Organized by UI domain so English and Nepali strings stay aligned and easy to maintain.
TRANSLATIONS: dict[str, dict[str, dict[str, str]]] = {
    "en": {
        "nav": {
            "primary_aria": "Primary Navigation",
            "sections_aria": "Main sections",
            "dashboard": "Dashboard",
            "report": "Report",
            "map": "Map",
            "incidents": "Incidents",
            "alerts": "Alerts",
            "guides": "Guides",
            "first_aid": "First Aid",
            "hospitals": "Hospitals",
            "admin": "Admin",
            "admin_map": "Live Map",
            "security": "Security",
        },
        "topbar": {
            "default_subtitle": "Smart Emergency Response & Relief System",
            "units_on_duty": "{count} units on duty",
            "notifications_aria": "Open {count} unread notifications",
            "notifications_heading": "Notifications ({count} unread)",
            "mark_all_read": "Mark all read",
            "delete_all": "Delete all",
            "mark_as_read": "Mark as read",
            "delete": "Delete",
            "no_notifications": "No notifications yet.",
            "view_all_notifications": "View all notifications",
            "role_admin": "Administrator",
            "role_user": "Registered User",
            "role_guest": "Guest",
            "logout": "Logout",
            "region": "Kathmandu Valley region",
        },
        "language": {
            "select_aria": "Select language (Current: {language_name})",
            "available_aria": "Available languages",
            "english": "English",
            "nepali": "Nepali",
            "switched_en": "Language switched to English.",
            "switched_ne": "भाषा नेपालीमा परिवर्तन गरिएको छ।",
        },
        "common": {
            "all": "All",
            "reset": "Reset",
            "search_filter": "Search & Filter",
            "back": "Back",
            "cancel": "Cancel",
        },
        "dashboard": {
            "page_title": "Dashboard",
            "header_title": "Dashboard",
            "header_subtitle": "Operations overview · {region}",
            "overview_heading": "Emergency Operations Overview",
            "overview_sub": "ResponZa command workspace · {region}",
            "metric_units": "Response units on duty",
            "metric_readiness": "System readiness",
            "metric_active": "Active",
            "metric_modules": "Workspace modules",
            "metric_telemetry": "Encrypted telemetry",
            "guides_tag": "USER STORY 4.4 · PREPAREDNESS & TRAINING",
            "guides_title": "Access Preparedness Guides & Training",
            "guides_sub": (
                "Browse Earthquake, Flood, Fire, Landslide, Storm, Road Accident, and general safety guides, "
                "watch training videos, view infographics, and download resources for offline use."
            ),
            "guides_cta": "Open Guides",
            "modules_title": "Integrated Team Modules",
            "sign_out": "Sign Out",
            "sos_title": "SOS & Emergency Help (Feature 1.1)",
            "sos_cta": "Open SOS",
            "alerts_title": "Safety Check-in & Emergency Contacts",
            "alerts_cta": "Open Alerts",
            "admin_title": "Admin Panel & Zone Configuration",
            "admin_cta": "Open Admin",
            "security_title": "Security & Data Privacy (Story 1.2)",
            "security_cta": "Open Security",
            "tracking_title": "Live Emergency Request Tracking",
            "tracking_cta": "Track RZ1001",
            "first_aid_tag": "USER STORY 8.2 · STEP-BY-STEP FIRST AID",
            "first_aid_title": "Step-by-Step First-Aid Guidance",
            "first_aid_sub": (
                "Follow recognized emergency first-aid steps for bleeding, burns, fractures, "
                "fainting, choking, CPR, and earthquake injuries in English or Nepali."
            ),
            "first_aid_cta": "Open First Aid",
        },
        "guides": {
            "page_title": "Preparedness Guides & Training",
            "header_title": "Preparedness Guides & Training",
            "header_subtitle": "Disaster safety guides, training videos, and offline downloads · {region}",
            "heading": "Preparedness Resources",
            "subheading": "Browse verified disaster preparedness guides, training videos, and infographics for offline readiness.",
            "manage_admin": "Manage Guides (Admin)",
            "search_placeholder": "Search by title, disaster, or safety topic...",
            "all_categories": "All Disaster Categories",
            "all_formats": "All Formats",
            "no_resources_title": "No preparedness resources found",
            "read_guide": "Read Guide",
            "watch_training": "Watch Training",
            "view_infographic": "View Infographic",
            "download_pdf": "Download PDF",
            "download_image": "Download Image",
            "download_video": "Download Video",
            "detail_header_title": "Preparedness Guide",
            "back_to_guides": "Back to Preparedness Guides",
            "download_pdf_offline": "Download PDF for Offline Use",
            "download_img_offline": "Download Infographic Image",
            "download_vid_offline": "Download Video File",
            "edit_resource": "Edit Resource",
        },
        "pages": {
            "report_header": "Emergency Center",
            "report_subtitle": "Report incidents, mark yourself safe, and request help",
            "report_heading": "Emergency Response Center",
            "sos_header": "Report incident",
            "sos_heading": "Send an SOS",
            "sos_sub": "Choose the emergency type, then send by tap, voice or silently.",
            "map_header": "Map",
            "map_subtitle": "Emergency services & active incidents · {region}",
            "nearby_heading": "Find nearby emergency services",
            "incidents_header": "Incidents",
            "incidents_subtitle": "Active cases & triage queue · {region}",
            "incidents_heading": "Active Incidents",
            "alerts_header": "Notifications",
            "alerts_subtitle": "Alerts inbox & safety check-in · {region}",
            "alerts_heading": "Notifications & Safety Check-in",
            "security_header": "Security",
            "security_subtitle": "Privacy & data protection",
            "security_heading": "Security & data privacy",
        },
        "first_aid": {
            "page_title": "First-Aid Guidance",
            "header_title": "First-Aid Guidance",
            "header_subtitle": "Step-by-step emergency medical care · {region}",
            "heading": "Step-by-Step First-Aid Guidance",
            "subheading": "Select an emergency category for clear, medically recognized numbered instructions in English or Nepali.",
            "disclaimer_title": "Medical Disclaimer & Safety Notice",
            "disclaimer_body": (
                "First-aid guidance helps stabilize a person until professional care arrives and does NOT replace "
                "professional medical assistance. If the person is unresponsive, not breathing normally, or in "
                "life-threatening danger, call Ambulance (102) or Police (100) immediately."
            ),
            "search_placeholder": "Search first-aid categories (e.g., Bleeding, Burns, CPR)...",
            "search_btn": "Search",
            "categories_count": "{count} emergency categories",
            "open_steps": "Start Steps",
            "steps_count": "{count} steps",
            "no_matches": "No first-aid category matched your search.",
            "back_to_categories": "All First-Aid Categories",
            "step_progress": "Step {current} of {total}",
            "prev_step": "Previous Step",
            "next_step": "Next Step",
            "all_steps_heading": "All Numbered Steps",
            "safety_warning_heading": "Critical Safety Warning",
            "avoid_heading": "Actions to Avoid (Do NOT)",
            "contacts_heading": "Emergency Contacts (Nepal 24/7)",
            "assist_heading": "Request Emergency Assistance",
            "assist_desc": "Need immediate ambulance, responder dispatch, or nearby hospital directions?",
            "request_medical_btn": "Request Medical Help",
            "send_sos_btn": "Send SOS Alert",
            "report_emergency_btn": "Submit Emergency Report",
            "nearby_hospitals_btn": "Find Nearby Hospitals",
            "related_guides_heading": "Related Preparedness Guides",
        },
    },
    "ne": {
        "nav": {
            "primary_aria": "मुख्य नेभिगेसन",
            "sections_aria": "मुख्य खण्डहरू",
            "dashboard": "ड्यासबोर्ड",
            "report": "रिपोर्ट",
            "map": "नक्सा",
            "incidents": "घटनाहरू",
            "alerts": "चेतावनी",
            "guides": "गाइडहरू",
            "first_aid": "प्राथमिक उपचार",
            "hospitals": "अस्पतालहरू",
            "admin": "प्रशासन",
            "admin_map": "लाइभ नक्सा",
            "security": "सुरक्षा",
        },
        "topbar": {
            "default_subtitle": "स्मार्ट आपतकालीन प्रतिकार तथा राहत प्रणाली",
            "units_on_duty": "{count} एकाइहरू कार्यरत",
            "notifications_aria": "{count} नपढिएका सूचनाहरू खोल्नुहोस्",
            "notifications_heading": "सूचनाहरू ({count} नपढिएका)",
            "mark_all_read": "सबै पढेको चिन्ह लगाउनुहोस्",
            "delete_all": "सबै मेटाउनुहोस्",
            "mark_as_read": "पढेको चिन्ह लगाउनुहोस्",
            "delete": "मेटाउनुहोस्",
            "no_notifications": "अहिलेसम्म कुनै सूचना छैन।",
            "view_all_notifications": "सबै सूचनाहरू हेर्नुहोस्",
            "role_admin": "प्रशासक",
            "role_user": "दर्ता प्रयोगकर्ता",
            "role_guest": "अतिथि",
            "logout": "लगआउट",
            "region": "काठमाडौं उपत्यका क्षेत्र",
        },
        "language": {
            "select_aria": "भाषा छान्नुहोस् (हाल: {language_name})",
            "available_aria": "उपलब्ध भाषाहरू",
            "english": "अंग्रेजी",
            "nepali": "नेपाली",
            "switched_en": "Language switched to English.",
            "switched_ne": "भाषा नेपालीमा परिवर्तन गरिएको छ।",
        },
        "common": {
            "all": "सबै",
            "reset": "रिसेट",
            "search_filter": "खोज र छान्नुहोस्",
            "back": "पछाडि",
            "cancel": "रद्द गर्नुहोस्",
        },
        "dashboard": {
            "page_title": "ड्यासबोर्ड",
            "header_title": "ड्यासबोर्ड",
            "header_subtitle": "सञ्चालन सारांश · {region}",
            "overview_heading": "आपतकालीन सञ्चालन सारांश",
            "overview_sub": "RespONZa कमान्ड कार्यक्षेत्र · {region}",
            "metric_units": "कार्यरत प्रतिकार एकाइहरू",
            "metric_readiness": "प्रणाली तयारी अवस्था",
            "metric_active": "सक्रिय",
            "metric_modules": "कार्यक्षेत्र मोड्युलहरू",
            "metric_telemetry": "इन्क्रिप्टेड टेलिमेट्री",
            "guides_tag": "प्रयोगकर्ता कथा ४.४ · पूर्वतयारी तथा तालिम",
            "guides_title": "पूर्वतयारी गाइड तथा तालिम हेर्नुहोस्",
            "guides_sub": (
                "भूकम्प, बाढी, आगलागी, पहिरो, आँधी, सडक दुर्घटना र सामान्य सुरक्षा गाइडहरू हेर्नुहोस्, "
                "तालिम भिडियो हेर्नुहोस् र अफलाइन प्रयोगका लागि डाउनलोड गर्नुहोस्।"
            ),
            "guides_cta": "गाइड खोल्नुहोस्",
            "modules_title": "एकीकृत टोली मोड्युलहरू",
            "sign_out": "साइन आउट",
            "sos_title": "SOS र आपतकालीन मद्दत (सुविधा १.१)",
            "sos_cta": "SOS खोल्नुहोस्",
            "alerts_title": "सुरक्षा जाँच र आपतकालीन सम्पर्कहरू",
            "alerts_cta": "चेतावनी खोल्नुहोस्",
            "admin_title": "प्रशासन प्यानल र क्षेत्र कन्फिगरेसन",
            "admin_cta": "प्रशासन खोल्नुहोस्",
            "security_title": "सुरक्षा र डेटा गोपनीयता (कथा १.२)",
            "security_cta": "सुरक्षा खोल्नुहोस्",
            "tracking_title": "प्रत्यक्ष आपतकालीन अनुरोध ट्र्याकिङ",
            "tracking_cta": "RZ1001 ट्र्याक गर्नुहोस्",
            "first_aid_tag": "प्रयोगकर्ता कथा ८.२ · चरणबद्ध प्राथमिक उपचार",
            "first_aid_title": "चरणबद्ध प्राथमिक उपचार मार्गदर्शन",
            "first_aid_sub": (
                "रक्तस्राव, जलन, हड्डी भाँचिएको, बेहोस, घाँटी अड्किएको, सीपीआर र भूकम्प चोटपटकका लागि "
                "अंग्रेजी वा नेपालीमा प्रमाणित चरणबद्ध प्राथमिक उपचार हेर्नुहोस्।"
            ),
            "first_aid_cta": "प्राथमिक उपचार खोल्नुहोस्",
        },
        "guides": {
            "page_title": "पूर्वतयारी गाइड तथा तालिम",
            "header_title": "पूर्वतयारी गाइड तथा तालिम",
            "header_subtitle": "विपद् सुरक्षा गाइड, तालिम भिडियो र अफलाइन डाउनलोड · {region}",
            "heading": "पूर्वतयारी स्रोतहरू",
            "subheading": "अफलाइन तयारीका लागि प्रमाणित विपद् पूर्वतयारी गाइड, तालिम भिडियो र इन्फोग्राफिक्स हेर्नुहोस्।",
            "manage_admin": "गाइड व्यवस्थापन (प्रशासक)",
            "search_placeholder": "शीर्षक, विपद् वा सुरक्षा विषयद्वारा खोज्नुहोस्...",
            "all_categories": "सबै विपद् वर्गहरू",
            "all_formats": "सबै ढाँचाहरू",
            "no_resources_title": "कुनै पूर्वतयारी स्रोत फेला परेन",
            "read_guide": "गाइड पढ्नुहोस्",
            "watch_training": "तालिम हेर्नुहोस्",
            "view_infographic": "इन्फोग्राफिक हेर्नुहोस्",
            "download_pdf": "PDF डाउनलोड",
            "download_image": "तस्बिर डाउनलोड",
            "download_video": "भिडियो डाउनलोड",
            "detail_header_title": "पूर्वतयारी गाइड",
            "back_to_guides": "पूर्वतयारी गाइडहरूमा फर्कनुहोस्",
            "download_pdf_offline": "अफलाइन प्रयोगको लागि PDF डाउनलोड",
            "download_img_offline": "इन्फोग्राफिक तस्बिर डाउनलोड",
            "download_vid_offline": "भिडियो फाइल डाउनलोड",
            "edit_resource": "स्रोत सम्पादन गर्नुहोस्",
        },
        "pages": {
            "report_header": "आपतकालीन केन्द्र",
            "report_subtitle": "घटना रिपोर्ट गर्नुहोस्, सुरक्षित चिन्ह लगाउनुहोस् र मद्दत माग्नुहोस्",
            "report_heading": "आपतकालीन प्रतिकार केन्द्र",
            "sos_header": "घटना रिपोर्ट गर्नुहोस्",
            "sos_heading": "SOS पठाउनुहोस्",
            "sos_sub": "आपतकालीन प्रकार छान्नुहोस्, त्यसपछि ट्याप, आवाज वा मौन मोडबाट पठाउनुहोस्।",
            "map_header": "नक्सा",
            "map_subtitle": "आपतकालीन सेवाहरू र सक्रिय घटनाहरू · {region}",
            "nearby_heading": "नजिकका आपतकालीन सेवाहरू खोज्नुहोस्",
            "incidents_header": "घटनाहरू",
            "incidents_subtitle": "सक्रिय घटना र प्राथमिकीकरण सूची · {region}",
            "incidents_heading": "सक्रिय घटनाहरू",
            "alerts_header": "सूचनाहरू",
            "alerts_subtitle": "सूचना इनबक्स र सुरक्षा जाँच · {region}",
            "alerts_heading": "सूचना र सुरक्षा जाँच",
            "security_header": "सुरक्षा",
            "security_subtitle": "गोपनीयता र डेटा सुरक्षा",
            "security_heading": "सुरक्षा र डेटा गोपनीयता",
        },
        "first_aid": {
            "page_title": "प्राथमिक उपचार मार्गदर्शन",
            "header_title": "प्राथमिक उपचार मार्गदर्शन",
            "header_subtitle": "चरणबद्ध आपतकालीन स्वास्थ्य सहायता · {region}",
            "heading": "चरणबद्ध प्राथमिक उपचार मार्गदर्शन",
            "subheading": "अंग्रेजी वा नेपालीमा स्पष्ट र प्रमाणित चरणबद्ध निर्देशनका लागि आपतकालीन श्रेणी छान्नुहोस्।",
            "disclaimer_title": "चिकित्सकीय अस्वीकरण र सुरक्षा सूचना",
            "disclaimer_body": (
                "प्राथमिक उपचारले व्यावसायिक स्वास्थ्य सहायता नआउन्जेल बिरामीलाई स्थिर राख्न मद्दत गर्छ तर यसले "
                "पेशेवर चिकित्सकीय उपचारको विकल्प लिँदैन। व्यक्ति अचेत भए, सामान्य श्वास नलिए वा ज्यान जोखिममा "
                "भए तुरुन्त एम्बुलेन्स (१०२) वा प्रहरी (१००) मा फोन गर्नुहोस्।"
            ),
            "search_placeholder": "प्राथमिक उपचार श्रेणी खोज्नुहोस् (जस्तै: रक्तस्राव, जलन, सीपीआर)...",
            "search_btn": "खोज्नुहोस्",
            "categories_count": "{count} आपतकालीन श्रेणीहरू",
            "open_steps": "चरणहरू हेर्नुहोस्",
            "steps_count": "{count} चरणहरू",
            "no_matches": "तपाईंको खोजसँग मिल्ने प्राथमिक उपचार श्रेणी फेला परेन।",
            "back_to_categories": "सबै प्राथमिक उपचार श्रेणीहरू",
            "step_progress": "चरण {current} / {total}",
            "prev_step": "अघिल्लो चरण",
            "next_step": "अर्को चरण",
            "all_steps_heading": "सबै क्रमागत चरणहरू",
            "safety_warning_heading": "अति महत्त्वपूर्ण सुरक्षा चेतावनी",
            "avoid_heading": "गर्न नहुने कार्यहरू (सावधानी)",
            "contacts_heading": "आपतकालीन सम्पर्क नम्बरहरू (नेपाल २४/७)",
            "assist_heading": "आपतकालीन सहायता अनुरोध गर्नुहोस्",
            "assist_desc": "तुरुन्त एम्बुलेन्स, उद्धार टोली वा नजिकको अस्पतालको जानकारी चाहिन्छ?",
            "request_medical_btn": "चिकित्सकीय मद्दत माग्नुहोस्",
            "send_sos_btn": "SOS चेतावनी पठाउनुहोस्",
            "report_emergency_btn": "आपतकालीन रिपोर्ट पठाउनुहोस्",
            "nearby_hospitals_btn": "नजिकका अस्पताल खोज्नुहोस्",
            "related_guides_heading": "सम्बन्धित पूर्वतयारी गाइडहरू",
        },
    },
}


def normalize_language(lang: str | None) -> str:
    """Return a supported language code ('en' or 'ne'), defaulting to 'en'."""
    cleaned = (lang or "").strip().lower()
    return cleaned if cleaned in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def resolve_language(
    query_lang: str | None = None,
    session_lang: str | None = None,
    cookie_lang: str | None = None,
) -> str:
    """Resolve the active language from query parameter, session, or cookie."""
    for candidate in (query_lang, session_lang, cookie_lang):
        cleaned = (candidate or "").strip().lower()
        if cleaned in SUPPORTED_LANGUAGES:
            return cleaned
    return DEFAULT_LANGUAGE


def translate(key: str, lang: str | None = None, **kwargs: Any) -> str:
    """Look up a dot-separated translation key (`domain.item`) with English fallback."""
    active_lang = normalize_language(lang)
    parts = (key or "").split(".", 1)
    if len(parts) != 2:
        return key

    domain, item = parts
    template = (
        TRANSLATIONS.get(active_lang, {}).get(domain, {}).get(item)
        or TRANSLATIONS[DEFAULT_LANGUAGE].get(domain, {}).get(item)
        or key
    )
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
    return template


def get_domain_translations(domain: str, lang: str | None = None) -> dict[str, str]:
    """Return a merged dictionary for a single translation domain with English fallback."""
    active_lang = normalize_language(lang)
    base = dict(TRANSLATIONS[DEFAULT_LANGUAGE].get(domain, {}))
    if active_lang != DEFAULT_LANGUAGE:
        base.update(TRANSLATIONS.get(active_lang, {}).get(domain, {}))
    return base


def get_all_translations(lang: str | None = None) -> dict[str, dict[str, str]]:
    """Return all organized translation domains for `lang` with English fallback."""
    active_lang = normalize_language(lang)
    return {
        domain: get_domain_translations(domain, active_lang)
        for domain in TRANSLATIONS[DEFAULT_LANGUAGE]
    }


def clear_session_preserving_language(session_obj, cookie_lang: str | None = None) -> str | None:
    """Clear Flask session data while preserving any explicit language preference."""
    existing_lang = session_obj.get("lang")
    preserved = (
        existing_lang
        if existing_lang in SUPPORTED_LANGUAGES
        else (cookie_lang if cookie_lang in SUPPORTED_LANGUAGES else None)
    )
    session_obj.clear()
    if preserved:
        session_obj["lang"] = preserved
    return preserved
