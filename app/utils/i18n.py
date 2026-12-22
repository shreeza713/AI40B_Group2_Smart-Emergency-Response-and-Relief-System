"""Small English/Nepali translation helper used by templates.

`t(key, **kwargs)` translates a key using the language stored in the
session. `translate(key, lang, **kwargs)` translates for an explicit
language. Unknown keys fall back to English, then to the key itself.
"""

from flask import has_request_context, session

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "ne")

TRANSLATIONS = {
    "en": {
        "common.all": "All",
        "common.reset": "Reset",
        "common.search_filter": "Search & Filter",
        "dashboard.page_title": "Dashboard",
        "dashboard.header_title": "Dashboard",
        "dashboard.header_subtitle": "Operations overview · {region}",
        "dashboard.overview_heading": "Emergency Operations Overview",
        "dashboard.overview_sub": "ResponZa command workspace · {region}",
        "dashboard.metric_units": "Response units on duty",
        "dashboard.metric_active": "Active",
        "dashboard.metric_readiness": "System readiness",
        "dashboard.metric_modules": "Workspace modules",
        "dashboard.metric_telemetry": "Encrypted telemetry",
        "dashboard.guides_tag": "USER STORY 4.4 · PREPAREDNESS & TRAINING",
        "dashboard.guides_title": "Access Preparedness Guides & Training",
        "dashboard.guides_sub": (
            "Browse Earthquake, Flood, Fire, Landslide, Storm, Road Accident, "
            "and general safety guides, watch training videos, view "
            "infographics, and download resources for offline use."
        ),
        "dashboard.guides_cta": "Open Guides",
        "dashboard.modules_title": "Integrated Team Modules",
        "dashboard.sign_out": "Sign Out",
        "dashboard.sos_title": "SOS & Emergency Help (Feature 1.1)",
        "dashboard.sos_cta": "Open SOS",
        "dashboard.alerts_title": "Safety Check-in & Emergency Contacts",
        "dashboard.alerts_cta": "Open Alerts",
        "dashboard.admin_title": "Admin Panel & Zone Configuration",
        "dashboard.admin_cta": "Open Admin",
        "dashboard.security_title": "Security & Data Privacy (Story 1.2)",
        "dashboard.security_cta": "Open Security",
        "dashboard.tracking_title": "Live Emergency Request Tracking",
        "dashboard.tracking_cta": "Track RZ1001",
        "dashboard.hero_eyebrow": "Emergency console · {region}",
        "dashboard.hero_welcome": "Welcome back, {name}.",
        "dashboard.hero_text": "Report emergencies, check in as safe and follow live alerts from one place.",
        "dashboard.cta_report": "Report emergency",
        "dashboard.cta_safe": "Check in as safe",
        "dashboard.status_title": "Live readiness",
        "dashboard.status_safe": "Safety check-in",
        "dashboard.status_safe_done": "Marked safe",
        "dashboard.status_safe_pending": "Not checked in",
        "dashboard.status_notifications": "Unread notifications",
        "dashboard.status_region": "Service region",
        "dashboard.metric_my_active": "Your active reports",
        "dashboard.metric_my_total": "Reports you sent",
        "dashboard.metric_safe": "Safe check-ins",
        "dashboard.metric_guides": "Preparedness guides",
        "dashboard.quick_title": "Quick actions",
        "dashboard.quick_sub": "Jump straight to the tool you need.",
        "dashboard.q_report_title": "Report an emergency",
        "dashboard.q_report_sub": "Send a structured emergency report.",
        "dashboard.q_sos_title": "SOS help",
        "dashboard.q_sos_sub": "Get urgent help by tap, voice or silent mode.",
        "dashboard.q_map_title": "Live map",
        "dashboard.q_map_sub": "See incidents and nearby emergency services.",
        "dashboard.q_incidents_title": "Incidents",
        "dashboard.q_incidents_sub": "Follow the active incident queue.",
        "dashboard.q_alerts_title": "Alerts & contacts",
        "dashboard.q_alerts_sub": "Check your notifications and emergency contacts.",
        "dashboard.q_guides_title": "Preparedness guides",
        "dashboard.q_guides_sub": "Learn what to do before, during and after a disaster.",
        "dashboard.q_track_title": "Track a request",
        "dashboard.q_track_sub": "Check the status and ETA of an active request.",
        "dashboard.q_security_title": "Security & privacy",
        "dashboard.q_security_sub": "Manage consent and account data.",
        "dashboard.reports_title": "My recent reports",
        "dashboard.reports_empty_title": "No reports yet",
        "dashboard.reports_empty_sub": "Reports you submit from the Report page will appear here.",
        "dashboard.reports_link": "New report",
        "guides.page_title": "Preparedness Guides & Training",
        "guides.header_title": "Preparedness Guides & Training",
        "guides.header_subtitle": (
            "Disaster safety guides, training videos, and offline downloads · {region}"
        ),
        "guides.heading": "Preparedness Resources",
        "guides.subheading": (
            "Browse verified disaster preparedness guides, training videos, "
            "and infographics for offline readiness."
        ),
        "guides.manage_admin": "Manage Guides (Admin)",
        "guides.search_placeholder": "Search by title, disaster, or safety topic...",
        "guides.all_categories": "All Disaster Categories",
        "guides.all_formats": "All Formats",
        "guides.no_resources_title": "No preparedness resources found",
        "guides.read_guide": "Read guide",
        "guides.view_infographic": "View infographic",
        "guides.watch_training": "Watch training video",
        "guides.download_pdf": "Download PDF",
        "guides.download_image": "Download Image",
        "guides.download_video": "Download Video",
        "guides.download_pdf_offline": "Download PDF for offline use",
        "guides.download_img_offline": "Download image for offline use",
        "guides.download_vid_offline": "Download video for offline use",
        "guides.edit_resource": "Edit resource",
        "guides.detail_header_title": "Preparedness Guide",
        "guides.back_to_guides": "Back to guides",
        "language.english": "English",
        "language.nepali": "Nepali",
        "language.select_aria": "Select language. Current language: {language_name}",
        "language.available_aria": "Available languages",
        "nav.primary_aria": "Primary Navigation",
        "nav.sections_aria": "Main sections",
        "nav.dashboard": "Dashboard",
        "nav.report": "Report",
        "nav.map": "Map",
        "nav.incidents": "Incidents",
        "nav.alerts": "Alerts",
        "nav.guides": "Guides",
        "nav.admin": "Admin",
        "nav.admin_map": "Live Map",
        "nav.settings": "Settings",
        "pages.alerts_header": "Notifications",
        "pages.alerts_heading": "Notifications & Safety Check-in",
        "pages.alerts_subtitle": "Alerts inbox & safety check-in · {region}",
        "pages.incidents_header": "Incidents",
        "pages.incidents_heading": "Incident Queue",
        "pages.incidents_subtitle": "Active emergency incidents · {region}",
        "pages.map_header": "Map",
        "pages.map_subtitle": (
            "Live incidents, safe routes & nearby emergency services · {region}"
        ),
        "pages.nearby_heading": "Find nearby emergency services",
        "topbar.units_on_duty": "{count} units on duty",
        "topbar.notifications_aria": "Notifications ({count})",
        "topbar.notifications_heading": "Notifications ({count})",
        "topbar.mark_all_read": "Mark all read",
        "topbar.delete_all": "Delete all",
        "topbar.no_notifications": "No notifications",
        "topbar.view_all_notifications": "View all notifications",
    },
    "ne": {
        "common.all": "सबै",
        "common.reset": "रिसेट",
        "common.search_filter": "खोज्नुहोस् र फिल्टर गर्नुहोस्",
        "dashboard.page_title": "ड्यासबोर्ड",
        "dashboard.header_title": "ड्यासबोर्ड",
        "dashboard.header_subtitle": "सञ्चालन सिंहावलोकन · {region}",
        "dashboard.overview_heading": "आपतकालीन सञ्चालन सिंहावलोकन",
        "dashboard.overview_sub": "ResponZa कमाण्ड कार्यक्षेत्र · {region}",
        "dashboard.metric_units": "ड्युटीमा रहेका प्रतिकार्य एकाइहरू",
        "dashboard.metric_active": "सक्रिय",
        "dashboard.metric_readiness": "प्रणाली तयारी",
        "dashboard.metric_modules": "कार्यक्षेत्र मोड्युलहरू",
        "dashboard.metric_telemetry": "इन्क्रिप्टेड टेलिमेट्री",
        "dashboard.guides_tag": "प्रयोगकर्ता कथा ४.४ · तयारी र प्रशिक्षण",
        "dashboard.guides_title": "तयारी मार्गदर्शिका र प्रशिक्षण पहुँच",
        "dashboard.guides_sub": (
            "भूकम्प, बाढी, आगलागी, पहिरो, आँधीबेहरी, सडक दुर्घटना र सामान्य "
            "सुरक्षा मार्गदर्शिका हेर्नुहोस्, प्रशिक्षण भिडियो हेर्नुहोस्, "
            "इन्फोग्राफिक हेर्नुहोस्, र अफलाइन प्रयोगका लागि डाउनलोड गर्नुहोस्।"
        ),
        "dashboard.guides_cta": "मार्गदर्शिका खोल्नुहोस्",
        "dashboard.modules_title": "एकीकृत टिम मोड्युलहरू",
        "dashboard.sign_out": "साइन आउट",
        "dashboard.sos_title": "SOS र आपतकालीन सहयोग",
        "dashboard.sos_cta": "SOS खोल्नुहोस्",
        "dashboard.alerts_title": "सुरक्षा चेक-इन र आपतकालीन सम्पर्क",
        "dashboard.alerts_cta": "अलर्ट खोल्नुहोस्",
        "dashboard.admin_title": "एडमिन प्यानल र जोन कन्फिगरेसन",
        "dashboard.admin_cta": "एडमिन खोल्नुहोस्",
        "dashboard.security_title": "सुरक्षा र डेटा गोपनीयता",
        "dashboard.security_cta": "सुरक्षा खोल्नुहोस्",
        "dashboard.tracking_title": "प्रत्यक्ष आपतकालीन अनुरोध ट्र्याकिङ",
        "dashboard.tracking_cta": "RZ1001 ट्र्याक गर्नुहोस्",
        "dashboard.hero_eyebrow": "आपतकालीन कन्सोल · {region}",
        "dashboard.hero_welcome": "पुनः स्वागत, {name}।",
        "dashboard.hero_text": "आपतकालीन रिपोर्ट पठाउनुहोस्, सुरक्षित चेक-इन गर्नुहोस् र प्रत्यक्ष अलर्टहरू एकै ठाउँबाट हेर्नुहोस्।",
        "dashboard.cta_report": "आपतकालीन रिपोर्ट",
        "dashboard.cta_safe": "सुरक्षित चेक-इन",
        "dashboard.status_title": "प्रत्यक्ष तयारी",
        "dashboard.status_safe": "सुरक्षा चेक-इन",
        "dashboard.status_safe_done": "सुरक्षित चिन्ह लगाइयो",
        "dashboard.status_safe_pending": "चेक-इन गरिएको छैन",
        "dashboard.status_notifications": "नपढेका सूचनाहरू",
        "dashboard.status_region": "सेवा क्षेत्र",
        "dashboard.metric_my_active": "तपाईंका सक्रिय रिपोर्टहरू",
        "dashboard.metric_my_total": "पठाइएका रिपोर्टहरू",
        "dashboard.metric_safe": "सुरक्षित चेक-इनहरू",
        "dashboard.metric_guides": "तयारी मार्गदर्शिकाहरू",
        "dashboard.quick_title": "छिटो पहुँच",
        "dashboard.quick_sub": "आवश्यक उपकरणमा सिधै जानुहोस्।",
        "dashboard.q_report_title": "आपतकालीन रिपोर्ट गर्नुहोस्",
        "dashboard.q_report_sub": "संरचित आपतकालीन रिपोर्ट पठाउनुहोस्।",
        "dashboard.q_sos_title": "SOS सहयोग",
        "dashboard.q_sos_sub": "ट्याप, आवाज वा मौन मोडबाट तत्काल सहयोग लिनुहोस्।",
        "dashboard.q_map_title": "प्रत्यक्ष नक्सा",
        "dashboard.q_map_sub": "घटनाहरू र नजिकका आपतकालीन सेवाहरू हेर्नुहोस्।",
        "dashboard.q_incidents_title": "घटनाहरू",
        "dashboard.q_incidents_sub": "सक्रिय घटना पङ्क्ति हेर्नुहोस्।",
        "dashboard.q_alerts_title": "अलर्ट र सम्पर्क",
        "dashboard.q_alerts_sub": "सूचनाहरू र आपतकालीन सम्पर्कहरू हेर्नुहोस्।",
        "dashboard.q_guides_title": "तयारी मार्गदर्शिका",
        "dashboard.q_guides_sub": "विपद्पूर्व, विपद्को समयमा र पछि के गर्ने सिक्नुहोस्।",
        "dashboard.q_track_title": "अनुरोध ट्र्याक गर्नुहोस्",
        "dashboard.q_track_sub": "सक्रिय अनुरोधको स्थिति र ETA हेर्नुहोस्।",
        "dashboard.q_security_title": "सुरक्षा र गोपनीयता",
        "dashboard.q_security_sub": "सहमति र खाता डेटा व्यवस्थापन गर्नुहोस्।",
        "dashboard.reports_title": "मेरा हालैका रिपोर्टहरू",
        "dashboard.reports_empty_title": "अहिलेसम्म कुनै रिपोर्ट छैन",
        "dashboard.reports_empty_sub": "रिपोर्ट पृष्ठबाट पठाइएका रिपोर्टहरू यहाँ देखिनेछन्।",
        "dashboard.reports_link": "नयाँ रिपोर्ट",
        "guides.page_title": "तयारी मार्गदर्शिका र प्रशिक्षण",
        "guides.header_title": "तयारी मार्गदर्शिका र प्रशिक्षण",
        "guides.header_subtitle": (
            "विपद् सुरक्षा मार्गदर्शिका, प्रशिक्षण भिडियो, र अफलाइन डाउनलोड · {region}"
        ),
        "guides.heading": "तयारी स्रोतहरू",
        "guides.subheading": (
            "अफलाइन तयारीका लागि प्रमाणित विपद् तयारी मार्गदर्शिका, "
            "प्रशिक्षण भिडियो, र इन्फोग्राफिक हेर्नुहोस्।"
        ),
        "guides.manage_admin": "मार्गदर्शिका व्यवस्थापन (एडमिन)",
        "guides.search_placeholder": "शीर्षक, विपद् वा सुरक्षा विषयले खोज्नुहोस्...",
        "guides.all_categories": "सबै विपद् श्रेणीहरू",
        "guides.all_formats": "सबै ढाँचाहरू",
        "guides.no_resources_title": "कुनै तयारी स्रोत भेटिएन",
        "guides.read_guide": "मार्गदर्शिका पढ्नुहोस्",
        "guides.view_infographic": "इन्फोग्राफिक हेर्नुहोस्",
        "guides.watch_training": "प्रशिक्षण भिडियो हेर्नुहोस्",
        "guides.download_pdf": "PDF डाउनलोड गर्नुहोस्",
        "guides.download_image": "तस्बिर डाउनलोड गर्नुहोस्",
        "guides.download_video": "भिडियो डाउनलोड गर्नुहोस्",
        "guides.download_pdf_offline": "अफलाइन प्रयोगका लागि PDF डाउनलोड गर्नुहोस्",
        "guides.download_img_offline": "अफलाइन प्रयोगका लागि तस्बिर डाउनलोड गर्नुहोस्",
        "guides.download_vid_offline": "अफलाइन प्रयोगका लागि भिडियो डाउनलोड गर्नुहोस्",
        "guides.edit_resource": "स्रोत सम्पादन गर्नुहोस्",
        "guides.detail_header_title": "तयारी मार्गदर्शिका",
        "guides.back_to_guides": "मार्गदर्शिकामा फर्कनुहोस्",
        "language.english": "अंग्रेजी",
        "language.nepali": "नेपाली",
        "language.select_aria": "भाषा छान्नुहोस्। हालको भाषा: {language_name}",
        "language.available_aria": "उपलब्ध भाषाहरू",
        "nav.primary_aria": "मुख्य नेभिगेसन",
        "nav.sections_aria": "मुख्य खण्डहरू",
        "nav.dashboard": "ड्यासबोर्ड",
        "nav.report": "रिपोर्ट",
        "nav.map": "नक्सा",
        "nav.incidents": "घटनाहरू",
        "nav.alerts": "अलर्टहरू",
        "nav.guides": "मार्गदर्शिका",
        "nav.admin": "एडमिन",
        "nav.admin_map": "प्रत्यक्ष नक्सा",
        "nav.settings": "सेटिङहरू",
        "pages.alerts_header": "सूचनाहरू",
        "pages.alerts_heading": "सूचना र सुरक्षा चेक-इन",
        "pages.alerts_subtitle": "अलर्ट इनबक्स र सुरक्षा चेक-इन · {region}",
        "pages.incidents_header": "घटनाहरू",
        "pages.incidents_heading": "घटना पङ्क्ति",
        "pages.incidents_subtitle": "सक्रिय आपतकालीन घटनाहरू · {region}",
        "pages.map_header": "नक्सा",
        "pages.map_subtitle": (
            "प्रत्यक्ष घटना, सुरक्षित मार्ग र नजिकका आपतकालीन सेवाहरू · {region}"
        ),
        "pages.nearby_heading": "नजिकका आपतकालीन सेवाहरू खोज्नुहोस्",
        "topbar.units_on_duty": "{count} एकाइहरू ड्युटीमा",
        "topbar.notifications_aria": "सूचनाहरू ({count})",
        "topbar.notifications_heading": "सूचनाहरू ({count})",
        "topbar.mark_all_read": "सबै पढेको चिन्ह लगाउनुहोस्",
        "topbar.delete_all": "सबै मेट्नुहोस्",
        "topbar.no_notifications": "कुनै सूचना छैन",
        "topbar.view_all_notifications": "सबै सूचनाहरू हेर्नुहोस्",
    },
}


def get_language() -> str:
    """Return the active language code from the session, defaulting to English."""
    if has_request_context():
        lang = session.get("lang")
        if lang in SUPPORTED_LANGUAGES:
            return lang
    return DEFAULT_LANGUAGE


def translate(key: str, lang: str = DEFAULT_LANGUAGE, **kwargs) -> str:
    """Translate a key for an explicit language and fill placeholders."""
    target = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
    text = TRANSLATIONS.get(target, {}).get(key)
    if text is None:
        text = TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def t(key: str, **kwargs) -> str:
    """Translate a key using the language stored in the session."""
    return translate(key, get_language(), **kwargs)
