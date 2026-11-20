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

let cachedSchemes: Scheme[] | null = null;

function toLocalizedField(text: string): LocalizedField {
  return { en: text, hi: text, mr: text, ta: text, bn: text };
}

function toLocalizedList(items: string[]): LocalizedList {
  return { en: items, hi: items, mr: items, ta: items, bn: items };
}

function splitToBullets(text: string | null | undefined, fallback: string[]): string[] {
  if (!text || !text.trim()) return fallback;
  const parts = text
    .split(/(?:\.\s+|\n+|;\s+|Step\s+\d+:\s*)/i)
    .map(s => s.trim().replace(/^[•\-*]\s*/, ''))
    .filter(s => s.length > 4);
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

function mapBackendScheme(row: BackendSchemeRow, index: number): Scheme {
  const benefitsPreview =
    row.benefits && row.benefits.length > 220
      ? `${row.benefits.slice(0, 217).trim()}...`
      : row.benefits || 'Government welfare assistance.';

  const eligibilityPreview =
    row.eligibility && row.eligibility.length > 180
      ? `${row.eligibility.slice(0, 177).trim()}...`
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
    const mapped = (data.schemes || []).map(mapBackendScheme);
    cachedSchemes = mapped;
    return mapped;
  } catch (err) {
    console.warn('[Sahayak] Backend /api/eligibility unavailable, falling back to mockSchemes:', err);
    cachedSchemes = mockSchemes;
    return mockSchemes;
  }
}

export function clearCachedSchemes(): void {
  cachedSchemes = null;
}

export function getCachedSchemes(): Scheme[] | null {
  return cachedSchemes;
}

export function filterSchemes(_profile: UserEligibilityProfile): Scheme[] {
  return cachedSchemes ?? mockSchemes;
}

export function getFeaturedScheme(profile: UserEligibilityProfile): Scheme | null {
  const all = filterSchemes(profile);
  return all.find(s => s.isFeatured) ?? all[0] ?? null;
}

export function getOtherSchemes(profile: UserEligibilityProfile): Scheme[] {
  const all = filterSchemes(profile);
  return all.filter(s => !s.isFeatured);
}

/**
 * Submits the citizen's eligibility profile to the Sahayak Cloud Run backend
 * and caches the grounded AlloyDB scheme matches for ResultsScreen.
 */
export async function submitToBackend(profile: UserEligibilityProfile): Promise<Scheme[]> {
  return fetchEligibleSchemes(profile);
}
