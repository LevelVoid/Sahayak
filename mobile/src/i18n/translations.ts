export type Language = 'en' | 'hi' | 'mr' | 'ta' | 'bn';

export interface QuestionTranslation {
  title: string;
  options: string[];
}

export interface Translations {
  appName: string;
  languagePrompt: string;
  appTagline: string;
  reset: string;
  resetConfirmTitle: string;
  resetConfirmYes: string;
  resetConfirmNo: string;
  back: string;
  stepLabel: string;
  ofLabel: string;
  listenAgain: string;
  muteVoice: string;
  unmuteVoice: string;
  readAloud: string;
  scrollHint: string;
  questions: {
    [step: number]: QuestionTranslation;
  };
  phone: {
    title: string;
    subtitle: string;
    placeholder: string;
    button: string;
    skip: string;
    invalid: string;
  };
  results: {
    title: string;
    bestMatch: string;
    apply: string;
    smsSent: string;
    reset: string;
    documents: string;
    nextSteps: string;
    seeDetails: string;
    hideDetails: string;
  };
}

const ALL_STATES_EN = [
  'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar',
  'Chhattisgarh', 'Goa', 'Gujarat', 'Haryana',
  'Himachal Pradesh', 'Jharkhand', 'Karnataka', 'Kerala',
  'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya',
  'Mizoram', 'Nagaland', 'Odisha', 'Punjab',
  'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana',
  'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
  'Delhi', 'Other State / UT',
];

const ALL_STATES_HI = [
  'आंध्र प्रदेश', 'अरुणाचल प्रदेश', 'असम', 'बिहार',
  'छत्तीसगढ़', 'गोवा', 'गुजरात', 'हरियाणा',
  'हिमाचल प्रदेश', 'झारखंड', 'कर्नाटक', 'केरल',
  'मध्य प्रदेश', 'महाराष्ट्र', 'मणिपुर', 'मेघालय',
  'मिज़ोरम', 'नागालैंड', 'ओडिशा', 'पंजाब',
  'राजस्थान', 'सिक्किम', 'तमिल नाडु', 'तेलंगाना',
  'त्रिपुरा', 'उत्तर प्रदेश', 'उत्तराखंड', 'पश्चिम बंगाल',
  'दिल्ली', 'अन्य राज्य / केंद्र शासित',
];

const ALL_STATES_MR = [
  'आंध्र प्रदेश', 'अरुणाचल प्रदेश', 'आसाम', 'बिहार',
  'छत्तीसगड', 'गोवा', 'गुजरात', 'हरयाणा',
  'हिमाचल प्रदेश', 'झारखंड', 'कर्नाटक', 'केरळ',
  'मध्य प्रदेश', 'महाराष्ट्र', 'मणिपूर', 'मेघालय',
  'मिझोरम', 'नागालँड', 'ओडिशा', 'पंजाब',
  'राजस्थान', 'सिक्कीम', 'तमिळनाडू', 'तेलंगणा',
  'त्रिपुरा', 'उत्तर प्रदेश', 'उत्तराखंड', 'पश्चिम बंगाल',
  'दिल्ली', 'इतर राज्य / केंद्रशासित',
];

const ALL_STATES_TA = [
  'ஆந்திர பிரதேசம்', 'அருணாச்சல பிரதேசம்', 'அசாம்', 'பீகார்',
  'சத்தீஸ்கர்', 'கோவா', 'குஜராத்', 'ஹரியானா',
  'இமாச்சல பிரதேசம்', 'ஜார்கண்ட்', 'கர்நாடகா', 'கேரளா',
  'மத்திய பிரதேசம்', 'மகாராஷ்டிரா', 'மணிப்பூர்', 'மேகாலயா',
  'மிசோரம்', 'நாகாலாந்து', 'ஒடிஷா', 'பஞ்சாப்',
  'ராஜஸ்தான்', 'சிக்கிம்', 'தமிழ்நாடு', 'தெலங்கானா',
  'திரிபுரா', 'உத்தர பிரதேசம்', 'உத்தரகண்ட்', 'மேற்கு வங்காளம்',
  'டெல்லி', 'மற்ற மாநிலம் / யூடி',
];

const ALL_STATES_BN = [
  'অন্ধ্র প্রদেশ', 'অরুণাচল প্রদেশ', 'অসম', 'বিহার',
  'ছত্তিসগড়', 'গোয়া', 'গুজরাট', 'হরিয়ানা',
  'হিমাচল প্রদেশ', 'ঝাড়খন্ড', 'কর্ণাটক', 'কেরল',
  'মধ্যপ্রদেশ', 'মহারাষ্ট্র', 'মণিপুর', 'মেঘালয়',
  'মিজোরাম', 'নাগাল্যান্ড', 'ওড়িশা', 'পাঞ্জাব',
  'রাজস্থান', 'সিকিম', 'তামিলনাড়ু', 'তেলেঙ্গানা',
  'ত্রিপুরা', 'উত্তর প্রদেশ', 'উত্তরাখণ্ড', 'পশ্চিমবঙ্গ',
  'দিল্লি', 'অন্য রাজ্য / কেন্দ্রশাসিত',
];

const en: Translations = {
  appName: 'Sahayak',
  languagePrompt: 'Choose Your Language',
  appTagline: 'Government Scheme Finder',
  reset: 'Start Over',
  resetConfirmTitle: 'Are you sure you want to start over?',
  resetConfirmYes: 'Yes, Start Over',
  resetConfirmNo: 'No, Go Back',
  back: '← Back',
  stepLabel: 'Step',
  ofLabel: 'of',
  listenAgain: '🔊 Listen Again',
  muteVoice: '🔇 Mute',
  unmuteVoice: '🔊 Unmute',
  readAloud: '🔊 Read Aloud',
  scrollHint: '↓ Scroll down for more options',
  questions: {
    1: {
      title: 'What is your gender?',
      options: ['Female', 'Male', 'Other'],
    },
    2: {
      title: 'What is your age group?',
      options: ['Below 50', '50 – 59 Years', '60 – 64 Years', '65 – 69 Years', '70 – 79 Years', '80+ Years'],
    },
    3: {
      title: 'Which state do you live in?',
      options: ALL_STATES_EN,
    },
    4: {
      title: 'What is your occupation?',
      options: ['Senior / Retired', 'Farmer', 'Daily Wage / Labour', 'Homemaker', 'Self-Employed', 'Unemployed / Other'],
    },
    5: {
      title: 'What is your annual income?',
      options: ['Below ₹1,00,000', '₹1,00,000 – ₹2,50,000', '₹2,50,000 – ₹5,00,000', 'Above ₹5,00,000', 'Not Sure'],
    },
    6: {
      title: 'What kind of help do you need?',
      options: ['Pension (Old Age / Widow)', 'Health & Medical Support', 'Housing & Food', 'Farming & Financial Aid', 'Show All Schemes'],
    },
  },
  phone: {
    title: 'Enter Your Mobile Number',
    subtitle: 'We will send you scheme information by SMS (optional)',
    placeholder: '10-digit mobile number',
    button: 'See My Schemes',
    skip: 'Skip For Now',
    invalid: 'Please enter a valid 10-digit number',
  },
  results: {
    title: 'Schemes For You',
    bestMatch: '⭐  Best Recommended',
    apply: 'Apply — Send SMS',
    smsSent: '✓  SMS Sent to your mobile!',
    reset: '↺  Start New Check',
    documents: 'Documents Needed',
    nextSteps: 'How to Apply',
    seeDetails: 'See Details  ▼',
    hideDetails: 'Hide Details  ▲',
  },
};

const hi: Translations = {
  appName: 'सहायक',
  languagePrompt: 'अपनी भाषा चुनें',
  appTagline: 'सरकारी योजना खोजक',
  reset: 'शुरू करें',
  resetConfirmTitle: 'क्या आप वाकई शुरू से शुरू करना चाहते हैं?',
  resetConfirmYes: 'हाँ, शुरू करें',
  resetConfirmNo: 'नहीं, वापस जाएं',
  back: '← वापस',
  stepLabel: 'चरण',
  ofLabel: 'में से',
  listenAgain: '🔊 फिर सुनें',
  muteVoice: '🔇 बंद',
  unmuteVoice: '🔊 चालू',
  readAloud: '🔊 जोर से पढ़ें',
  scrollHint: '↓ और विकल्पों के लिए नीचे स्क्रॉल करें',
  questions: {
    1: {
      title: 'आपका लिंग क्या है?',
      options: ['महिला', 'पुरुष', 'अन्य'],
    },
    2: {
      title: 'आपकी आयु क्या है?',
      options: ['50 से कम', '50 – 59 वर्ष', '60 – 64 वर्ष', '65 – 69 वर्ष', '70 – 79 वर्ष', '80+ वर्ष'],
    },
    3: {
      title: 'आप किस राज्य में रहते हैं?',
      options: ALL_STATES_HI,
    },
    4: {
      title: 'आपका व्यवसाय क्या है?',
      options: ['वरिष्ठ / सेवानिवृत्त', 'किसान', 'दैनिक मजदूर', 'गृहिणी', 'स्व-रोजगार', 'बेरोजगार / अन्य'],
    },
    5: {
      title: 'आपकी वार्षिक आय क्या है?',
      options: ['₹1,00,000 से कम', '₹1,00,000 – ₹2,50,000', '₹2,50,000 – ₹5,00,000', '₹5,00,000 से अधिक', 'पता नहीं'],
    },
    6: {
      title: 'आपको किस सहायता की जरूरत है?',
      options: ['पेंशन (वृद्धावस्था / विधवा)', 'स्वास्थ्य सहायता', 'आवास और राशन', 'कृषि सहायता', 'सभी योजनाएं दिखाएं'],
    },
  },
  phone: {
    title: 'अपना मोबाइल नंबर दर्ज करें',
    subtitle: 'हम आपको SMS द्वारा योजना की जानकारी भेजेंगे (वैकल्पिक)',
    placeholder: '10 अंकों का मोबाइल नंबर',
    button: 'मेरी योजनाएं देखें',
    skip: 'अभी छोड़ें',
    invalid: 'कृपया सही 10 अंकों का नंबर दर्ज करें',
  },
  results: {
    title: 'आपके लिए योजनाएं',
    bestMatch: '⭐  सबसे अच्छी सिफारिश',
    apply: 'आवेदन करें — SMS भेजें',
    smsSent: '✓  SMS आपके मोबाइल पर भेज दिया गया!',
    reset: '↺  नई जांच शुरू करें',
    documents: 'आवश्यक दस्तावेज़',
    nextSteps: 'आवेदन कैसे करें',
    seeDetails: 'विवरण देखें  ▼',
    hideDetails: 'विवरण छुपाएं  ▲',
  },
};

const mr: Translations = {
  appName: 'सहायक',
  languagePrompt: 'तुमची भाषा निवडा',
  appTagline: 'सरकारी योजना शोधक',
  reset: 'सुरू करा',
  resetConfirmTitle: 'तुम्हाला खात्री आहे की सुरुवातीपासून सुरू करायचे आहे?',
  resetConfirmYes: 'होय, सुरू करा',
  resetConfirmNo: 'नाही, मागे जा',
  back: '← मागे',
  stepLabel: 'पाऊल',
  ofLabel: 'पैकी',
  listenAgain: '🔊 पुन्हा ऐका',
  muteVoice: '🔇 बंद',
  unmuteVoice: '🔊 चालू',
  readAloud: '🔊 मोठ्याने वाचा',
  scrollHint: '↓ अधिक पर्यायांसाठी खाली स्क्रॉल करा',
  questions: {
    1: {
      title: 'तुमचे लिंग काय आहे?',
      options: ['स्त्री', 'पुरुष', 'इतर'],
    },
    2: {
      title: 'तुमचा वयोगट काय आहे?',
      options: ['50 पेक्षा कमी', '50 – 59 वर्षे', '60 – 64 वर्षे', '65 – 69 वर्षे', '70 – 79 वर्षे', '80+ वर्षे'],
    },
    3: {
      title: 'तुम्ही कोणत्या राज्यात राहता?',
      options: ALL_STATES_MR,
    },
    4: {
      title: 'तुमचा व्यवसाय काय आहे?',
      options: ['वरिष्ठ / निवृत्त', 'शेतकरी', 'रोजंदारी मजूर', 'गृहिणी', 'स्व-रोजगार', 'बेरोजगार / इतर'],
    },
    5: {
      title: 'तुमचे वार्षिक उत्पन्न किती आहे?',
      options: ['₹1,00,000 पेक्षा कमी', '₹1,00,000 – ₹2,50,000', '₹2,50,000 – ₹5,00,000', '₹5,00,000 पेक्षा जास्त', 'माहित नाही'],
    },
    6: {
      title: 'तुम्हाला कोणत्या मदतीची गरज आहे?',
      options: ['पेन्शन (वृद्धापकाळ / विधवा)', 'आरोग्य सहाय्य', 'घर आणि अन्न', 'शेती सहाय्य', 'सर्व योजना दाखवा'],
    },
  },
  phone: {
    title: 'तुमचा मोबाईल नंबर टाका',
    subtitle: 'आम्ही तुम्हाला SMS द्वारे योजनेची माहिती पाठवू (पर्यायी)',
    placeholder: '10 अंकी मोबाईल नंबर',
    button: 'माझ्या योजना पहा',
    skip: 'आत्ता सोडा',
    invalid: 'कृपया योग्य 10 अंकी नंबर टाका',
  },
  results: {
    title: 'तुमच्यासाठी योजना',
    bestMatch: '⭐  सर्वोत्तम शिफारस',
    apply: 'अर्ज करा — SMS पाठवा',
    smsSent: '✓  SMS तुमच्या मोबाईलवर पाठवला!',
    reset: '↺  नवीन तपासणी सुरू करा',
    documents: 'आवश्यक कागदपत्रे',
    nextSteps: 'अर्ज कसा करावा',
    seeDetails: 'तपशील पहा  ▼',
    hideDetails: 'तपशील लपवा  ▲',
  },
};

const ta: Translations = {
  appName: 'சகாயக்',
  languagePrompt: 'உங்கள் மொழியை தேர்வு செய்யுங்கள்',
  appTagline: 'அரசு திட்டம் கண்டறியும் கருவி',
  reset: 'ஆரம்பிக்க',
  resetConfirmTitle: 'நீங்கள் நிச்சயமாக ஆரம்பத்தில் இருந்து தொடங்க விரும்புகிறீர்களா?',
  resetConfirmYes: 'ஆம், ஆரம்பிக்க',
  resetConfirmNo: 'இல்லை, திரும்பு',
  back: '← பின்னால்',
  stepLabel: 'படி',
  ofLabel: 'இல்',
  listenAgain: '🔊 மீண்டும் கேளுங்கள்',
  muteVoice: '🔇 நிறுத்து',
  unmuteVoice: '🔊 இயக்கு',
  readAloud: '🔊 சத்தமாக படியுங்கள்',
  scrollHint: '↓ மேலும் விருப்பங்களுக்கு கீழே உருட்டவும்',
  questions: {
    1: {
      title: 'உங்கள் பாலினம் என்ன?',
      options: ['பெண்', 'ஆண்', 'மற்றவை'],
    },
    2: {
      title: 'உங்கள் வயது வரம்பு என்ன?',
      options: ['50 வயதிற்கு கீழ்', '50 – 59 வயது', '60 – 64 வயது', '65 – 69 வயது', '70 – 79 வயது', '80+ வயது'],
    },
    3: {
      title: 'நீங்கள் எந்த மாநிலத்தில் வசிக்கிறீர்கள்?',
      options: ALL_STATES_TA,
    },
    4: {
      title: 'உங்கள் தொழில் என்ன?',
      options: ['மூத்த குடிமகன் / ஓய்வுபெற்றவர்', 'விவசாயி', 'தினக்கூலி', 'இல்லத்தரசி', 'சுயதொழில்', 'வேலையற்றவர் / மற்றவை'],
    },
    5: {
      title: 'உங்கள் ஆண்டு வருமானம் என்ன?',
      options: ['₹1,00,000-க்கு கீழ்', '₹1,00,000 – ₹2,50,000', '₹2,50,000 – ₹5,00,000', '₹5,00,000-க்கு மேல்', 'தெரியவில்லை'],
    },
    6: {
      title: 'உங்களுக்கு என்ன உதவி தேவை?',
      options: ['ஓய்வூதியம் (வயோதிகம் / விதவை)', 'சுகாதார உதவி', 'வீடு மற்றும் உணவு', 'விவசாய உதவி', 'அனைத்து திட்டங்களும்'],
    },
  },
  phone: {
    title: 'உங்கள் மொபைல் எண்ணை உள்ளிடவும்',
    subtitle: 'SMS மூலம் திட்ட தகவல்களை அனுப்புவோம் (விருப்பத்தேர்வு)',
    placeholder: '10 இலக்க மொபைல் எண்',
    button: 'என் திட்டங்களை காண்க',
    skip: 'இப்போது தவிர்க்க',
    invalid: 'சரியான 10 இலக்க எண்ணை உள்ளிடவும்',
  },
  results: {
    title: 'உங்களுக்கான திட்டங்கள்',
    bestMatch: '⭐  சிறந்த பரிந்துரை',
    apply: 'விண்ணப்பிக்கவும் — SMS அனுப்பு',
    smsSent: '✓  SMS உங்கள் மொபைலுக்கு அனுப்பப்பட்டது!',
    reset: '↺  புதிய சோதனை தொடங்கு',
    documents: 'தேவையான ஆவணங்கள்',
    nextSteps: 'விண்ணப்பிக்கும் முறை',
    seeDetails: 'விவரங்கள் காண்க  ▼',
    hideDetails: 'விவரங்களை மறை  ▲',
  },
};

const bn: Translations = {
  appName: 'সহায়ক',
  languagePrompt: 'আপনার ভাষা বেছে নিন',
  appTagline: 'সরকারি প্রকল্প খোঁজক',
  reset: 'শুরু করুন',
  resetConfirmTitle: 'আপনি কি নিশ্চিত যে আবার শুরু করতে চান?',
  resetConfirmYes: 'হ্যাঁ, আবার শুরু করুন',
  resetConfirmNo: 'না, ফিরে যান',
  back: '← পিছনে',
  stepLabel: 'ধাপ',
  ofLabel: 'এর মধ্যে',
  listenAgain: '🔊 আবার শুনুন',
  muteVoice: '🔇 বন্ধ',
  unmuteVoice: '🔊 চালু',
  readAloud: '🔊 জোরে পড়ুন',
  scrollHint: '↓ আরও বিকল্পের জন্য নীচে স্ক্রল করুন',
  questions: {
    1: {
      title: 'আপনার লিঙ্গ কী?',
      options: ['মহিলা', 'পুরুষ', 'অন্যান্য'],
    },
    2: {
      title: 'আপনার বয়সের গোষ্ঠী কী?',
      options: ['৫০ এর নীচে', '৫০ – ৫৯ বছর', '৬০ – ৬৪ বছর', '৬৫ – ৬৯ বছর', '৭০ – ৭৯ বছর', '৮০+ বছর'],
    },
    3: {
      title: 'আপনি কোন রাজ্যে থাকেন?',
      options: ALL_STATES_BN,
    },
    4: {
      title: 'আপনার পেশা কী?',
      options: ['প্রবীণ / অবসরপ্রাপ্ত', 'কৃষক', 'দৈনিক মজুর', 'গৃহিণী', 'স্ব-নিযুক্ত', 'বেকার / অন্যান্য'],
    },
    5: {
      title: 'আপনার বার্ষিক আয় কত?',
      options: ['₹১,০০,০০০ এর নীচে', '₹১,০০,০০০ – ₹২,৫০,০০০', '₹২,৫০,০০০ – ₹৫,০০,০০০', '₹৫,০০,০০০ এর উপরে', 'জানি না'],
    },
    6: {
      title: 'আপনার কী ধরনের সাহায্য দরকার?',
      options: ['পেনশন (বৃদ্ধ / বিধবা)', 'স্বাস্থ্য সহায়তা', 'বাসস্থান ও খাদ্য', 'কৃষি সহায়তা', 'সমস্ত প্রকল্প দেখুন'],
    },
  },
  phone: {
    title: 'আপনার মোবাইল নম্বর দিন',
    subtitle: 'আমরা আপনাকে SMS-এ প্রকল্পের তথ্য পাঠাব (ঐচ্ছিক)',
    placeholder: '১০ সংখ্যার মোবাইল নম্বর',
    button: 'আমার প্রকল্প দেখুন',
    skip: 'এখন বাদ দিন',
    invalid: 'অনুগ্রহ করে সঠিক ১০ সংখ্যার নম্বর দিন',
  },
  results: {
    title: 'আপনার জন্য প্রকল্প',
    bestMatch: '⭐  সেরা সুপারিশ',
    apply: 'আবেদন করুন — SMS পাঠান',
    smsSent: '✓  SMS আপনার মোবাইলে পাঠানো হয়েছে!',
    reset: '↺  নতুন পরীক্ষা শুরু করুন',
    documents: 'প্রয়োজনীয় নথি',
    nextSteps: 'কীভাবে আবেদন করবেন',
    seeDetails: 'বিস্তারিত দেখুন  ▼',
    hideDetails: 'বিস্তারিত লুকান  ▲',
  },
};

export const translations: Record<Language, Translations> = { en, hi, mr, ta, bn };
