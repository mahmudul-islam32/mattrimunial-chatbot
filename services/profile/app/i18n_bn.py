"""Bengali translations for chat biodata prompts and flow messages."""

from __future__ import annotations

SECTIONS_BN: dict[str, str] = {
    "Basic info": "মৌলিক তথ্য",
    "Personal details": "ব্যক্তিগত বিবরণ",
    "Address": "ঠিকানা",
    "Educational qualifications": "শিক্ষাগত যোগ্যতা",
    "Family information": "পারিবারিক তথ্য",
    "Personal information": "ব্যক্তিগত তথ্য",
    "Occupational information": "পেশাগত তথ্য",
    "Marriage related": "বিবাহ সংক্রান্ত",
    "Personal preferences": "ব্যক্তিগত পছন্দ",
    "Expected life partner": "প্রত্যাশিত জীবনসঙ্গী",
    "Pledge": "অঙ্গীকার",
}

BASIC_BN: dict[str, str] = {
    "intro_name": "আমরা আপনাকে কী নামে ডাকব?",
    "intro_age_range": "আপনার বয়স বা বয়সের পরিসর কত?",
    "intro_location": "আপনি বর্তমানে কোন শহর বা জেলায় থাকেন?",
    "intro_about": "কয়েক লাইনে সংক্ষেপে নিজের সম্পর্কে বলুন — আপনার ব্যক্তিত্ব, পরিচয়, বা যা সম্ভাব্য সঙ্গীর জন্য জানা দরকার।",
}

PROMPTS_BN: dict[str, str] = {
    "biodata_type": "আপনার বায়োডাটার ধরন কী? (যেমন: পুরুষের / মহিলার বায়োডাটা)",
    "marital_status": "আপনার বৈবাহিক অবস্থা কী?",
    "birth_year": "আপনার জন্ম সাল (মাস ও বছর)?",
    "height": "আপনার উচ্চতা কত?",
    "complexion": "আপনার গায়ের রং কী?",
    "weight": "আপনার ওজন কত?",
    "blood_group": "আপনার রক্তের গ্রুপ কী?",
    "nationality": "আপনার জাতীয়তা কী?",
    "permanent_address": "আপনার স্থায়ী ঠিকানা কী?",
    "present_address": "আপনার বর্তমান ঠিকানা কী?",
    "grew_up_where": "আপনি কোথায় বড় হয়েছেন?",
    "education_method": "আপনার শিক্ষা পদ্ধতি কী? (যেমন: সাধারণ / মাদ্রাসা)",
    "ssc_year": "এসএসসি / দাখিল / সমমান — পাসের বছর?",
    "ssc_group": "এসএসসি / দাখিল — গ্রুপ?",
    "ssc_result": "এসএসসি / দাখিল — ফলাফল?",
    "hsc_year": "এইচএসসি / আলিম / সমমান — পাসের বছর?",
    "hsc_group": "এইচএসসি / আলিম — গ্রুপ?",
    "hsc_result": "এইচএসসি / আলিম — ফলাফল?",
    "graduation_subject": "স্নাতক — কোন বিষয়ে?",
    "institution_name": "শিক্ষা প্রতিষ্ঠানের নাম?",
    "current_study_year": "বর্তমানে কোন বছরে পড়ছেন (প্রযোজ্য হলে)?",
    "father_alive": "আপনার পিতা জীবিত?",
    "father_profession": "পিতার পেশার বিবরণ?",
    "mother_alive": "আপনার মাতা জীবিত?",
    "mother_profession": "মাতার পেশার বিবরণ?",
    "brothers_count": "আপনার কত ভাই?",
    "brothers_info": "ভাইদের তথ্য (বয়স, শিক্ষা, বৈবাহিক অবস্থা, অবস্থান ইত্যাদি)?",
    "sisters_count": "আপনার কত বোন?",
    "sisters_info": "বোনদের তথ্য?",
    "uncles_profession": "চাচা-মামাদের পেশা?",
    "family_financial_status": "পারিবারিক আর্থিক অবস্থা কী?",
    "family_assets": "পারিবারিক জমি, ব্যবসা বা অন্যান্য সম্পদ?",
    "family_religious_condition": "পারিবারিক ধর্মীয় অবস্থা কেমন?",
    "clothes_outside": "বাড়ির বাইরে সাধারণত কী ধরনের পোশাক পরেন?",
    "niqab_since": "কবে থেকে নিকাব সহ পর্দা করছেন?",
    "religion": "আপনার ধর্ম কী?",
    "pray_five_times": "দিনে পাঁচ ওয়াক্ত নামাজ পড়েন? কবে থেকে?",
    "qaza_per_week": "সাধারণত সপ্তাহে কত ওয়াক্ত কাজা হয়?",
    "mahram_compliance": "মাহরাম / নন-মাহরাম নিয়ম মেনে চলেন?",
    "quran_recitation": "সঠিকভাবে কুরআন তিলাওয়াত করতে পারেন?",
    "fiqh": "কোন ফিকহ অনুসরণ করেন?",
    "media_entertainment": "নাটক, সিনেমা, সিরিয়াল বা গান দেখেন/শুনেন?",
    "mental_physical_diseases": "কোনো মানসিক বা শারীরিক রোগ আছে?",
    "deen_work": "দীনের কোনো বিশেষ কাজে জড়িত?",
    "mazar_beliefs": "মাজার সম্পর্কে আপনার ধারণা বা বিশ্বাস?",
    "islamic_books": "পড়া অন্তত ৩টি ইসলামী বইয়ের নাম লিখুন।",
    "islamic_scholars": "পছন্দের অন্তত ৩ জন আলেমের নাম লিখুন।",
    "hobbies_likes_dreams": "শখ, পছন্দ-অপছন্দ, স্বপ্ন ইত্যাদি লিখুন।",
    "occupation": "আপনার পেশা কী?",
    "profession_description": "পেশার বিবরণ?",
    "monthly_income": "মাসিক আয় কত?",
    "guardians_agree": "অভিভাবকরা আপনার বিবাহে সম্মত?",
    "job_after_marriage": "বিবাহের পর চাকরি করতে ইচ্ছুক?",
    "study_after_marriage": "বিবাহের পর পড়াশোনা চালিয়ে যেতে চান?",
    "marriage_thoughts": "কেন বিবাহ করছেন? বিবাহ নিয়ে আপনার চিন্তা?",
    "partner_age": "জীবনসঙ্গীর পছন্দের বয়স?",
    "partner_complexion": "পছন্দের গায়ের রং?",
    "partner_height": "পছন্দের উচ্চতা?",
    "partner_education": "পছন্দের শিক্ষাগত যোগ্যতা?",
    "partner_district": "পছন্দের জেলা?",
    "partner_marital_status": "পছন্দের বৈবাহিক অবস্থা?",
    "partner_profession": "পছন্দের পেশা?",
    "partner_financial_condition": "পছন্দের আর্থিক অবস্থা?",
    "partner_qualities": "জীবনসঙ্গীতে প্রত্যাশিত গুণ?",
    "parents_know_submission": "অভিভাবকরা কি জানেন আপনি এখানে বায়োডাটা জমা দিচ্ছেন?",
    "testify_truth": "আল্লাহর কসম, দেওয়া সব তথ্য সত্য?",
    "agree_false_info_consequence": "মিথ্যা তথ্য দিলে প্ল্যাটফর্ম দুনিয়া ও আখিরাতে দায়ী নয় — আপনি কি সম্মত?",
}

FLOW_EN: dict[str, str] = {
    "first_chat": (
        "Welcome to Match Assistant. Before we start, please share your email address. "
        "We will link this chat session to that email."
    ),
    "consent": (
        "Do you want to save your biodata in our system for better future matching? "
        "Reply with yes or no.\n\n"
        "- yes: we keep your structured biodata for long-term matching.\n"
        "- no: we only use your answers for this chat session."
    ),
    "welcome_back": (
        "Welcome back! We found your profile for {email}{verified}. "
        "Your saved biodata is loaded — you can update any answer as we go. "
        "Type skip to keep an existing answer unchanged."
    ),
    "verified_suffix": " (verified by our team)",
    "thanks_email": "Thanks! Your email {email} is your profile ID — no registration needed. ",
    "consent_yes_lead": "Great. I will save your biodata for better long-term matching.",
    "consent_no_lead": "Understood. I will not save biodata as a reusable profile. This chat stays linked to your email.",
    "yes_no_required": "Please reply with yes or no so I can continue.",
    "review_biodata": "Let's review your biodata. You can change any answer — type skip to keep the current value.",
    "update_what_prompt": (
        "What would you like to update? Tell me in your own words — for example "
        "height, education, location, religion, or partner preferences."
    ),
    "update_field_menu": (
        "Examples: name · age · location · about you · height · marital status · "
        "education · occupation · family · religion · partner preferences\n\n"
        "Type cancel to go back, or matches to see profiles."
    ),
    "update_field_unclear": (
        "I could not tell which field to update. Please name what you want to change "
        "(for example: my height, education, or religion)."
    ),
    "update_value_prompt": "What should your new answer be for: {label}?",
    "update_applied_header": "Updated successfully:",
    "update_applied_line": "• {label}: {value}",
    "update_applied_footer": (
        "\nType update to change something else, or matches to see profiles."
    ),
    "update_cancelled": "Update cancelled. Type matches or update when you are ready.",
    "basic_required": "Please answer this basic question so we can continue.",
    "biodata_intro": "Thank you for sharing about yourself. Next, we'll ask a few structured biodata questions.",
    "matches_summary": (
        "Here are profiles that may fit what you shared. Use Send request on a card — "
        "our team reviews requests manually and will follow up.\n\n"
        "Type update to revise your biodata, or matches to see suggestions again."
    ),
    "return_choice": (
        "Your biodata is already saved. What would you like to do?\n\n"
        "- Type matches to see suggested profiles\n"
        "- Type update to change specific information (you choose what to update)"
    ),
    "return_choice_unclear": (
        "Please reply with matches to see profiles, or update to change your biodata."
    ),
    "biodata_complete": (
        "Your biodata looks complete. Type matches to see profiles, or update to review your answers."
    ),
    "email_required": "Please share your email address to continue.",
    "email_invalid": "Please enter a valid email address (example: name@example.com).",
    "answer_required": "Please enter an answer.",
    "biodata_type_invalid": "Please mention Male's or Female's biodata (or reply male/female).",
    "count_invalid": "Please enter a number (use 0 if none).",
    "skip_no_value": "Please provide a value — there is nothing saved yet to skip.",
    "current_skip": "\n\n(Current: {current})\nSend a new value to update, or skip to keep it.",
    "section_progress": "{section_prefix}{prompt}",
}

FLOW_BN: dict[str, str] = {
    "first_chat": (
        "ম্যাচ সহকারীতে স্বাগতম। শুরু করার আগে আপনার ইমেইল ঠিকানা দিন। "
        "এই চ্যাট সেশন সেই ইমেইলের সাথে যুক্ত করা হবে।"
    ),
    "consent": (
        "ভবিষ্যতে ভালো ম্যাচের জন্য বায়োডাটা সংরক্ষণ করতে চান? "
        "হ্যাঁ বা না দিয়ে উত্তর দিন।\n\n"
        "- হ্যাঁ: দীর্ঘমেয়াদি ম্যাচের জন্য বায়োডাটা রাখা হবে।\n"
        "- না: শুধু এই চ্যাট সেশনের জন্য উত্তর ব্যবহার হবে।"
    ),
    "welcome_back": (
        "আবার স্বাগতম! {email}{verified} এর জন্য আপনার প্রোফাইল পাওয়া গেছে। "
        "সংরক্ষিত বায়োডাটা লোড হয়েছে — চলাকালীন যেকোনো উত্তর আপডেট করতে পারেন। "
        "আগের উত্তর রাখতে skip লিখুন।"
    ),
    "verified_suffix": " (আমাদের দল যাচাই করেছে)",
    "thanks_email": "ধন্যবাদ! {email} আপনার প্রোফাইল আইডি — নিবন্ধন লাগবে না। ",
    "consent_yes_lead": "চমৎকার। ভালো দীর্ঘমেয়াদি ম্যাচের জন্য বায়োডাটা সংরক্ষণ করব।",
    "consent_no_lead": "বুঝেছি। পুনঃব্যবহারযোগ্য প্রোফাইল হিসেবে সংরক্ষণ করব না। চ্যাট আপনার ইমেইলের সাথে থাকবে।",
    "yes_no_required": "চালিয়ে যেতে হ্যাঁ বা না দিয়ে উত্তর দিন।",
    "review_biodata": "বায়োডাটা পর্যালোচনা করি। যেকোনো উত্তর বদলাতে পারেন — আগেরটি রাখতে skip লিখুন।",
    "update_what_prompt": (
        "কোন তথ্য আপডেট করতে চান? নিজের ভাষায় বলুন — যেমন উচ্চতা, শিক্ষা, "
        "অবস্থান, ধর্ম, বা পছন্দের জীবনসঙ্গী।"
    ),
    "update_field_menu": (
        "উদাহরণ: নাম · বয়স · অবস্থান · নিজের সম্পর্কে · উচ্চতা · বৈবাহিক অবস্থা · "
        "শিক্ষা · পেশা · পরিবার · ধর্ম · পছন্দের জীবনসঙ্গী\n\n"
        "ফিরে যেতে cancel, ম্যাচ দেখতে matches লিখুন।"
    ),
    "update_field_unclear": (
        "কোন তথ্য বদলাতে হবে বুঝতে পারিনি। যা বদলাতে চান সেটি লিখুন "
        "(যেমন: উচ্চতা, শিক্ষা, বা ধর্ম)।"
    ),
    "update_value_prompt": "নতুন উত্তর কী হবে — {label}?",
    "update_applied_header": "সফলভাবে আপডেট হয়েছে:",
    "update_applied_line": "• {label}: {value}",
    "update_applied_footer": (
        "\nআরও বদলাতে update, ম্যাচ দেখতে matches লিখুন।"
    ),
    "update_cancelled": "আপডেট বাতিল। প্রস্তুত হলে matches বা update লিখুন।",
    "basic_required": "চালিয়ে যেতে এই মৌলিক প্রশ্নের উত্তর দিন।",
    "biodata_intro": "নিজের সম্পর্কে শেয়ার করার জন্য ধন্যবাদ। এখন কয়েকটি গঠনমূলক বায়োডাটার প্রশ্ন করব।",
    "matches_summary": (
        "আপনার তথ্য অনুযায়ী উপযুক্ত প্রোফাইল এখানে। কার্ডে Send request ব্যবহার করুন — "
        "আমাদের দল ম্যানুয়ালি পর্যালোচনা করে যোগাযোগ করবে।\n\n"
        "বায়োডাটা বদলাতে update, আবার ম্যাচ দেখতে matches লিখুন।"
    ),
    "return_choice": (
        "আপনার বায়োডাটা ইতিমধ্যে সংরক্ষিত আছে। এখন কী করতে চান?\n\n"
        "- ম্যাচ দেখতে matches লিখুন\n"
        "- নির্দিষ্ট তথ্য বদলাতে update লিখুন (আপনি বলবেন কী বদলাবেন)"
    ),
    "return_choice_unclear": (
        "প্রোফাইল দেখতে matches, বায়োডাটা বদলাতে update লিখে উত্তর দিন।"
    ),
    "biodata_complete": (
        "বায়োডাটা সম্পূর্ণ। ম্যাচ দেখতে matches, সংশোধন করতে update লিখুন।"
    ),
    "email_required": "চালিয়ে যেতে ইমেইল ঠিকানা দিন।",
    "email_invalid": "সঠিক ইমেইল দিন (উদাহরণ: name@example.com)।",
    "answer_required": "একটি উত্তর লিখুন।",
    "biodata_type_invalid": "পুরুষের বা মহিলার বায়োডাটা উল্লেখ করুন (অথবা male/female)।",
    "count_invalid": "একটি সংখ্যা লিখুন (না থাকলে ০)।",
    "skip_no_value": "একটি মান দিন — এখনো সংরক্ষিত কিছু নেই, skip করা যাবে না।",
    "current_skip": "\n\n(বর্তমান: {current})\nনতুন মান দিন, অথবা রাখতে skip লিখুন।",
    "section_progress": "{section_prefix}{prompt}",
}
