import React, { createContext, useContext, useState, ReactNode } from 'react';
import { Language } from '../i18n/translations';

export interface UserEligibilityProfile {
  language: Language;
  gender: string;
  ageGroup: string;
  state: string;
  occupation: string;
  incomeBracket: string;
  benefitType: string;
  phoneNumber: string;
}

interface QuestionnaireContextType {
  profile: UserEligibilityProfile;
  setLanguage: (lang: Language) => void;
  setAnswer: (key: keyof Omit<UserEligibilityProfile, 'language' | 'phoneNumber'>, value: string) => void;
  setPhone: (phone: string) => void;
  reset: () => void;
}

const defaultProfile: UserEligibilityProfile = {
  language: 'en',
  gender: '',
  ageGroup: '',
  state: '',
  occupation: '',
  incomeBracket: '',
  benefitType: '',
  phoneNumber: '',
};

const QuestionnaireContext = createContext<QuestionnaireContextType | null>(null);

export function QuestionnaireProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState<UserEligibilityProfile>(defaultProfile);

  const setLanguage = (lang: Language) => {
    setProfile(prev => ({ ...prev, language: lang }));
  };

  const setAnswer = (key: keyof Omit<UserEligibilityProfile, 'language' | 'phoneNumber'>, value: string) => {
    setProfile(prev => ({ ...prev, [key]: value }));
  };

  const setPhone = (phone: string) => {
    setProfile(prev => ({ ...prev, phoneNumber: phone }));
  };

  const reset = () => {
    setProfile(defaultProfile);
  };

  return (
    <QuestionnaireContext.Provider value={{ profile, setLanguage, setAnswer, setPhone, reset }}>
      {children}
    </QuestionnaireContext.Provider>
  );
}

export function useQuestionnaire(): QuestionnaireContextType {
  const ctx = useContext(QuestionnaireContext);
  if (!ctx) {
    throw new Error('useQuestionnaire must be used within QuestionnaireProvider');
  }
  return ctx;
}
