"""First-Aid Guidance model backed by MySQL (first_aid_guides) with verified fallback data."""

from __future__ import annotations

import json
import os
from typing import Any

from app.models.base_model import BaseModel
from app.utils.db import get_db_connection
from app.utils.emergency_icons import get_icon_for_category
from app.utils.translations import normalize_language

# Medically recognized basic first-aid instructions (WHO / IFRC / Red Cross / AHA aligned)
# with explicit safety warnings and actions to avoid.
VERIFIED_FIRST_AID_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "slug": "bleeding",
        "sort_order": 1,
        "urgency": "Critical",
        "urgency_en": "Immediate Pressure",
        "urgency_ne": "तुरुन्त दबाब दिनुहोस्",
        "icon_category": "Bleeding",
        "related_disaster_type": "General Emergency Preparedness",
        "en": {
            "title": "Bleeding",
            "summary": "Control heavy external bleeding safely using firm direct pressure and clean dressings.",
            "warning": (
                "Call Ambulance (102) immediately if bleeding is spurting, does not stop after 10 minutes of firm "
                "pressure, covers a large area, or the injured person feels dizzy, pale, or confused."
            ),
            "steps": [
                {
                    "title": "Ensure scene safety and protect yourself",
                    "detail": "Move away from ongoing hazards and wear disposable gloves or place a clean plastic barrier between your hands and the blood if available.",
                },
                {
                    "title": "Expose the wound gently",
                    "detail": "Cut or move clothing away from the wound to see the source of bleeding. Do not pull off fabric that is stuck to the wound.",
                },
                {
                    "title": "Apply firm, continuous direct pressure",
                    "detail": "Place a sterile gauze pad or clean cloth directly over the wound and press firmly with your palm or fingers.",
                },
                {
                    "title": "Add dressings without removing the first layer",
                    "detail": "If blood soaks through, place another clean pad on top and keep pressing firmly so you do not disturb forming clots.",
                },
                {
                    "title": "Keep the injured person still and warm",
                    "detail": "Help the person lie down flat, cover them with a blanket or jacket to prevent shock, and stay with them until medical help (102) arrives.",
                },
            ],
            "avoid": [
                "Do NOT apply mud, ash, turmeric, toothpaste, coffee powder, or unsterile substances to an open wound.",
                "Do NOT remove a deeply embedded object (glass, metal, or wood); apply gentle pressure around the object instead.",
                "Do NOT remove blood-soaked dressings; layer fresh clean cloth on top.",
            ],
        },
        "ne": {
            "title": "रक्तस्राव (Bleeding)",
            "summary": "सफा कपडा र निरन्तर दबाबको प्रयोग गरी बाहिरी रक्तस्राव सुरक्षित रूपमा नियन्त्रण गर्नुहोस्।",
            "warning": (
                "रगत छिटा फाल्दै बगेमा, १० मिनेट थिच्दा पनि नरोकिएमा, वा घाइते व्यक्ति चक्कर लाग्ने, "
                "पहेँलो हुने वा अलमलमा परेमा तुरुन्त एम्बुलेन्स (१०२) मा फोन गर्नुहोस्।"
            ),
            "steps": [
                {
                    "title": "वरिपरिको सुरक्षा जाँच्नुहोस् र हात सुरक्षित राख्नुहोस्",
                    "detail": "खतरामुक्त स्थानमा रहनुहोस् र सम्भव भए पन्जा वा सफा प्लास्टिकको आवरण प्रयोग गरी रगतसँग सिधा सम्पर्कबाट बच्नुहोस्।",
                },
                {
                    "title": "घाउ स्पष्ट देखिने बनाउनुहोस्",
                    "detail": "रगत बगेको ठाउँ हेर्न कपडा बिस्तारै हटाउनुहोस्। घाउमा टाँसिएको कपडा जबरजस्ती नतान्नुहोस्।",
                },
                {
                    "title": "सफा कपडाले सिधा र बलियो दबाब दिनुहोस्",
                    "detail": "घाउमाथि सफा गज वा सफा कपडा राखेर हत्केला वा औँलाले लगातार कसिलो दबाब दिनुहोस्।",
                },
                {
                    "title": "पहिलो कपडा नहटाई अर्को तह थप्नुहोस्",
                    "detail": "कपडा रगतले भिजेमा पहिलेको कपडा ननिकाली त्यसैमाथि अर्को सफा कपडा राखेर थिचिरहनुहोस्।",
                },
                {
                    "title": "बिरामीलाई आरामले सुताएर न्यानो राख्नुहोस्",
                    "detail": "बिरामीलाई समतल सुताउनुहोस्, शरीर न्यानो राख्न कम्बल वा कपडाले ढाक्नुहोस् र १०२ एम्बुलेन्स नआउन्जेल निगरानी गर्नुहोस्।",
                },
            ],
            "avoid": [
                "खुला घाउमा माटो, खरानी, बेसार, मञ्जन वा फोहोर सामग्री कहिल्यै नलगाउनुहोस्।",
                "घाउमा गहिरो गाडिएको सिसा वा धारिलो वस्तु आफैँ ननिकाल्नुहोस्; त्यसको वरिपरि मात्र दबाब दिनुहोस्।",
                "रगतले भिजेको पहिलो कपडा नझिक्नुहोस्, त्यसमाथि अर्को सफा कपडा थप्नुहोस्।",
            ],
        },
    },
    {
        "slug": "burns",
        "sort_order": 2,
        "urgency": "High",
        "urgency_en": "Cool 20 Minutes",
        "urgency_ne": "२० मिनेट चिसो पानी",
        "icon_category": "Burns",
        "related_disaster_type": "Fire",
        "en": {
            "title": "Burns",
            "summary": "Cool thermal burns promptly with clean running water and protect the injured skin cleanly.",
            "warning": (
                "Seek immediate emergency care (102) for burns on the face, airway, hands, feet, groin, or joints, "
                "burns larger than the casualty's palm, chemical or electrical burns, or burns in young children and elders."
            ),
            "steps": [
                {
                    "title": "Stop the burning process safely",
                    "detail": "Move the person away from heat, smoke, or chemicals. For electrical burns, switch off the power source before touching the person.",
                },
                {
                    "title": "Cool the burn under cool running water for 20 minutes",
                    "detail": "Hold the burned area under cool or lukewarm running tap water for up to 20 minutes to stop deeper tissue damage and ease pain.",
                },
                {
                    "title": "Remove rings, watches, and loose clothing",
                    "detail": "Gently take off jewelry or unburned tight clothing near the injury before swelling starts. Leave any fabric stuck to the burn untouched.",
                },
                {
                    "title": "Cover loosely with a clean non-stick dressing",
                    "detail": "Wrap or cover the cooled burn loosely with clean cling film, a clean plastic bag (for hands/feet), or sterile non-fluffy gauze.",
                },
                {
                    "title": "Keep the person warm and seek medical review",
                    "detail": "Keep the unburned body covered so the casualty does not get chilled while cooling the burn, and contact medical care (102) for severe burns.",
                },
            ],
            "avoid": [
                "Do NOT apply ice, ice water, butter, cooking oil, toothpaste, eggs, or home ointments onto a burn.",
                "Do NOT pop or drain burn blisters—they protect against infection.",
                "Do NOT peel off clothing or melted material stuck to the burned skin.",
            ],
        },
        "ne": {
            "title": "जलन / पोलाइ (Burns)",
            "summary": "पोलेको भागलाई सफा बगिरहेको चिसो पानीले २० मिनेट चिस्याएर सफा रूपमा छोप्नुहोस्।",
            "warning": (
                "अनुहार, सास फेर्ने नली, हात, खुट्टा वा जोर्नीमा पोलेको, हत्केलाभन्दा ठूलो क्षेत्र पोलेको, "
                "बिजुली वा रसायनले पोलेको वा बालबालिका/वृद्धलाई पोलेमा तुरुन्त एम्बुलेन्स (१०२) बोलाउनुहोस्।"
            ),
            "steps": [
                {
                    "title": "सुरक्षित रूपमा पोल्ने स्रोतबाट टाढा हटाउनुहोस्",
                    "detail": "आगो, तातो वस्तु वा धुवाँबाट बिरामीलाई हटाउनुहोस्। बिजुलीको झट्का भएमा छुनुपूर्व मुख्य स्विच बन्द गर्नुहोस्।",
                },
                {
                    "title": "पोलेको ठाउँमा २० मिनेट चिसो बगिरहेको पानी हाल्नुहोस्",
                    "detail": "दुखाइ कम गर्न र भित्री छाला जोगिन सामान्य चिसो बगिरहेको पानीले कम्तीमा २० मिनेटसम्म पखाल्नुहोस्।",
                },
                {
                    "title": "औँठी, घडी र खुकुलो कपडा बिस्तारै हटाउनुहोस्",
                    "detail": "सुन्निनुअघि पोलेको भाग नजिकको गहना वा कपडा हटाउनुहोस्, तर छालामा टाँसिएको कपडा नतान्नुहोस्।",
                },
                {
                    "title": "सफा र नटाँसिने आवरणले हल्का ढाक्नुहोस्",
                    "detail": "चिस्याएपछि सफा क्लिङ फिल्म, सफा प्लास्टिक वा नरम सफा कपडाले घाउ कसिलो नपारी छोप्नुहोस्।",
                },
                {
                    "title": "शरीर न्यानो राख्नुहोस् र चिकित्सकीय जाँच गराउनुहोस्",
                    "detail": "चिस्याउँदा बिरामीको बाँकी शरीर चिसो नहोस् भनी न्यानो राख्नुहोस् र गम्भीर पोलाइमा १०२ मा सम्पर्क गर्नुहोस्।",
                },
            ],
            "avoid": [
                "पोलेको ठाउँमा बरफ, घिउ, तेल, मञ्जन, अण्डा वा घरेलु लेप कहिल्यै नलगाउनुहोस्।",
                "पोलेर उठेको फोका नफुटाउनुहोस्, यसले संक्रमणबाट बचाउँछ।",
                "छालामा टाँसिएको कपडा जबरजस्ती उक्काउने प्रयास नगर्नुहोस्।",
            ],
        },
    },
    {
        "slug": "fractures",
        "sort_order": 3,
        "urgency": "High",
        "urgency_en": "Immobilize",
        "urgency_ne": "हल्लिन नदिनुहोस्",
        "icon_category": "Fractures",
        "related_disaster_type": "Earthquake",
        "en": {
            "title": "Fractures",
            "summary": "Keep suspected broken bones immobilized in the position found without forcing realignment.",
            "warning": (
                "If you suspect a neck, back, pelvic, or thigh bone injury, or if bone is visible through the skin, "
                "do NOT move the casualty unless they are in immediate life-threatening danger. Call 102 immediately."
            ),
            "steps": [
                {
                    "title": "Keep the injured person completely still",
                    "detail": "Reassure the person and ask them not to move the injured limb or body part.",
                },
                {
                    "title": "Control any open bleeding gently",
                    "detail": "If skin is broken, cover the wound with a sterile dressing and apply gentle pressure around—not directly onto—protruding bone.",
                },
                {
                    "title": "Support and immobilize in the position found",
                    "detail": "Use rolled blankets, pillows, clothing, or padded splints to support the joints above and below the injury so the bone cannot shift.",
                },
                {
                    "title": "Apply a wrapped cold pack for closed injuries",
                    "detail": "For swelling without an open wound, place a cold pack wrapped in a cloth near the injury for 15–20 minutes to ease pain.",
                },
                {
                    "title": "Check circulation and arrange medical transport",
                    "detail": "Ensure bandages are snug but not tight—fingers or toes should stay warm and pink. Call Ambulance (102) or transport safely if minor.",
                },
            ],
            "avoid": [
                "Do NOT attempt to straighten, push back, or realign a deformed or protruding bone.",
                "Do NOT move someone with suspected spinal, neck, or hip fractures unless immediate danger (fire/collapse) forces evacuation.",
                "Do NOT give food or liquids in case emergency surgery is required.",
            ],
        },
        "ne": {
            "title": "हड्डी भाँचिएको / फ्र्याक्चर (Fractures)",
            "summary": "भाँचिएको शंका लागेको अंगलाई जबर्जस्ती नमोडी जस्ताको तस्तै स्थिर राख्नुहोस्।",
            "warning": (
                "गर्दन, मेरुदण्ड, कम्मर वा तिघ्राको हड्डी भाँचिएको शंका लागेमा वा हड्डी छालाबाहिर देखिएमा "
                "तत्काल ज्यान जोखिम नभए घाइतेलाई नसार्नुहोस्। तुरुन्त १०२ मा फोन गर्नुहोस्।"
            ),
            "steps": [
                {
                    "title": "घाइते व्यक्तिलाई शान्त र स्थिर राख्नुहोस्",
                    "detail": "आश्वस्त पार्नुहोस् र चोट लागेको हातखुट्टा वा शरीरको भाग नहल्लाउन भन्नुहोस्।",
                },
                {
                    "title": "खुला घाउ वा रगत बगेको भए बिस्तारै छोप्नुहोस्",
                    "detail": "हड्डी बाहिर निस्किएको भए हड्डीमा सिधै नथिची सफा कपडाले घाउको वरिपरि हल्का सहारा दिनुहोस्।",
                },
                {
                    "title": "अंगलाई भेटिएको अवस्थामै स्थिर (Immobilize) बनाउनुहोस्",
                    "detail": "तकिया, दोब्र्याएको कपडा वा नरम काम्रोको सहाराले चोटको माथि र तलको जोर्नीलाई अड्याएर हल्लिन नदिनुहोस्।",
                },
                {
                    "title": "बन्द चोट सुन्निएमा कपडामा बेरेको चिसो सेकाइ राख्नुहोस्",
                    "detail": "छाला नफुटेको चोटमा दुखाइ र सुजन कम गर्न कपडामा बेरेको चिसो प्याक १५–२० मिनेट राख्नुहोस्।",
                },
                {
                    "title": "रक्तसञ्चार जाँच्नुहोस् र अस्पताल पुर्‍याउने व्यवस्था गर्नुहोस्",
                    "detail": "ब्यान्डेज धेरै कसिलो नभएको (औँला तातो र सामान्य रङको रहेको) यकिन गरी १०२ एम्बुलेन्स बोलाउनुहोस्।",
                },
            ],
            "avoid": [
                "बाङ्गिएको वा बाहिर निस्किएको हड्डीलाई सिधा पार्ने वा भित्र धकेल्ने प्रयास कहिल्यै नगर्नुहोस्।",
                "गर्दन वा ढाडको चोट शंकास्पद भएमा आगो वा भत्किने खतरा नभएको खण्डमा बिरामीलाई नउठाउनुहोस्।",
                "शल्यक्रिया आवश्यक पर्न सक्ने भएकाले घाइतेलाई खानेकुरा वा पानी नदिनुहोस्।",
            ],
        },
    },
    {
        "slug": "fainting-unconsciousness",
        "sort_order": 4,
        "urgency": "Critical",
        "urgency_en": "Airway & Breathing",
        "urgency_ne": "श्वास र होस जाँच",
        "icon_category": "Fainting and unconsciousness",
        "related_disaster_type": "General Emergency Preparedness",
        "en": {
            "title": "Fainting and Unconsciousness",
            "summary": "Check responsiveness and breathing first, protect the airway, and call emergency services.",
            "warning": (
                "If the person does not wake up within 1–2 minutes, is not breathing normally, has chest pain, "
                "seizures, or head injury, call Ambulance (102) immediately and be ready to start CPR."
            ),
            "steps": [
                {
                    "title": "Check safety and response (Tap and Shout)",
                    "detail": "Ensure the area is safe. Gently tap the person's shoulders and ask loudly, 'Are you okay?'",
                },
                {
                    "title": "Check breathing for up to 10 seconds",
                    "detail": "Look for normal chest rise and listen for normal breathing. Occasional gasps are NOT normal breathing—if not breathing normally, call 102 and begin CPR.",
                },
                {
                    "title": "If unresponsive and breathing normally, use the recovery position",
                    "detail": "Carefully roll the person onto their side, bend the top knee for stability, and gently tilt the head back slightly to keep the airway open.",
                },
                {
                    "title": "If conscious after fainting, keep lying down",
                    "detail": "Keep the person lying flat in fresh air, loosen tight collars or belts, and slightly elevate their legs if there is no injury.",
                },
                {
                    "title": "Monitor continuously until recovery or help arrives",
                    "detail": "Stay with the person, watch breathing closely, and help them sit up very slowly only after full recovery.",
                },
            ],
            "avoid": [
                "Do NOT pour or splash water on the person's face, and do NOT slap or shake them.",
                "Do NOT give food, water, or medicine to someone who is unconscious or drowsy (choking hazard).",
                "Do NOT leave an unconscious breathing person flat on their back—place them in the recovery position.",
            ],
        },
        "ne": {
            "title": "बेहोस वा मूर्च्छा (Fainting & Unconsciousness)",
            "summary": "होस र श्वासप्रश्वास जाँच्नुहोस्, श्वासनली खुला राख्नुहोस् र तुरुन्त सहायता बोलाउनुहोस्।",
            "warning": (
                "१–२ मिनेटभित्र होस नआएमा, सामान्य श्वास नचलेमा, छाती दुखेमा, छारे रोग वा टाउकोमा चोट भएमा "
                "तुरुन्त १०२ मा फोन गर्नुहोस् र आवश्यक परे सीपीआर (CPR) सुरु गर्न तयार रहनुहोस्।"
            ),
            "steps": [
                {
                    "title": "सुरक्षा यकिन गरी काँधमा थपथपाउँदै बोलाउनुहोस्",
                    "detail": "ठाउँ सुरक्षित छ भनी पक्का गर्नुहोस्। बिरामीको काँध हल्का थपथपाएर ठूलो स्वरमा 'के तपाईं ठीक हुनुहुन्छ?' भनी सोध्नुहोस्।",
                },
                {
                    "title": "१० सेकेन्डसम्म सामान्य श्वास जाँच्नुहोस्",
                    "detail": "छाती सामान्य रूपमा उठेको र श्वास चलेको हेर्नुहोस्। श्वास नचलेमा वा अस्वाभाविक स्वाँस्वाँ मात्र भए तुरुन्त १०२ मा फोन गरी सीपीआर सुरु गर्नुहोस्।",
                },
                {
                    "title": "बेहोस तर सामान्य श्वास चलिरहेमा रिकभरी पोजिसनमा राख्नुहोस्",
                    "detail": "बिरामीलाई सावधानीपूर्वक कोल्टे सुताउनुहोस्, माथिल्लो खुट्टा दोब्र्याएर अड्याउनुहोस् र जिब्रोले श्वास नथुनोस् भनी टाउको हल्का पछाडि ढल्काउनुहोस्।",
                },
                {
                    "title": "मूर्च्छा परेर तुरुन्त होस आएमा सुताइरहनुहोस्",
                    "detail": "खुला हावामा समतल सुताउनुहोस्, कसिलो कपडा खुकुलो पार्नुहोस् र चोट नभएमा खुट्टा हल्का माथि उठाउनुहोस्।",
                },
                {
                    "title": "पूर्ण सुधार नहुन्जेल वा मद्दत नआउन्जेल निगरानी गर्नुहोस्",
                    "detail": "बिरामीलाई एक्लै नछोड्नुहोस् र पूर्ण होस नआउन्जेल हतारमा नउठाउनुहोस्।",
                },
            ],
            "avoid": [
                "बेहोस व्यक्तिको अनुहारमा पानी नछ्याप्नुहोस्, नपिट्नुहोस् वा जोडले नहल्लाउनुहोस्।",
                "बेहोस वा अर्धचेत व्यक्तिलाई पानी, खाना वा औषधि नखुवाउनुहोस् (सर्किएर ज्यान जान सक्छ)।",
                "सामान्य श्वास चलिरहेको बेहोस व्यक्तिलाई उत्तानो नछोड्नुहोस्; कोल्टे (Recovery Position) राख्नुहोस्।",
            ],
        },
    },
    {
        "slug": "choking",
        "sort_order": 5,
        "urgency": "Critical",
        "urgency_en": "Clear Airway",
        "urgency_ne": "श्वासनली खोल्नुहोस्",
        "icon_category": "Choking",
        "related_disaster_type": "General Emergency Preparedness",
        "en": {
            "title": "Choking",
            "summary": "Identify severe airway blockage quickly and alternate firm back blows with abdominal thrusts.",
            "warning": (
                "If the person cannot cough, speak, or breathe, call Ambulance (102) immediately while starting aid. "
                "If they become unresponsive, lower them safely to the floor and start CPR."
            ),
            "steps": [
                {
                    "title": "Assess if coughing is effective",
                    "detail": "Ask 'Are you choking?' If they can cough strongly and speak, encourage them to keep coughing without hitting their back.",
                },
                {
                    "title": "Deliver up to 5 firm back blows",
                    "detail": "If they cannot cough or breathe, lean the person forward, support their chest with one hand, and give up to 5 sharp blows between the shoulder blades with the heel of your hand.",
                },
                {
                    "title": "Deliver up to 5 abdominal thrusts (adults & children over 1 year)",
                    "detail": "Stand behind them, place a fist just above the navel (below the breastbone), grasp it with your other hand, and pull inward and upward sharply up to 5 times. (Use chest thrusts if pregnant.)",
                },
                {
                    "title": "Repeat cycles of 5 back blows and 5 thrusts",
                    "detail": "Continue alternating 5 back blows and 5 abdominal thrusts until the object comes out or emergency help takes over.",
                },
                {
                    "title": "If the person becomes unconscious, begin CPR",
                    "detail": "Support them gently to the ground, ensure 102 has been called, and start chest compressions immediately (look inside mouth only if an object is clearly visible before breaths).",
                },
            ],
            "avoid": [
                "Do NOT put your fingers blindly into the throat (blind finger sweeps can push the object deeper).",
                "Do NOT give abdominal thrusts to infants under 1 year old (use 5 infant back blows and 5 chest thrusts instead).",
                "Do NOT give water or food to try to wash down a lodged object.",
            ],
        },
        "ne": {
            "title": "घाँटी अड्किएको / चोकिङ (Choking)",
            "summary": "गम्भीर श्वास अवरोध तुरुन्त पहिचान गरी पिठ्युँमा थपथपाइ र पेटको दबाब (Thrust) दिनुहोस्।",
            "warning": (
                "व्यक्ति खोक्न, बोल्न वा सास फेर्न नसक्ने भए तुरुन्त मद्दत सुरु गर्दै १०२ मा फोन गर्नुहोस्। "
                "व्यक्ति बेहोस भएमा भुइँमा सुताएर तुरुन्त सीपीआर (CPR) सुरु गर्नुहोस्।"
            ),
            "steps": [
                {
                    "title": "खोक्न सकेको छ कि छैन जाँच्नुहोस्",
                    "detail": "'के तपाईंको घाँटी अड्किएको हो?' सोध्नुहोस्। व्यक्तिले जोडले खोक्न सकेको छ भने लगातार खोक्न प्रोत्साहन गर्नुहोस्।",
                },
                {
                    "title": "काँधको बीचमा ५ पटक बलियोसँग हत्केलाले हिर्काउनुहोस् (Back Blows)",
                    "detail": "खोक्न वा बोल्न नसके बिरामीलाई अगाडि झुकाउनुहोस्, एक हातले छाती अड्याउनुहोस् र अर्को हातको हत्केलाको फेदले दुई कुमको बीचमा ५ पटक कडा प्रहार गर्नुहोस्।",
                },
                {
                    "title": "पेटमा ५ पटक दबाब दिनुहोस् (१ वर्षमाथिका लागि Abdominal Thrusts)",
                    "detail": "बिरामीको पछाडि उभिएर नाभिभन्दा ठीक माथि मुठ्ठी राख्नुहोस्, अर्को हातले समाती भित्र र माथितिर ५ पटक झट्का दिनुहोस्। (गर्भवती भए छातीमा दबाब दिनुहोस्।)",
                },
                {
                    "title": "अड्किएको वस्तु ननिस्किएसम्म ५–५ चक्र दोहोर्‍याउनुहोस्",
                    "detail": "वस्तु बाहिर नआउन्जेल वा मद्दत नआउन्जेल ५ पटक पिठ्युँमा र ५ पटक पेटमा दबाब दिने क्रम जारी राख्नुहोस्।",
                },
                {
                    "title": "व्यक्ति बेहोस भएमा तुरुन्त सीपीआर (CPR) सुरु गर्नुहोस्",
                    "detail": "बिरामीलाई सुरक्षित रूपमा भुइँमा सुताउनुहोस्, १०२ मा खबर भएको यकिन गर्नुहोस् र छाती थिच्ने प्रक्रिया (CPR) सुरु गर्नुहोस्।",
                },
            ],
            "avoid": [
                "मुख वा घाँटीभित्र नदेखीकन औँला नहाल्नुहोस्, यसले अड्किएको वस्तु अझ भित्र धकेल्न सक्छ।",
                "१ वर्षमुनिका शिशुको पेटमा दबाब (Abdominal Thrust) नदिनुहोस्।",
                "अड्किएको वस्तु निल्न पानी वा खाना दिने प्रयास नगर्नुहोस्।",
            ],
        },
    },
    {
        "slug": "cpr-cardiac",
        "sort_order": 6,
        "urgency": "Critical",
        "urgency_en": "Call 102 & Compress",
        "urgency_ne": "१०२ र छाती थिच्नुहोस्",
        "icon_category": "CPR and cardiac emergencies",
        "related_disaster_type": "General Emergency Preparedness",
        "en": {
            "title": "CPR and Cardiac Emergencies",
            "summary": "Recognize cardiac arrest early, call 102, and perform uninterrupted high-quality chest compressions.",
            "warning": (
                "Every second counts in cardiac arrest. Call Ambulance (102) immediately, send someone for an AED if "
                "available, and start chest compressions right away if the person is unresponsive and not breathing normally."
            ),
            "steps": [
                {
                    "title": "Check scene safety and responsiveness",
                    "detail": "Ensure the area is safe. Tap the person firmly on the shoulders and shout to check for any response.",
                },
                {
                    "title": "Call 102 immediately and check breathing",
                    "detail": "Have someone call Ambulance (102) and bring an AED. Look at the chest for no more than 10 seconds—if there is no breathing or only occasional gasping, start CPR.",
                },
                {
                    "title": "Place hands on the center of the chest",
                    "detail": "Kneel beside the chest on a firm flat surface. Place the heel of one hand on the center of the chest (lower half of breastbone) and interlock your other hand on top.",
                },
                {
                    "title": "Push hard and fast (100–120 compressions/min)",
                    "detail": "Keep your arms straight and press down about 5 cm (2 inches) at a steady beat (100–120 per minute), letting the chest rise completely between each push.",
                },
                {
                    "title": "Continue Hands-Only CPR (or 30:2 if trained) & use AED",
                    "detail": "Do not stop compressions unless an AED tells you to stand clear, trained rescuers take over, or the person clearly wakes up and breathes normally.",
                },
            ],
            "avoid": [
                "Do NOT delay CPR to check for a pulse if you are not medically trained.",
                "Do NOT perform chest compressions on someone who is awake or breathing normally.",
                "Do NOT lean on the chest between compressions—allow full chest recoil.",
            ],
        },
        "ne": {
            "title": "सीपीआर (CPR) र हृदय आपतकाल",
            "summary": "हृदयघात वा मुटु बन्द भए तुरुन्त १०२ मा फोन गरी लगातार छाती थिच्ने (CPR) जीवनरक्षा कदम चाल्नुहोस्।",
            "warning": (
                "मुटुको आपतकालमा हरेक सेकेन्ड अमूल्य हुन्छ। व्यक्ति नबोल्ने र सामान्य श्वास नलिने भएमा "
                "तुरुन्त १०२ मा फोन गरी AED मगाउनुहोस् र एक क्षण ढिला नगरी छाती थिच्न सुरु गर्नुहोस्।"
            ),
            "steps": [
                {
                    "title": "सुरक्षा र होस जाँच्नुहोस्",
                    "detail": "ठाउँ सुरक्षित रहेको पक्का गरी काँधमा थपथपाएर ठूलो स्वरले बोलाउनुहोस्।",
                },
                {
                    "title": "तुरुन्त १०२ मा फोन गर्नुहोस् र १० सेकेन्डभित्र श्वास जाँच्नुहोस्",
                    "detail": "अरूलाई १०२ मा फोन गर्न र AED ल्याउन पठाउनुहोस्। श्वास नचलेमा वा हल्का स्वाँस्वाँ मात्र भए तुरुन्त सीपीआर सुरु गर्नुहोस्।",
                },
                {
                    "title": "कडा समतल सतहमा सुताएर छातीको बीचमा हात राख्नुहोस्",
                    "detail": "बिरामीलाई कडा सतहमा उत्तानो सुताउनुहोस्। छातीको बीचको हड्डीमा एक हातको हत्केलाको फेद राखी अर्को हातका औँला गाँसेर राख्नुहोस्।",
                },
                {
                    "title": "कडा र छिटो थिच्नुहोस् (प्रति मिनेट १००–१२० पटक)",
                    "detail": "कुहिना सिधा राखी छाती करिब ५ सेन्टिमिटर तल दबाउनुहोस् र हरेक थिचाइपछि छाती पूरा माथि उठ्न दिनुहोस्।",
                },
                {
                    "title": "अविच्छिन्न सीपीआर जारी राख्नुहोस् र उपलब्ध भए AED प्रयोग गर्नुहोस्",
                    "detail": "AED ले अलग हुन नभनेसम्म, दक्ष स्वास्थ्यकर्मी नआउन्जेल वा व्यक्तिले सामान्य श्वास नलिएसम्म छाती थिच्न नरोक्नुहोस्।",
                },
            ],
            "avoid": [
                "तालिम नभएको खण्डमा नाडी खोज्न समय खेर नफाल्नुहोस्; श्वास नभए तुरुन्त छाती थिच्नुहोस्।",
                "होसमा रहेको वा सामान्य श्वास लिइरहेको व्यक्तिलाई सीपीआर नगर्नुहोस्।",
                "हरेक थिचाइपछि छातीमाथि भार थिचेर नराख्नुहोस्; छाती पूरा खुल्न दिनुहोस्।",
            ],
        },
    },
    {
        "slug": "earthquake-injuries",
        "sort_order": 7,
        "urgency": "Critical",
        "urgency_en": "Aftershock & Trauma Care",
        "urgency_ne": "कम्पन र चोट व्यवस्थापन",
        "icon_category": "Earthquake-related injuries",
        "related_disaster_type": "Earthquake",
        "en": {
            "title": "Earthquake-Related Injuries",
            "summary": "Assess structural safety from aftershocks first, control trauma bleeding, and stabilize crush or debris injuries.",
            "warning": (
                "Expect aftershocks. Never enter unstable damaged buildings or use open flames near suspected gas leaks. "
                "For trapped casualties or prolonged crush injuries, call Rescue (102 / 1234 / 1114) urgently."
            ),
            "steps": [
                {
                    "title": "Check for structural hazards, gas leaks, and power lines",
                    "detail": "Before approaching an injured person, look above for loose masonry, falling glass, downed electrical wires, and smell for gas.",
                },
                {
                    "title": "Move to an open safe area only if safe to do so",
                    "detail": "If the casualty has no suspected neck/spine injury and is in immediate danger from falling debris, move them carefully to an open space away from walls.",
                },
                {
                    "title": "Control severe bleeding and clear dust from airway",
                    "detail": "Apply firm direct pressure with clean cloth to bleeding wounds, and gently clear dust or debris from around the mouth and nose so the person can breathe.",
                },
                {
                    "title": "Immobilize fractures and handle trapped/crush injuries carefully",
                    "detail": "Support suspected broken bones in place. If a limb has been pinned under heavy rubble for more than 15 minutes, summon rescue/medical teams (102/1234) immediately because sudden release requires urgent medical monitoring.",
                },
                {
                    "title": "Protect from shock and request RespONZa emergency help",
                    "detail": "Keep the injured person warm, calm, and covered from dust/cold while alerting Responders via SOS, Emergency Report, or 102/1234.",
                },
            ],
            "avoid": [
                "Do NOT re-enter cracked or partially collapsed buildings to retrieve belongings or treat minor injuries.",
                "Do NOT light matches, lighters, or switches near damaged buildings due to gas leak explosion risk.",
                "Do NOT drag or twist someone with suspected neck or back trauma unless in immediate mortal danger.",
            ],
        },
        "ne": {
            "title": "भूकम्प सम्बन्धी चोटपटक (Earthquake Injuries)",
            "summary": "पराकम्पन र भग्नावशेषको जोखिम जाँचेर रक्तस्राव नियन्त्रण तथा थिचिएको चोटको सुरक्षित व्यवस्थापन गर्नुहोस्।",
            "warning": (
                "पराकम्पन आउन सक्ने भएकाले कमजोर वा चर्किएको भवनभित्र नपस्नुहोस् र ग्यास चुहावटको शंकामा आगो नबाल्नुहोस्। "
                "भग्नावशेषमा थिचिएका घाइतेका लागि तुरुन्त १०२, १२३४ वा १११४ मा खबर गर्नुहोस्।"
            ),
            "steps": [
                {
                    "title": "भग्नावशेष, बिजुलीको तार र ग्यास चुहावट जाँच्नुहोस्",
                    "detail": "घाइतेनजिक जानुअघि माथिबाट खस्न सक्ने इँटा, सिसा, लत्रेको बिजुलीको तार र ग्यासको गन्ध छ कि छैन ध्यान दिनुहोस्।",
                },
                {
                    "title": "तत्काल खतरा भए मात्र खुला सुरक्षित स्थानमा सार्नुहोस्",
                    "detail": "गर्दन वा ढाडको चोटको शंका नभए र भत्किने खतरा भए घाइतेलाई पर्खाल र भवनबाट टाढा खुला ठाउँमा लैजानुहोस्।",
                },
                {
                    "title": "गम्भीर रक्तस्राव रोक्नुहोस् र मुख-नाकको धुलो सफा गर्नुहोस्",
                    "detail": "रगत बगेको घाउमा सफा कपडाले सिधा दबाब दिनुहोस् र सास फेर्न सहज होस् भनी मुख वरिपरिको धुलो बिस्तारै पुछ्नुहोस्।",
                },
                {
                    "title": "भाँचिएको अंग स्थिर राख्नुहोस् र थिचिएको चोटमा सावधानी अपनाउनुहोस्",
                    "detail": "भाँचिएको शंका लागेको हड्डीलाई अड्याउनुहोस्। १५ मिनेटभन्दा बढी भारी वस्तुले थिचिएको भए तुरुन्त उद्धार तथा मेडिकल टोली (१०२/१२३४) बोलाउनुहोस्।",
                },
                {
                    "title": "बिरामीलाई न्यानो राखी आपतकालीन सहायता अनुरोध गर्नुहोस्",
                    "detail": "धुलो र चिसोबाट जोगाएर न्यानो राख्नुहोस् र RespONZa SOS, आपतकालीन रिपोर्ट वा १०२/१२३४ मार्फत मद्दत बोलाउनुहोस्।",
                },
            ],
            "avoid": [
                "चर्किएको वा क्षतिग्रस्त भवनभित्र सामान निकाल्न वा सामान्य उपचारका लागि पुनः प्रवेश नगर्नुहोस्।",
                "ग्यास चुहिएर विस्फोट हुन सक्ने भएकाले सलाइ, लाइटर वा बिजुलीका स्विच नचलाउनुहोस्।",
                "गर्दन वा मेरुदण्डमा चोट लागेको शंका भए घाइतेलाई तान्ने वा बङ्ग्याउने काम नगर्नुहोस्।",
            ],
        },
    },
)


class FirstAidGuide(BaseModel):
    """Handles MySQL seeding/queries and bilingual step-by-step first-aid guidance."""

    CATEGORIES_ORDER = tuple(item["slug"] for item in VERIFIED_FIRST_AID_CATALOG)

    @property
    def table(self):
        return "first_aid_guides"

    @classmethod
    def ensure_schema_and_seed(cls) -> None:
        """Create first_aid_guides table if missing and upsert the 7 verified categories."""
        schema_path = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "..",
                "..",
                "database",
                "migrations",
                "005_create_first_aid_guides.sql",
            )
        )
        if not os.path.isfile(schema_path):
            return

        with open(schema_path, "r", encoding="utf-8") as handle:
            sql_text = handle.read()

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                for stmt in [s.strip() for s in sql_text.split(";") if s.strip()]:
                    cursor.execute(stmt)

                for entry in VERIFIED_FIRST_AID_CATALOG:
                    steps_payload = json.dumps(
                        {"en": entry["en"]["steps"], "ne": entry["ne"]["steps"]},
                        ensure_ascii=False,
                    )
                    avoid_payload = json.dumps(
                        {"en": entry["en"]["avoid"], "ne": entry["ne"]["avoid"]},
                        ensure_ascii=False,
                    )
                    cursor.execute(
                        """
                        INSERT INTO first_aid_guides (
                            slug, sort_order, urgency, icon_category, related_disaster_type,
                            title_en, title_ne, summary_en, summary_ne,
                            warning_en, warning_ne, steps_json, avoid_json
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            sort_order = VALUES(sort_order),
                            urgency = VALUES(urgency),
                            icon_category = VALUES(icon_category),
                            related_disaster_type = VALUES(related_disaster_type),
                            title_en = VALUES(title_en),
                            title_ne = VALUES(title_ne),
                            summary_en = VALUES(summary_en),
                            summary_ne = VALUES(summary_ne),
                            warning_en = VALUES(warning_en),
                            warning_ne = VALUES(warning_ne),
                            steps_json = VALUES(steps_json),
                            avoid_json = VALUES(avoid_json)
                        """,
                        (
                            entry["slug"],
                            entry["sort_order"],
                            entry["urgency"],
                            entry["icon_category"],
                            entry["related_disaster_type"],
                            entry["en"]["title"],
                            entry["ne"]["title"],
                            entry["en"]["summary"],
                            entry["ne"]["summary"],
                            entry["en"]["warning"],
                            entry["ne"]["warning"],
                            steps_payload,
                            avoid_payload,
                        ),
                    )
            connection.commit()
        except Exception:
            try:
                connection.rollback()
            except Exception:
                pass
            raise
        finally:
            connection.close()

    @staticmethod
    def _format_entry(entry: dict[str, Any], lang: str = "en") -> dict[str, Any]:
        active_lang = normalize_language(lang)
        loc = entry[active_lang]
        steps_en = entry["en"]["steps"]
        steps_ne = entry["ne"]["steps"]
        paired_steps = [
            {
                "number": idx + 1,
                "en": step_en,
                "ne": steps_ne[idx] if idx < len(steps_ne) else step_en,
                "title": (steps_ne[idx] if active_lang == "ne" and idx < len(steps_ne) else step_en)["title"],
                "detail": (steps_ne[idx] if active_lang == "ne" and idx < len(steps_ne) else step_en)["detail"],
            }
            for idx, step_en in enumerate(steps_en)
        ]
        avoid_en = entry["en"]["avoid"]
        avoid_ne = entry["ne"]["avoid"]
        paired_avoid = [
            {
                "en": item_en,
                "ne": avoid_ne[idx] if idx < len(avoid_ne) else item_en,
                "text": avoid_ne[idx] if active_lang == "ne" and idx < len(avoid_ne) else item_en,
            }
            for idx, item_en in enumerate(avoid_en)
        ]

        return {
            "slug": entry["slug"],
            "sort_order": entry["sort_order"],
            "urgency": entry["urgency"],
            "urgency_label": entry["urgency_ne"] if active_lang == "ne" else entry["urgency_en"],
            "urgency_en": entry["urgency_en"],
            "urgency_ne": entry["urgency_ne"],
            "icon_category": entry["icon_category"],
            "icon": get_icon_for_category(entry["icon_category"], active_lang),
            "related_disaster_type": entry.get("related_disaster_type"),
            "title": loc["title"],
            "summary": loc["summary"],
            "warning": loc["warning"],
            "en": entry["en"],
            "ne": entry["ne"],
            "steps": paired_steps,
            "step_count": len(paired_steps),
            "avoid": paired_avoid,
        }

    @classmethod
    def _row_to_entry(cls, row: dict[str, Any]) -> dict[str, Any]:
        steps_data = row.get("steps_json")
        if isinstance(steps_data, (bytes, bytearray)):
            steps_data = steps_data.decode("utf-8")
        if isinstance(steps_data, str):
            steps_data = json.loads(steps_data)

        avoid_data = row.get("avoid_json")
        if isinstance(avoid_data, (bytes, bytearray)):
            avoid_data = avoid_data.decode("utf-8")
        if isinstance(avoid_data, str):
            avoid_data = json.loads(avoid_data)

        fallback = next(
            (item for item in VERIFIED_FIRST_AID_CATALOG if item["slug"] == row.get("slug")),
            VERIFIED_FIRST_AID_CATALOG[0],
        )
        return {
            "slug": row["slug"],
            "sort_order": row.get("sort_order", fallback["sort_order"]),
            "urgency": row.get("urgency", fallback["urgency"]),
            "urgency_en": fallback["urgency_en"],
            "urgency_ne": fallback["urgency_ne"],
            "icon_category": row.get("icon_category", fallback["icon_category"]),
            "related_disaster_type": row.get("related_disaster_type", fallback["related_disaster_type"]),
            "en": {
                "title": row["title_en"],
                "summary": row["summary_en"],
                "warning": row["warning_en"],
                "steps": (steps_data or {}).get("en") or fallback["en"]["steps"],
                "avoid": (avoid_data or {}).get("en") or fallback["en"]["avoid"],
            },
            "ne": {
                "title": row["title_ne"],
                "summary": row["summary_ne"],
                "warning": row["warning_ne"],
                "steps": (steps_data or {}).get("ne") or fallback["ne"]["steps"],
                "avoid": (avoid_data or {}).get("ne") or fallback["ne"]["avoid"],
            },
        }

    @classmethod
    def _load_catalog(cls) -> list[dict[str, Any]]:
        """Attempt to read categories from MySQL; fall back to verified catalog."""
        try:
            connection = get_db_connection()
        except Exception:
            return list(VERIFIED_FIRST_AID_CATALOG)

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM first_aid_guides ORDER BY sort_order ASC, id ASC"
                )
                rows = cursor.fetchall()
            if rows:
                return [cls._row_to_entry(row) for row in rows]
        except Exception:
            return list(VERIFIED_FIRST_AID_CATALOG)
        finally:
            connection.close()

        return list(VERIFIED_FIRST_AID_CATALOG)

    @classmethod
    def list_categories(cls, lang: str = "en", search: str = "") -> list[dict[str, Any]]:
        """Return formatted first-aid categories filtered by optional search query."""
        entries = [cls._format_entry(entry, lang) for entry in cls._load_catalog()]
        q = (search or "").strip().lower()
        if not q:
            return entries

        filtered = []
        for item in entries:
            haystack = " ".join(
                [
                    item["slug"],
                    item["en"]["title"],
                    item["en"]["summary"],
                    item["ne"]["title"],
                    item["ne"]["summary"],
                ]
            ).lower()
            if q in haystack:
                filtered.append(item)
        return filtered

    @classmethod
    def get_by_slug(cls, slug: str, lang: str = "en") -> dict[str, Any] | None:
        """Fetch one first-aid category by slug, localized to `lang`."""
        cleaned = (slug or "").strip().lower()
        for entry in cls._load_catalog():
            if entry["slug"] == cleaned:
                return cls._format_entry(entry, lang)
        return None
