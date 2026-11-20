import { mockSchemes, Scheme } from '../data/mockSchemes';
import { UserEligibilityProfile } from '../context/QuestionnaireContext';

/**
 * Returns all schemes — currently returns both dummy schemes.
 * Ready for future filtering logic against profile answers.
 */
export function filterSchemes(_profile: UserEligibilityProfile): Scheme[] {
  return mockSchemes;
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
 * Stub for future backend/Firebase/RAG submission.
 * Logs the full profile locally — swap the body for a real API call later.
 */
export async function submitToBackend(profile: UserEligibilityProfile): Promise<void> {
  console.log('[Sahayak] Profile ready for backend:', JSON.stringify(profile, null, 2));
  return Promise.resolve();
}
