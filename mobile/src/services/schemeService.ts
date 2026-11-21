import { API_BASE_URL } from '../config';
import { UserEligibilityProfile } from '../context/QuestionnaireContext';
import { LocalizedField, LocalizedList, mockSchemes, Scheme } from '../data/mockSchemes';
import { Language, translations } from '../i18n/translations';

interface BackendSchemeRow {
  slug: string;
  scheme_name: string;
  level: string;
  state: string | null;
  benefits: string;
  eligibility: string;
  application: string | null;
  documents: string | null;
  similarity?: number;
}

interface EligibilityApiResponse {
  status: 'matched' | 'no_match';
  count: number;
  schemes: BackendSchemeRow[];
  sms_status?: string;
}

let cachedKey: string | null = null;
let cachedSchemes: Scheme[] | null = null;

export function getProfileKey(profile: UserEligibilityProfile): string {
  return JSON.stringify([
    profile.language,
    profile.gender,
    profile.ageGroup,
    profile.state,
    profile.occupation,
    profile.incomeBracket,
    profile.benefitType,
  ]);
}

function toLocalizedField(text: string): LocalizedField {
  return { en: text, hi: text, mr: text, ta: text, bn: text };
}

function toLocalizedList(items: string[]): LocalizedList {
  return { en: items, hi: items, mr: items, ta: items, bn: items };
}

function splitToBullets(text: string | null | undefined, fallback: string[]): string[] {
  if (!text || !text.trim()) return fallback;
  const parts = text
    .split(/(?:\.\s+|\n+|;\s+|।\s+|Step\s+\d+:\s*)/i)
    .map(s => s.trim().replace(/^[•\-*]\s*/, ''))
    .filter(s => s.length > 3);
  return parts.length > 0 ? parts.slice(0, 5) : fallback;
}

function normalizeToEnglish(step: number, value: string, lang: Language): string {
  if (!value) return '';
  if (lang === 'en') return value;
  const localizedOpts = translations[lang]?.questions[step]?.options ?? [];
  const englishOpts = translations.en.questions[step]?.options ?? [];
  const idx = localizedOpts.indexOf(value);
  return idx >= 0 && englishOpts[idx] ? englishOpts[idx] : value;
}

function parseGender(enGender: string): string | null {
  const lower = enGender.toLowerCase();
  if (lower.includes('female')) return 'female';
  if (lower.includes('male')) return 'male';
  if (lower.includes('other')) return 'transgender';
  return null;
}

function parseAge(enAgeGroup: string): number | null {
  if (enAgeGroup.includes('Below 50')) return 35;
  if (enAgeGroup.includes('50')) return 55;
  if (enAgeGroup.includes('60')) return 62;
  if (enAgeGroup.includes('65')) return 67;
  if (enAgeGroup.includes('70')) return 74;
  if (enAgeGroup.includes('80')) return 82;
  return null;
}

function parseIncome(enIncome: string): { annual_income: number | null; is_bpl: boolean } {
  if (enIncome.includes('Below')) return { annual_income: 80000, is_bpl: true };
  if (enIncome.includes('2,50,000') && enIncome.includes('1,00,000')) {
    return { annual_income: 200000, is_bpl: false };
  }
  if (enIncome.includes('5,00,000') && enIncome.includes('2,50,000')) {
    return { annual_income: 400000, is_bpl: false };
  }
  if (enIncome.includes('Above')) return { annual_income: 600000, is_bpl: false };
  return { annual_income: null, is_bpl: false };
}

function buildSampleFallbackScheme(): Scheme {
  const base = mockSchemes[0];
  return {
    ...base,
    id: 'sample-demo-scheme',
    isFeatured: true,
    name: {
      en: `[Sample Scheme] ${base.name.en}`,
      hi: `[नमूना योजना] ${base.name.hi}`,
      mr: `[नमुना योजना] ${base.name.mr}`,
      ta: `[மாதிரி திட்டம்] ${base.name.ta}`,
      bn: `[নমুনা প্রকল্প] ${base.name.bn}`,
    },
    eligibility: {
      en: 'No exact scheme matched your profile in the current database yet. Showing a sample scheme — please visit your nearest CSC / Gram Panchayat.',
      hi: 'वर्तमान डेटाबेस में आपकी प्रोफ़ाइल से सटीक योजना नहीं मिली। यह एक नमूना योजना है — कृपया नजदीकी CSC या ग्राम पंचायत से संपर्क करें।',
      mr: 'सध्याच्या डेटाबेसमध्ये तुमच्या प्रोफाइलसाठी नेमकी योजना सापडली नाही. ही नमुना योजना आहे — कृपया जवळच्या CSC किंवा ग्रामपंचायतीशी संपर्क साधा.',
      ta: 'தற்போதைய தரவுத்தளத்தில் உங்கள் விவரத்திற்கு சரியான திட்டம் கிடைக்கவில்லை. இது மாதிரி திட்டம் — அருகிலுள்ள CSC / கிராம பஞ்சாயத்தை அணுகவும்.',
      bn: 'বর্তমান ডেটাবেসে আপনার প্রোফাইলের সাথে সরাসরি মিল পাওয়া যায়নি। এটি একটি নমুনা প্রকল্প — অনুগ্রহ করে নিকটবর্তী CSC বা গ্রাম পঞ্চায়েতে যোগাযোগ করুন।',
    },
  };
}

function mapBackendScheme(row: BackendSchemeRow, index: number): Scheme {
  const benefitsPreview =
    row.benefits && row.benefits.length > 260
      ? `${row.benefits.slice(0, 257).trim()}...`
      : row.benefits || 'Government welfare assistance.';

  const eligibilityPreview =
    row.eligibility && row.eligibility.length > 220
      ? `${row.eligibility.slice(0, 217).trim()}...`
      : row.eligibility || `${row.level} Scheme${row.state ? ` • ${row.state}` : ''}`;

  return {
    id: row.slug,
    isFeatured: index === 0,
    name: toLocalizedField(row.scheme_name),
    summary: toLocalizedField(benefitsPreview),
    eligibility: toLocalizedField(eligibilityPreview),
    documents: toLocalizedList(
      splitToBullets(row.documents, ['Aadhaar Card', 'Bank Passbook', 'Identity / Residence Proof']),
    ),
    nextSteps: toLocalizedList(
      splitToBullets(row.application, ['Visit your nearest CSC (Common Service Center) or Gram Panchayat office']),
    ),
  };
}

export async function fetchEligibleSchemes(profile: UserEligibilityProfile): Promise<Scheme[]> {
  const key = getProfileKey(profile);
  const enGender = normalizeToEnglish(1, profile.gender, profile.language);
  const enAge = normalizeToEnglish(2, profile.ageGroup, profile.language);
  const enState = normalizeToEnglish(3, profile.state, profile.language);
  const enOccupation = normalizeToEnglish(4, profile.occupation, profile.language);
  const enIncome = normalizeToEnglish(5, profile.incomeBracket, profile.language);
  const enBenefit = normalizeToEnglish(6, profile.benefitType, profile.language);

  const { annual_income, is_bpl } = parseIncome(enIncome);
  const state = !enState || enState.includes('Other State') ? 'Central' : enState;
  const needParts = [enOccupation, enBenefit].filter(p => p && !p.includes('Show All'));
  const need_summary =
    needParts.length > 0 ? needParts.join(' - ') : 'government welfare financial assistance';

  try {
    const response = await fetch(`${API_BASE_URL}/api/eligibility`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        state,
        age: parseAge(enAge),
        annual_income,
        gender: parseGender(enGender),
        is_bpl,
        need_summary,
        language: profile.language,
        phone_number: profile.phoneNumber || null,
        send_sms: Boolean(profile.phoneNumber),
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const data: EligibilityApiResponse = await response.json();
    const mapped =
      data.status === 'matched' && data.schemes && data.schemes.length > 0
        ? data.schemes.map(mapBackendScheme)
        : [buildSampleFallbackScheme()];

    cachedKey = key;
    cachedSchemes = mapped;
    return mapped;
  } catch (err) {
    console.warn('[Sahayak] Backend /api/eligibility unavailable, showing sample scheme:', err);
    const fallback = [buildSampleFallbackScheme()];
    cachedKey = key;
    cachedSchemes = fallback;
    return fallback;
  }
}

export function clearCachedSchemes(): void {
  cachedKey = null;
  cachedSchemes = null;
}

export function getCachedSchemesForProfile(profile: UserEligibilityProfile): Scheme[] | null {
  if (cachedSchemes !== null && cachedKey === getProfileKey(profile)) {
    return cachedSchemes;
  }
  return null;
}

export async function submitToBackend(profile: UserEligibilityProfile): Promise<Scheme[]> {
  clearCachedSchemes();
  return fetchEligibleSchemes(profile);
}
