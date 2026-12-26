// Site-wide voice navigation for blind and low-vision users.
// Reads the current page and task, then reads each control when it gets focus.
// Alt+S turns the voice guide on or off. Alt+R repeats the page instructions.

(function () {
  "use strict";

  if (window.ResponZaVoice) return;

  var STORE_KEY = "responza-voice-guide";
  var enabled = false;
  var toggleButton = null;
  var liveRegion = null;
  var lastSpokenText = "";
  var lastSpokenAt = 0;
  var lastFocusEl = null;
  var lastFocusAt = 0;
  var suppressFocusUntil = 0;
  var announceSeq = 0;

  var FEMALE_HINTS = [
    "female",
    "woman",
    "samantha",
    "victoria",
    "karen",
    "moira",
    "tessa",
    "fiona",
    "susan",
    "zira",
    "hazel",
    "aria",
    "jenny",
    "michelle",
    "neerja",
    "swara",
    "heera",
    "kalpana",
    "priya",
    "aditi",
    "sara",
    "emma",
    "olivia",
    "ava",
    "allison",
    "joanna",
    "kendra",
    "kimberly",
    "salli",
    "nicole",
    "amy",
    "ruth",
    "danielle",
    "google uk english female",
    "google us english",
  ];

  var MALE_HINTS = [
    "david",
    "mark",
    "george",
    "daniel",
    "alex",
    "fred",
    "tom",
    "rishi",
    "guy",
    "ryan",
    "christopher",
    "eric",
    "brian",
    "matthew",
    "james",
    "oliver",
    "thomas",
    "brandon",
    "jason",
    "kevin",
    "justin",
    "joey",
    "stephen",
    "liam",
    "william",
    "noah",
    "richard",
    "google uk english male",
  ];

  var PAGE_RULES = [
    {
      match: /^\/admin\/login/,
      en: "Sign in to the admin panel. Enter your email and password, then press the sign in button.",
      ne: "एडमिन प्यानलमा साइन इन गर्नुहोस्। इमेल र पासवर्ड लेख्नुहोस्, त्यसपछि साइन इन बटन थिच्नुहोस्।",
    },
    {
      match: /^\/admin\/reports\/export/,
      en: "Choose a date range and filters, then download anonymized data.",
      ne: "मिति दायरा र फिल्टर छान्नुहोस्, त्यसपछि अनाम गरिएको डाटा डाउनलोड गर्नुहोस्।",
    },
    {
      match: /^\/admin\/reports/,
      en: "Review reports in priority order. Change severity, status, or assigned units, or open a report to edit it.",
      ne: "रिपोर्टहरू प्राथमिकताका क्रममा हेर्नुहोस्। गम्भीरता, स्थिति वा खटाइएको टोली बदल्नुहोस्, वा सम्पादन गर्न रिपोर्ट खोल्नुहोस्।",
    },
    {
      match: /^\/admin\/users/,
      en: "Search for a user, then verify, unlock, or delete the account.",
      ne: "प्रयोगकर्ता खोज्नुहोस्, त्यसपछि खाता प्रमाणित, अनलक वा मेटाउनुहोस्।",
    },
    {
      match: /^\/admin\/announcements/,
      en: "Write a title and message, then publish the announcement for all users.",
      ne: "शीर्षक र सन्देश लेख्नुहोस्, त्यसपछि सबै प्रयोगकर्ताका लागि घोषणा प्रकाशित गर्नुहोस्।",
    },
    {
      match: /^\/admin\/messages/,
      en: "Read user messages, type your reply, then send it.",
      ne: "प्रयोगकर्ताका सन्देश पढ्नुहोस्, जवाफ टाइप गर्नुहोस्, त्यसपछि पठाउनुहोस्।",
    },
    {
      match: /^\/admin\/responders/,
      en: "Review available responders and assign the best one.",
      ne: "उपलब्ध उद्धारकर्ताहरू हेर्नुहोस् र उपयुक्त एकलाई खटाउनुहोस्।",
    },
    {
      match: /^\/admin\/shelters/,
      en: "Check occupancy, update shelter capacity, or assign a shelter manager.",
      ne: "खाली ठाउँ हेर्नुहोस्, आश्रयस्थलको क्षमता अद्यावधिक गर्नुहोस्, वा व्यवस्थापक तोक्नुहोस्।",
    },
    {
      match: /^\/admin\/metrics/,
      en: "Choose filters to review response times, then export the report if needed.",
      ne: "प्रतिक्रिया समय हेर्न फिल्टर छान्नुहोस्, आवश्यक भए प्रतिवेदन निकाल्नुहोस्।",
    },
    {
      match: /^\/admin\/victim-locations/,
      en: "Check active victim locations and nearby alerts.",
      ne: "सक्रिय पीडित स्थान र नजिकका चेतावनीहरू हेर्नुहोस्।",
    },
    {
      match: /^\/admin\/guides/,
      en: "Search resources, then add, view, or edit a preparedness guide.",
      ne: "सामग्री खोज्नुहोस्, त्यसपछि तयारी गाइड थप्नुहोस्, हेर्नुहोस् वा सम्पादन गर्नुहोस्।",
    },
    {
      match: /^\/admin\/live-map/,
      en: "Monitor active incidents and select a marker for details.",
      ne: "सक्रिय घटनाहरू निगरानी गर्नुहोस् र विवरणका लागि चिन्ह छान्नुहोस्।",
    },
    {
      match: /^\/admin\/profile/,
      en: "Review your account details and update your profile.",
      ne: "आफ्नो खाता विवरण हेर्नुहोस् र प्रोफाइल अद्यावधिक गर्नुहोस्।",
    },
    {
      match: /^\/admin\/settings/,
      en: "Change your accessibility, theme, and notification options, then save.",
      ne: "पहुँच, थिम र सूचना विकल्प बदल्नुहोस्, त्यसपछि सुरक्षित गर्नुहोस्।",
    },
    {
      match: /^\/admin\/?$|^\/admin\/dashboard/,
      en: "Review reports, users, and announcements. Use the admin menu to open a section.",
      ne: "रिपोर्ट, प्रयोगकर्ता र घोषणा हेर्नुहोस्। कुनै खण्ड खोल्न एडमिन मेनु प्रयोग गर्नुहोस्।",
    },
    {
      match: /^\/hazards\/admin/,
      en: "Review reported hazards and verify or reject them.",
      ne: "रिपोर्ट गरिएका खतराहरू हेर्नुहोस् र प्रमाणित वा अस्वीकार गर्नुहोस्।",
    },
    {
      match: /^\/hazards/,
      en: "Read verified hazards and report a new hazard if needed.",
      ne: "प्रमाणित खतराहरू पढ्नुहोस् र आवश्यक भए नयाँ खतरा रिपोर्ट गर्नुहोस्।",
    },
    {
      match: /^\/workspace\/donations/,
      en: "Review donations and receipt details.",
      ne: "दान र रसिदको विवरण हेर्नुहोस्।",
    },
    {
      match: /^\/workspace\/feedback/,
      en: "Rate a completed response and add comments.",
      ne: "सम्पन्न प्रतिक्रियाको मूल्याङ्कन गर्नुहोस् र टिप्पणी थप्नुहोस्।",
    },
    {
      match: /^\/workspace\/risk-scores/,
      en: "Review disaster risk by area and refresh scores if needed.",
      ne: "क्षेत्र अनुसार प्रकोप जोखिम हेर्नुहोस् र आवश्यक भए स्कोर ताजा गर्नुहोस्।",
    },
    {
      match: /^\/workspace\/analytics/,
      en: "Review incident trends and export data if needed.",
      ne: "घटना प्रवृत्ति हेर्नुहोस् र आवश्यक भए डाटा निकाल्नुहोस्।",
    },
    {
      match: /^\/workspace\/assignments/,
      en: "Accept or decline pending responder tasks.",
      ne: "पर्खिरहेका उद्धारकर्ता कार्य स्वीकार वा अस्वीकार गर्नुहोस्।",
    },
    {
      match: /^\/inventory/,
      en: "Check stock levels, search by barcode, add an item, or record stock movement.",
      ne: "स्टक स्तर हेर्नुहोस्, बारकोडले खोज्नुहोस्, सामान थप्नुहोस् वा स्टक आउने-जाने रेकर्ड गर्नुहोस्।",
    },
    {
      match: /^\/report\/sos/,
      en: "Choose the emergency type and location, then send the alert.",
      ne: "आपतकालीन प्रकार र स्थान छान्नुहोस्, त्यसपछि अलर्ट पठाउनुहोस्।",
    },
    {
      match: /^\/report\/media/,
      en: "Attach a photo or video and send the report.",
      ne: "फोटो वा भिडियो संलग्न गर्नुहोस् र रिपोर्ट पठाउनुहोस्।",
    },
    {
      match: /^\/report\/emergency/,
      en: "Fill in the emergency details one field at a time, then submit.",
      ne: "आपतकालीन विवरण एक-एक फाँटमा भर्नुहोस्, त्यसपछि पेश गर्नुहोस्।",
    },
    {
      match: /^\/report/,
      en: "Choose the emergency type, enter the location and description, then submit the report.",
      ne: "आपतकालीन प्रकार छान्नुहोस्, स्थान र विवरण लेख्नुहोस्, त्यसपछि रिपोर्ट पेश गर्नुहोस्।",
    },
    {
      match: /^\/offline-report/,
      en: "Prepare an emergency report and send it when the network returns.",
      ne: "आपतकालीन रिपोर्ट तयार गर्नुहोस् र नेटवर्क आएपछि पठाउनुहोस्।",
    },
    {
      match: /^\/map/,
      en: "Check active incidents and safe routes. Use the filters or map buttons.",
      ne: "सक्रिय घटना र सुरक्षित बाटो हेर्नुहोस्। फिल्टर वा नक्सा बटन प्रयोग गर्नुहोस्।",
    },
    {
      match: /^\/alerts\/notifications/,
      en: "Read your alerts and mark important messages as read.",
      ne: "आफ्ना अलर्ट पढ्नुहोस् र महत्त्वपूर्ण सन्देश पढिएको चिन्ह लगाउनुहोस्।",
    },
    {
      match: /^\/alerts\/history/,
      en: "Review your past safety check-ins.",
      ne: "आफ्ना पहिलेका सुरक्षित जानकारीहरू हेर्नुहोस्।",
    },
    {
      match: /^\/alerts/,
      en: "Check warnings in your area and mark yourself safe if you are safe.",
      ne: "आफ्नो क्षेत्रका चेतावनी हेर्नुहोस् र सुरक्षित हुनुहुन्छ भने सुरक्षित चिन्ह लगाउनुहोस्।",
    },
    {
      match: /^\/incidents\/[^/]+/,
      en: "Review this incident and update its status or details if needed.",
      ne: "यो घटना हेर्नुहोस् र आवश्यक भए स्थिति वा विवरण अद्यावधिक गर्नुहोस्।",
    },
    {
      match: /^\/incidents/,
      en: "Review active emergencies and open one for details.",
      ne: "सक्रिय आपतकालीन घटना हेर्नुहोस् र विवरणका लागि एउटा खोल्नुहोस्।",
    },
    {
      match: /^\/guides\/admin/,
      en: "Search resources, then add, view, or edit a preparedness guide.",
      ne: "सामग्री खोज्नुहोस्, त्यसपछि तयारी गाइड थप्नुहोस्, हेर्नुहोस् वा सम्पादन गर्नुहोस्।",
    },
    {
      match: /^\/guides\/\d+/,
      en: "Read this guide carefully. Use the download button if you need it offline.",
      ne: "यो गाइड ध्यान दिएर पढ्नुहोस्। अफलाइन चाहिए डाउनलोड बटन प्रयोग गर्नुहोस्।",
    },
    {
      match: /^\/guides/,
      en: "Search or choose a category, then open a guide to read or download it.",
      ne: "खोज्नुहोस् वा श्रेणी छान्नुहोस्, त्यसपछि गाइड पढ्न वा डाउनलोड गर्न खोल्नुहोस्।",
    },
    {
      match: /^\/first-aid\/[^/]+/,
      en: "Follow the first aid steps one by one. Read each step, then move to the next.",
      ne: "प्राथमिक उपचारका चरणहरू एक-एक गरी पालना गर्नुहोस्। हरेक चरण पढेर अर्कोमा जानुहोस्।",
    },
    {
      match: /^\/first-aid/,
      en: "Choose an emergency category to see step-by-step first aid instructions.",
      ne: "चरणबद्ध प्राथमिक उपचार निर्देशन हेर्न आपतकालीन श्रेणी छान्नुहोस्।",
    },
    {
      match: /^\/shelters/,
      en: "Check available space and open a shelter for details.",
      ne: "खाली ठाउँ हेर्नुहोस् र विवरणका लागि आश्रयस्थल खोल्नुहोस्।",
    },
    {
      match: /^\/hospitals/,
      en: "Check available beds and hospital services.",
      ne: "उपलब्ध शैया र अस्पताल सेवा हेर्नुहोस्।",
    },
    {
      match: /^\/responders/,
      en: "Review suggested responders and assign one.",
      ne: "सुझाइएका उद्धारकर्ता हेर्नुहोस् र एक जनालाई खटाउनुहोस्।",
    },
    {
      match: /^\/messages/,
      en: "Read your messages and send a reply if needed.",
      ne: "आफ्ना सन्देश पढ्नुहोस् र आवश्यक भए जवाफ पठाउनुहोस्।",
    },
    {
      match: /^\/account\/settings/,
      en: "Change text size, theme, voice guidance, and account options, then save your settings.",
      ne: "अक्षर आकार, थिम, आवाज गाइड र खाता विकल्प बदल्नुहोस्, त्यसपछि सेटिङ सुरक्षित गर्नुहोस्।",
    },
    {
      match: /^\/account\/profile/,
      en: "Review your account details and trusted emergency contacts.",
      ne: "आफ्नो खाता विवरण र विश्वसनीय आपतकालीन सम्पर्क हेर्नुहोस्।",
    },
    {
      match: /^\/account\/notifications/,
      en: "Choose which alerts you receive and set quiet hours.",
      ne: "कुन अलर्ट पाउने छान्नुहोस् र शान्त समय तोक्नुहोस्।",
    },
    {
      match: /^\/account\/volunteer-registration/,
      en: "Fill in your skills and availability, then save.",
      ne: "आफ्नो सीप र उपलब्धता भर्नुहोस्, त्यसपछि सुरक्षित गर्नुहोस्।",
    },
    {
      match: /^\/security/,
      en: "Review your data consent and privacy options.",
      ne: "आफ्नो डाटा सहमति र गोपनीयता विकल्प हेर्नुहोस्।",
    },
    {
      match: /^\/track-emergency/,
      en: "Check the status of your emergency request.",
      ne: "आफ्नो आपतकालीन अनुरोधको स्थिति हेर्नुहोस्।",
    },
    {
      match: /^\/login/,
      en: "Enter your email or phone and password, then press sign in.",
      ne: "इमेल वा फोन र पासवर्ड लेख्नुहोस्, त्यसपछि साइन इन थिच्नुहोस्।",
    },
    {
      match: /^\/register/,
      en: "Fill in your details one field at a time, then submit.",
      ne: "आफ्नो विवरण एक-एक फाँटमा भर्नुहोस्, त्यसपछि पेश गर्नुहोस्।",
    },
    {
      match: /^\/verify-otp/,
      en: "Enter the verification code you received and press verify.",
      ne: "प्राप्त गरेको प्रमाणीकरण कोड लेख्नुहोस् र प्रमाणित गर्नुहोस्।",
    },
    {
      match: /^\/forgot-password/,
      en: "Enter your email to receive a reset code.",
      ne: "रिसेट कोड पाउन आफ्नो इमेल लेख्नुहोस्।",
    },
    {
      match: /^\/reset-password/,
      en: "Enter your new password and save it.",
      ne: "नयाँ पासवर्ड लेख्नुहोस् र सुरक्षित गर्नुहोस्।",
    },
    {
      match: /^\/dashboard/,
      en: "Review emergency alerts and use the quick actions for help, reports, and guides.",
      ne: "आपतकालीन अलर्ट हेर्नुहोस् र मद्दत, रिपोर्ट र गाइडका लागि द्रुत कार्य प्रयोग गर्नुहोस्।",
    },
  ];

  function isNepali() {
    return (document.documentElement.lang || "en").toLowerCase().indexOf("ne") === 0;
  }

  function text(en, ne) {
    return isNepali() ? ne : en;
  }

  function loadVoices() {
    if (!("speechSynthesis" in window)) return [];
    try {
      return window.speechSynthesis.getVoices() || [];
    } catch (_error) {
      return [];
    }
  }

  function voiceIsFemale(name) {
    var lower = (name || "").toLowerCase();
    if (/\bfemale\b/.test(lower)) return true;
    return FEMALE_HINTS.some(function (hint) {
      return lower.indexOf(hint) !== -1;
    });
  }

  function voiceIsMale(name) {
    if (voiceIsFemale(name)) return false;
    var lower = (name || "").toLowerCase();
    if (/\bmale\b/.test(lower)) return true;
    return MALE_HINTS.some(function (hint) {
      return lower.indexOf(hint) !== -1;
    });
  }

  function pickVoice(wantNepali) {
    var voices = loadVoices();
    if (!voices.length) return { voice: null, female: false };

    var target = wantNepali ? "ne" : "en";
    var matching = voices.filter(function (voice) {
      return (voice.lang || "").toLowerCase().indexOf(target) === 0;
    });
    // Do not force a voice from another language when the target voice is missing.
    if (!matching.length) return { voice: null, female: false };

    var best = null;
    var bestScore = -9999;
    var bestFemale = false;

    matching.forEach(function (voice) {
      var name = voice.name || "";
      var lang = (voice.lang || "").toLowerCase();
      var female = voiceIsFemale(name);
      var score = 0;

      if (female) score += 100;
      if (voiceIsMale(name)) score -= 100;
      if (!wantNepali && /^en[-_]us/.test(lang)) score += 8;
      if (!wantNepali && /^en[-_]gb/.test(lang)) score += 4;
      if (wantNepali && /^ne[-_]np/.test(lang)) score += 8;
      if (voice.localService) score += 2;
      if (voice.default) score += 1;

      if (score > bestScore) {
        bestScore = score;
        best = voice;
        bestFemale = female;
      }
    });

    return { voice: best, female: bestFemale };
  }

  function speak(message, options) {
    if (!message) return;
    if (liveRegion) liveRegion.textContent = message;
    if (!("speechSynthesis" in window)) return;

    var force = options && options.force;
    var now = Date.now();
    if (!force && message === lastSpokenText && now - lastSpokenAt < 2500) return;
    lastSpokenText = message;
    lastSpokenAt = now;

    try {
      window.speechSynthesis.cancel();
    } catch (_error) {
      // Ignore speech cancel errors.
    }

    var wantNepali = isNepali();
    var picked = pickVoice(wantNepali);
    var utterance = new SpeechSynthesisUtterance(message);
    utterance.lang = wantNepali ? "ne-NP" : "en-US";
    if (picked.voice) {
      utterance.voice = picked.voice;
      if (picked.voice.lang) utterance.lang = picked.voice.lang;
    }
    utterance.rate = 0.95;
    utterance.pitch = picked.female ? 1.0 : 1.18;
    utterance.volume = 1;
    window.speechSynthesis.speak(utterance);
  }

  function stopSpeech() {
    if ("speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch (_error) {}
    }
  }

  function isVisible(element) {
    if (!element || element.hidden) return false;
    if (element.closest("[hidden]")) return false;
    var style = window.getComputedStyle(element);
    if (style.display === "none" || style.visibility === "hidden") return false;
    var rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function labelWithoutControl(labelEl, control) {
    if (!labelEl) return "";
    try {
      var clone = labelEl.cloneNode(true);
      clone.querySelectorAll("input, select, textarea, button").forEach(function (node) {
        if (node !== control) node.remove();
      });
      var activeControl = clone.querySelector("input, select, textarea, button");
      if (activeControl) activeControl.remove();
      return (clone.textContent || "").replace(/\s+/g, " ").trim();
    } catch (_error) {
      return "";
    }
  }

  function elementLabel(element) {
    var label =
      element.getAttribute("aria-label") ||
      element.getAttribute("title") ||
      "";
    if (!label && element.getAttribute("aria-labelledby")) {
      var ids = element.getAttribute("aria-labelledby").split(/\s+/);
      label = ids
        .map(function (id) {
          var node = document.getElementById(id);
          return node ? node.textContent : "";
        })
        .join(" ");
    }
    if (!label && element.id) {
      var labelEl = document.querySelector('label[for="' + element.id + '"]');
      if (labelEl) label = labelEl.textContent;
    }
    if (!label) {
      var wrap = element.closest("label");
      if (wrap) label = labelWithoutControl(wrap, element);
    }
    if (!label) label = element.textContent || "";
    if (!label && (element.tagName === "INPUT" || element.tagName === "TEXTAREA")) {
      label = element.getAttribute("placeholder") || element.getAttribute("name") || "";
    }
    return label.replace(/\s+/g, " ").trim().slice(0, 140);
  }

  function pageTitle() {
    var nodes = document.querySelectorAll(".topbar__title, main h1, h1");
    for (var i = 0; i < nodes.length; i += 1) {
      if (isVisible(nodes[i])) {
        var label = elementLabel(nodes[i]);
        if (label) return label;
      }
    }
    return (document.title || text("This page", "यो पृष्ठ"))
      .replace(/\s*[-—|]\s*ResponZa.*$/i, "")
      .trim();
  }

  function findPageRule() {
    var path = (window.location.pathname || "/").replace(/\/+$/, "") || "/";
    for (var i = 0; i < PAGE_RULES.length; i += 1) {
      if (PAGE_RULES[i].match.test(path)) return PAGE_RULES[i];
    }
    return null;
  }

  function genericGuidance() {
    var scope = document.querySelector("main") || document.body;
    var fields = scope.querySelectorAll(
      'input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]), select, textarea'
    ).length;
    var controls = scope.querySelectorAll('a[href], button, [role="button"]').length;
    if (fields > 0) {
      return text(
        "Fill in the fields on this page, then choose the button you need. Use Tab to move to the next field.",
        "यो पृष्ठका फाँटहरू भर्नुहोस्, त्यसपछि आवश्यक बटन थिच्नुहोस्। अर्को फाँटमा जान Tab थिच्नुहोस्।"
      );
    }
    if (controls > 0) {
      return text(
        "Use Tab to move through the buttons and links. Press Enter to open or activate a control.",
        "बटन र लिंकमा जान Tab थिच्नुहोस्। खोल्न वा सक्रिय गर्न Enter थिच्नुहोस्।"
      );
    }
    return text(
      "Read the information on this page. Use Tab to move forward.",
      "यो पृष्ठको जानकारी पढ्नुहोस्। अगाडि बढ्न Tab थिच्नुहोस्।"
    );
  }

  function collectFeedback() {
    var nodes = document.querySelectorAll(
      ".notice-bar, .error-bar, .site-announcement, [role=\"alert\"]"
    );
    var messages = [];
    nodes.forEach(function (node) {
      if (!isVisible(node) || node.closest(".vnav")) return;
      var message = (node.textContent || "").replace(/\s+/g, " ").trim();
      if (message && messages.indexOf(message) === -1) {
        messages.push(message);
      }
    });
    if (!messages.length) return [];

    // Read each message once per session so alerts do not repeat on every page.
    var readKey = "responza-voice-read-messages";
    var read = {};
    try {
      read = JSON.parse(window.sessionStorage.getItem(readKey) || "{}") || {};
    } catch (_error) {
      read = {};
    }
    var fresh = messages.filter(function (message) {
      return !read[message];
    });
    if (fresh.length) {
      fresh.forEach(function (message) {
        read[message] = 1;
      });
      var seen = Object.keys(read);
      if (seen.length > 20) {
        seen.slice(0, seen.length - 20).forEach(function (message) {
          delete read[message];
        });
      }
      try {
        window.sessionStorage.setItem(readKey, JSON.stringify(read));
      } catch (_error) {}
    }
    return fresh.slice(0, 2);
  }

  function pageMessage() {
    var rule = findPageRule();
    var task = rule ? text(rule.en, rule.ne) : genericGuidance();
    var parts = [text("Page: ", "पृष्ठ: ") + pageTitle() + ".", task];
    var feedback = collectFeedback();
    if (feedback.length) {
      parts.push(text("Message: ", "सन्देश: ") + feedback.join(". ") + ".");
    }
    return parts.join(" ");
  }

  function announcePage(includeOnPrefix) {
    var message = pageMessage();
    if (includeOnPrefix) {
      message = text("Voice guidance on. ", "आवाज गाइड खुल्यो। ") + message;
    }
    var seq = ++announceSeq;

    function deliver() {
      if (seq !== announceSeq || !enabled) return;
      suppressFocusUntil = Date.now() + 450;
      speak(message, { force: true });
    }

    // The browser can return its voice list a little after page load.
    if (loadVoices().length === 0) {
      var tries = 0;
      var timer = window.setInterval(function () {
        tries += 1;
        if (loadVoices().length > 0 || tries >= 10) {
          window.clearInterval(timer);
          deliver();
        }
      }, 150);
      return;
    }
    deliver();
  }

  function describeElement(element) {
    if (!element || element.closest(".vnav")) return "";
    var tag = element.tagName.toLowerCase();
    var label = elementLabel(element);
    if (!label) return "";
    var role = element.getAttribute("role");

    if (tag === "a") {
      return (
        text("Link: ", "लिंक: ") +
        label +
        ". " +
        text("Press Enter to open.", "खोल्न Enter थिच्नुहोस्।")
      );
    }
    if (tag === "button" || role === "button") {
      return (
        text("Button: ", "बटन: ") +
        label +
        ". " +
        text("Press Enter to activate.", "सक्रिय गर्न Enter थिच्नुहोस्।")
      );
    }
    if (tag === "select") {
      var selected =
        element.options && element.selectedIndex >= 0
          ? element.options[element.selectedIndex].text
          : "";
      return (
        text("Select field: ", "छान्ने फाँट: ") +
        label +
        (selected ? text(", selected ", " छानिएको ") + selected : "") +
        ". " +
        text("Use arrow keys to change.", "बदल्न arrow keys थिच्नुहोस्।")
      );
    }
    if (tag === "textarea") {
      var areaValue = element.value ? text(", current value ", " हालको मान ") + element.value : "";
      return (
        text("Text area: ", "पाठ फाँट: ") +
        label +
        areaValue +
        ". " +
        text("Type your answer.", "उत्तर टाइप गर्नुहोस्।")
      );
    }
    if (tag === "input") {
      var type = (element.type || "text").toLowerCase();
      if (type === "checkbox" || type === "radio") {
        return (
          text("Check box: ", "चेक बक्स: ") +
          label +
          ", " +
          (element.checked ? text("checked", "छानिएको") : text("not checked", "छानिएको छैन")) +
          ". " +
          text("Press Space to change.", "बदल्न Space थिच्नुहोस्।")
        );
      }
      var value = element.value ? text(", current value ", " हालको मान ") + element.value : "";
      return (
        text("Field: ", "फाँट: ") +
        label +
        value +
        ". " +
        text("Type here.", "यहाँ टाइप गर्नुहोस्।")
      );
    }
    if (/^h[1-6]$/.test(tag)) {
      return text("Heading: ", "शीर्षक: ") + label + ".";
    }
    return text("Item: ", "वस्तु: ") + label + ".";
  }

  function controlSelector() {
    return 'a[href], button, input:not([type="hidden"]), select, textarea, [role="button"], [tabindex]:not([tabindex="-1"])';
  }

  function visibleControls() {
    var scope = document.querySelector("main") || document.body;
    var controls = Array.prototype.slice.call(scope.querySelectorAll(controlSelector()));
    Array.prototype.slice
      .call(document.querySelectorAll(".sidebar a[href]"))
      .forEach(function (link) {
        if (controls.indexOf(link) === -1) controls.push(link);
      });
    return controls.filter(function (el) {
      return !el.closest(".vnav") && el.type !== "hidden" && isVisible(el);
    });
  }

  function focusRelative(direction) {
    var controls = visibleControls();
    if (!controls.length) return;
    var current = document.activeElement;
    var currentIndex = controls.indexOf(current);
    var nextIndex = currentIndex === -1 ? 0 : currentIndex + direction;
    if (nextIndex < 0) nextIndex = controls.length - 1;
    if (nextIndex >= controls.length) nextIndex = 0;
    controls[nextIndex].focus();
  }

  function onFocusIn(event) {
    if (!enabled) return;
    var el = event.target;
    if (!el || el === document.body || el.closest(".vnav")) return;
    if (Date.now() < suppressFocusUntil) return;
    if (el === lastFocusEl && Date.now() - lastFocusAt < 1200) return;
    lastFocusEl = el;
    lastFocusAt = Date.now();
    var message = describeElement(el);
    if (message) speak(message);
  }

  function onControlChange(event) {
    if (!enabled) return;
    var el = event.target;
    if (!el || el.closest(".vnav")) return;
    var tag = el.tagName.toLowerCase();
    if (tag === "select") {
      var label = elementLabel(el);
      var selected =
        el.options && el.selectedIndex >= 0 ? el.options[el.selectedIndex].text : el.value;
      speak(
        text("Selected ", "छानिएको ") +
          (label ? label + ": " : "") +
          selected +
          "."
      );
      return;
    }
    if (tag === "input") {
      var type = (el.type || "text").toLowerCase();
      if (type === "checkbox" || type === "radio") {
        var fieldLabel = elementLabel(el);
        speak(
          (fieldLabel ? fieldLabel + ": " : "") +
            (el.checked ? text("checked.", "छानिएको।") : text("not checked.", "छानिएको छैन।"))
        );
      }
    }
  }

  function start(announce) {
    if (!("speechSynthesis" in window)) {
      if (liveRegion) {
        liveRegion.textContent = text(
          "Voice is not supported by this browser.",
          "यो ब्राउजरमा आवाज समर्थित छैन।"
        );
      }
      return;
    }
    var wasEnabled = enabled;
    enabled = true;
    try {
      window.localStorage.setItem(STORE_KEY, "1");
    } catch (_error) {}
    updateButtons();
    if (announce !== false) {
      announcePage(!wasEnabled);
    }
  }

  function stop() {
    enabled = false;
    announceSeq += 1;
    try {
      window.localStorage.setItem(STORE_KEY, "0");
    } catch (_error) {}
    stopSpeech();
    updateButtons();
    if (liveRegion) {
      liveRegion.textContent = text("Voice guidance off.", "आवाज गाइड बन्द।");
    }
  }

  function toggle() {
    if (enabled) stop();
    else start(true);
  }

  function repeat() {
    if (!enabled) start(false);
    announcePage(false);
  }

  function openCurrent() {
    var el = document.activeElement;
    if (!el || el === document.body) return;
    if (el.tagName === "A" && el.href) {
      window.location.href = el.href;
      return;
    }
    if (el.tagName === "BUTTON" || el.getAttribute("role") === "button") {
      el.click();
      return;
    }
    el.focus();
  }

  function help() {
    speak(
      text(
        "Voice navigation reads the page name, what you need to do, and each control when you focus it. Press Alt S to turn it off. Press Alt R to repeat the page instructions.",
        "आवाज नेभिगेसनले पृष्ठको नाम, के गर्नुपर्ने हो, र फोकस गरेको हरेक नियन्त्रण पढ्छ। बन्द गर्न Alt S थिच्नुहोस्। पृष्ठ निर्देशन दोहोर्याउन Alt R थिच्नुहोस्।"
      ),
      { force: true }
    );
  }

  function updateButtons() {
    if (!toggleButton) return;
    toggleButton.setAttribute("aria-pressed", enabled ? "true" : "false");
    toggleButton.setAttribute("aria-keyshortcuts", "Alt+S");
    toggleButton.textContent = enabled
      ? text("Voice guide: on", "आवाज गाइड: खुला")
      : text("Voice guide: off", "आवाज गाइड: बन्द");
    toggleButton.setAttribute(
      "aria-label",
      enabled
        ? text("Voice guidance is on. Press to turn off.", "आवाज गाइड खुला छ। बन्द गर्न थिच्नुहोस्।")
        : text("Voice guidance is off. Press to turn on.", "आवाज गाइड बन्द छ। खोल्न थिच्नुहोस्।")
    );
    toggleButton.title = enabled
      ? text("Turn voice guidance off (Alt+S)", "आवाज गाइड बन्द गर्नुहोस् (Alt+S)")
      : text("Turn voice guidance on (Alt+S)", "आवाज गाइड खोल्नुहोस् (Alt+S)");
  }

  function injectStyles() {
    if (document.getElementById("vnav-styles")) return;
    var style = document.createElement("style");
    style.id = "vnav-styles";
    style.textContent = [
      ".vnav { position: fixed; right: 16px; bottom: 16px; z-index: 9999;",
      "  font-family: inherit; }",
      ".vnav__toggle { background: #0f766e; color: #ffffff; border: 2px solid #ffffff;",
      "  border-radius: 999px; padding: 12px 18px; min-height: 48px; font-size: 15px;",
      "  font-weight: 700; cursor: pointer; box-shadow: 0 6px 18px rgba(0,0,0,.32); }",
      ".vnav__toggle[aria-pressed=\"true\"] { background: #0b5f58; }",
      ".vnav__toggle:focus { outline: 3px solid #f59e0b; outline-offset: 3px; }",
      ".vnav__sr { position: absolute; width: 1px; height: 1px; overflow: hidden;",
      "  clip: rect(0 0 0 0); white-space: nowrap; }",
    ].join("\n");
    document.head.appendChild(style);
  }

  function buildUi() {
    injectStyles();

    var wrap = document.createElement("div");
    wrap.className = "vnav";
    wrap.setAttribute("data-vnav", "1");

    toggleButton = document.createElement("button");
    toggleButton.type = "button";
    toggleButton.className = "vnav__toggle";
    toggleButton.addEventListener("click", toggle);

    liveRegion = document.createElement("p");
    liveRegion.className = "vnav__sr";
    liveRegion.setAttribute("role", "status");
    liveRegion.setAttribute("aria-live", "polite");
    liveRegion.setAttribute("aria-atomic", "true");

    wrap.appendChild(toggleButton);
    document.body.appendChild(wrap);
    document.body.appendChild(liveRegion);
    updateButtons();
  }

  function handleKeys(event) {
    if (!event.altKey || event.ctrlKey || event.metaKey) return;
    var key = (event.key || "").toLowerCase();
    if (key === "s") {
      event.preventDefault();
      toggle();
    } else if (key === "r") {
      event.preventDefault();
      repeat();
    }
  }

  function init() {
    buildUi();
    document.addEventListener("keydown", handleKeys, true);
    document.addEventListener("focusin", onFocusIn, true);
    document.addEventListener("change", onControlChange, true);

    if ("speechSynthesis" in window) {
      try {
        window.speechSynthesis.onvoiceschanged = function () {
          loadVoices();
        };
        loadVoices();
      } catch (_error) {}
    }

    var saved = "0";
    try {
      saved = window.localStorage.getItem(STORE_KEY) || "0";
    } catch (_error) {}
    var wanted = saved === "1";
    var checkbox = document.getElementById("voice_guidance");
    if (checkbox && checkbox.checked) wanted = true;

    if (wanted) {
      enabled = true;
      updateButtons();
      window.setTimeout(function () {
        if (enabled) announcePage(false);
      }, 650);
    }
  }

  window.ResponZaVoice = {
    start: function () {
      start(true);
    },
    stop: stop,
    toggle: toggle,
    speak: speak,
    announcePage: function () {
      announcePage(false);
    },
    repeat: repeat,
    next: function () {
      focusRelative(1);
    },
    previous: function () {
      focusRelative(-1);
    },
    open: openCurrent,
    help: help,
    setEnabled: function (value) {
      if (value) {
        enabled = true;
        updateButtons();
      } else {
        stop();
      }
    },
    isEnabled: function () {
      return enabled;
    },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
