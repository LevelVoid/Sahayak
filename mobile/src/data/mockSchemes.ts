import { Language } from '../i18n/translations';

export interface LocalizedField {
  en: string;
  hi: string;
  mr: string;
  ta: string;
  bn: string;
}

export interface LocalizedList {
  en: string[];
  hi: string[];
  mr: string[];
  ta: string[];
  bn: string[];
}

export interface Scheme {
  id: string;
  isFeatured: boolean;
  name: LocalizedField;
  summary: LocalizedField;
  eligibility: LocalizedField;
  documents: LocalizedList;
  nextSteps: LocalizedList;
}

export const mockSchemes: Scheme[] = [
  {
    id: 'pmvvy',
    isFeatured: true,
    name: {
      en: 'PM Vaya Vandana Yojana',
      hi: 'प्रधानमंत्री वय वंदना योजना',
      mr: 'पंतप्रधान वय वंदना योजना',
      ta: 'பிரதமர் வய வந்தனா யோஜனா',
      bn: 'প্রধানমন্ত্রী বয়স বন্দনা যোজনা',
    },
    summary: {
      en: 'Monthly pension of ₹1,000 for senior citizens aged 60 and above.',
      hi: '60 वर्ष और उससे अधिक आयु के वरिष्ठ नागरिकों के लिए ₹1,000 मासिक पेंशन।',
      mr: '60 वर्षे आणि त्यावरील ज्येष्ठ नागरिकांसाठी दर महिना ₹1,000 पेन्शन.',
      ta: '60 வயதும் அதற்கு மேலும் உள்ள மூத்த குடிமக்களுக்கு மாதாந்திர ₹1,000 ஓய்வூதியம்.',
      bn: '৬০ বছর ও তার বেশি বয়সী প্রবীণ নাগরিকদের জন্য মাসিক ₹১,০০০ পেনশন।',
    },
    eligibility: {
      en: 'Age 60+  •  Indian Citizen',
      hi: '60+ आयु  •  भारतीय नागरिक',
      mr: '60+ वय  •  भारतीय नागरिक',
      ta: '60+ வயது  •  இந்திய குடிமகன்',
      bn: '৬০+ বয়স  •  ভারতীয় নাগরিক',
    },
    documents: {
      en: ['Aadhaar Card', 'Age Proof (Birth Certificate / School Certificate)', 'Bank Account Details (Passbook)', 'Passport-size Photo'],
      hi: ['आधार कार्ड', 'आयु प्रमाण (जन्म प्रमाण पत्र / स्कूल सर्टिफिकेट)', 'बैंक खाता विवरण (पासबुक)', 'पासपोर्ट साइज़ फोटो'],
      mr: ['आधार कार्ड', 'वय प्रमाणपत्र (जन्म दाखला / शाळा प्रमाणपत्र)', 'बँक खाते तपशील (पासबुक)', 'पासपोर्ट आकाराचा फोटो'],
      ta: ['ஆதார் அட்டை', 'வயது சான்று (பிறப்புச் சான்றிதழ் / பள்ளி சான்றிதழ்)', 'வங்கி கணக்கு விவரம் (பாஸ்புக்)', 'பாஸ்போர்ட் அளவு புகைப்படம்'],
      bn: ['আধার কার্ড', 'বয়সের প্রমাণ (জন্ম সনদ / স্কুল সার্টিফিকেট)', 'ব্যাংক অ্যাকাউন্ট বিবরণ (পাসবুক)', 'পাসপোর্ট সাইজ ছবি'],
    },
    nextSteps: {
      en: ['1. Visit nearest Post Office or LIC branch', '2. Ask for PM Vaya Vandana Yojana form', '3. Fill form with help of staff', '4. Submit documents', '5. Receive pension every month in bank account'],
      hi: ['1. नजदीकी डाकघर या LIC शाखा जाएं', '2. PM वय वंदना योजना का फॉर्म मांगें', '3. कर्मचारी की मदद से फॉर्म भरें', '4. दस्तावेज़ जमा करें', '5. हर महीने बैंक में पेंशन प्राप्त करें'],
      mr: ['1. जवळच्या पोस्ट ऑफिस किंवा LIC शाखेत जा', '2. PM वय वंदना योजनेचा अर्ज मागा', '3. कर्मचाऱ्याच्या मदतीने अर्ज भरा', '4. कागदपत्रे सादर करा', '5. दरमहा बँक खात्यात पेन्शन मिळवा'],
      ta: ['1. அருகிலுள்ள தபால் அலுவலகம் அல்லது LIC கிளைக்கு செல்லுங்கள்', '2. PM வய வந்தனா யோஜனா படிவத்தை கேளுங்கள்', '3. ஊழியர் உதவியுடன் படிவம் நிரப்பவும்', '4. ஆவணங்களை சமர்ப்பிக்கவும்', '5. ஒவ்வொரு மாதமும் வங்கி கணக்கில் ஓய்வூதியம் பெறுங்கள்'],
      bn: ['1. নিকটতম ডাকঘর বা LIC শাখায় যান', '2. PM বয়স বন্দনা যোজনা ফর্ম চান', '3. কর্মীদের সাহায্যে ফর্ম পূরণ করুন', '4. নথি জমা দিন', '5. প্রতি মাসে ব্যাংক অ্যাকাউন্টে পেনশন পান'],
    },
  },
  {
    id: 'ayushman',
    isFeatured: false,
    name: {
      en: 'Ayushman Bharat – PM Jan Arogya Yojana',
      hi: 'आयुष्मान भारत – PM जन आरोग्य योजना',
      mr: 'आयुष्मान भारत – PM जन आरोग्य योजना',
      ta: 'ஆயுஷ்மான் பாரத் – PM ஜன் ஆரோக்யா யோஜனா',
      bn: 'আয়ুষ্মান ভারত – PM জন আরোগ্য যোজনা',
    },
    summary: {
      en: 'Free health insurance up to ₹5 lakh per year for low-income families at any empanelled hospital.',
      hi: 'किसी भी सूचीबद्ध अस्पताल में कम आय वाले परिवारों के लिए ₹5 लाख तक का मुफ्त स्वास्थ्य बीमा।',
      mr: 'कोणत्याही सूचीबद्ध रुग्णालयात कमी उत्पन्न असलेल्या कुटुंबांसाठी ₹5 लाखापर्यंत मोफत आरोग्य विमा.',
      ta: 'எந்தவொரு பட்டியலிடப்பட்ட மருத்துவமனையிலும் குறைந்த வருமான குடும்பங்களுக்கு ஆண்டுக்கு ₹5 லட்சம் வரை இலவச சுகாதார காப்பீடு.',
      bn: 'যেকোনো তালিকাভুক্ত হাসপাতালে কম আয়ের পরিবারের জন্য বছরে ₹৫ লক্ষ পর্যন্ত বিনামূল্যে স্বাস্থ্য বীমা।',
    },
    eligibility: {
      en: 'Income < ₹2.5 Lakh  •  Any Age',
      hi: 'आय < ₹2.5 लाख  •  किसी भी आयु',
      mr: 'उत्पन्न < ₹2.5 लाख  •  कोणतेही वय',
      ta: 'வருமானம் < ₹2.5 லட்சம்  •  எந்த வயதும்',
      bn: 'আয় < ₹২.৫ লক্ষ  •  যেকোনো বয়স',
    },
    documents: {
      en: ['Aadhaar Card', 'Ration Card', 'Income Certificate', 'Passport-size Photo'],
      hi: ['आधार कार्ड', 'राशन कार्ड', 'आय प्रमाण पत्र', 'पासपोर्ट साइज़ फोटो'],
      mr: ['आधार कार्ड', 'रेशन कार्ड', 'उत्पन्नाचा दाखला', 'पासपोर्ट आकाराचा फोटो'],
      ta: ['ஆதார் அட்டை', 'ரேஷன் அட்டை', 'வருமானச் சான்றிதழ்', 'பாஸ்போர்ட் அளவு புகைப்படம்'],
      bn: ['আধার কার্ড', 'রেশন কার্ড', 'আয়ের সনদ', 'পাসপোর্ট সাইজ ছবি'],
    },
    nextSteps: {
      en: ['1. Check eligibility at pmjay.gov.in or call 14555', '2. Visit nearest empanelled government hospital', '3. Show Aadhaar card at hospital reception', '4. All treatment is completely free of cost'],
      hi: ['1. pmjay.gov.in पर पात्रता जांचें या 14555 पर कॉल करें', '2. नजदीकी सूचीबद्ध सरकारी अस्पताल जाएं', '3. अस्पताल रिसेप्शन पर आधार कार्ड दिखाएं', '4. सभी इलाज बिल्कुल मुफ्त है'],
      mr: ['1. pmjay.gov.in वर पात्रता तपासा किंवा 14555 वर कॉल करा', '2. जवळच्या सूचीबद्ध सरकारी रुग्णालयात जा', '3. रुग्णालयाच्या रिसेप्शनला आधार कार्ड दाखवा', '4. सर्व उपचार पूर्णपणे मोफत आहे'],
      ta: ['1. pmjay.gov.in-ல் தகுதியை சரிபார்க்கவும் அல்லது 14555 என்ற எண்ணில் அழைக்கவும்', '2. அருகிலுள்ள பட்டியலிடப்பட்ட அரசு மருத்துவமனைக்கு செல்லுங்கள்', '3. மருத்துவமனை வரவேற்பில் ஆதார் அட்டை காட்டுங்கள்', '4. அனைத்து சிகிச்சையும் முற்றிலும் இலவசம்'],
      bn: ['1. pmjay.gov.in-এ যোগ্যতা পরীক্ষা করুন বা 14555 নম্বরে কল করুন', '2. নিকটতম তালিকাভুক্ত সরকারি হাসপাতালে যান', '3. হাসপাতালের রিসেপশনে আধার কার্ড দেখান', '4. সমস্ত চিকিৎসা সম্পূর্ণ বিনামূল্যে'],
    },
  },
];

export function getLocalizedField(field: LocalizedField, lang: Language): string {
  return field[lang] ?? field.en;
}

export function getLocalizedList(field: LocalizedList, lang: Language): string[] {
  return field[lang] ?? field.en;
}
