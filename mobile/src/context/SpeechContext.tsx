import React, { createContext, useContext, useState, useCallback, useRef, ReactNode } from 'react';
import * as Speech from 'expo-speech';
import { Language } from '../i18n/translations';

const LOCALE_MAP: Record<Language, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  mr: 'mr-IN',
  ta: 'ta-IN',
  bn: 'bn-IN',
};

interface SpeechContextType {
  isMuted: boolean;
  toggleMute: () => void;
  speak: (text: string, lang: Language) => void;
  /** Speaks the text AND auto-unmutes if currently muted */
  forceSpeak: (text: string, lang: Language) => void;
  stop: () => void;
}

const SpeechContext = createContext<SpeechContextType | null>(null);

export function SpeechProvider({ children }: { children: ReactNode }) {
  const [isMuted, setIsMuted] = useState(false);
  const isMutedRef = useRef(false);

  const stop = useCallback(() => {
    try { Speech.stop(); } catch {}
  }, []);

  const doSpeak = useCallback((text: string, lang: Language) => {
    try {
      Speech.stop();
      Speech.speak(text, {
        language: LOCALE_MAP[lang],
        rate: 0.85,
        pitch: 1.0,
        onError: () => {
          try {
            Speech.speak(text, {
              language: 'en-IN',
              rate: 0.85,
              pitch: 1.0,
              onError: () => {},
            });
          } catch {}
        },
      });
    } catch {}
  }, []);

  const speak = useCallback((text: string, lang: Language) => {
    if (isMutedRef.current) return;
    doSpeak(text, lang);
  }, [doSpeak]);

  const forceSpeak = useCallback((text: string, lang: Language) => {
    // Auto-unmute
    if (isMutedRef.current) {
      isMutedRef.current = false;
      setIsMuted(false);
    }
    doSpeak(text, lang);
  }, [doSpeak]);

  const toggleMute = useCallback(() => {
    setIsMuted(prev => {
      const next = !prev;
      isMutedRef.current = next;
      if (next) {
        try { Speech.stop(); } catch {}
      }
      return next;
    });
  }, []);

  return (
    <SpeechContext.Provider value={{ isMuted, toggleMute, speak, forceSpeak, stop }}>
      {children}
    </SpeechContext.Provider>
  );
}

export function useSpeech(): SpeechContextType {
  const ctx = useContext(SpeechContext);
  if (!ctx) throw new Error('useSpeech must be used within SpeechProvider');
  return ctx;
}
