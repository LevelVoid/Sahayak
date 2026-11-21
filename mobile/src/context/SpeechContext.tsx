import React, { createContext, useContext, useState, useCallback, useRef, ReactNode } from 'react';
import { Platform } from 'react-native';
import * as Speech from 'expo-speech';
import { API_BASE_URL } from '../config';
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
  const webAudioRef = useRef<HTMLAudioElement | null>(null);

  const stop = useCallback(() => {
    try {
      Speech.stop();
    } catch {}
    if (Platform.OS === 'web') {
      try {
        if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
          window.speechSynthesis.cancel();
        }
      } catch {}
      if (webAudioRef.current) {
        try {
          webAudioRef.current.pause();
          webAudioRef.current.currentTime = 0;
        } catch {}
        webAudioRef.current = null;
      }
    }
  }, []);

  const playBackendTtsWeb = useCallback((text: string, lang: Language) => {
    if (typeof window === 'undefined' || typeof Audio === 'undefined') return;
    const trimmed = text.trim().slice(0, 500);
    if (!trimmed) return;
    const url = `${API_BASE_URL}/api/tts?lang=${encodeURIComponent(lang)}&text=${encodeURIComponent(trimmed)}`;
    const audio = new Audio(url);
    webAudioRef.current = audio;
    audio.play().catch(() => {});
  }, []);

  const doSpeak = useCallback((text: string, lang: Language) => {
    if (!text || !text.trim()) return;
    stop();

    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      const synth = 'speechSynthesis' in window ? window.speechSynthesis : null;
      const voices = synth ? synth.getVoices() : [];
      const prefix = lang.toLowerCase();
      const matchedVoice = voices.find(v => v.lang.toLowerCase().startsWith(prefix));

      // Many desktop/mobile browsers lack native Bangla (bn) or Tamil (ta) voices.
      // Use backend /api/tts MP3 whenever no native browser voice exists for that language.
      if (!matchedVoice) {
        playBackendTtsWeb(text, lang);
        return;
      }

      try {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.voice = matchedVoice;
        utterance.lang = matchedVoice.lang || LOCALE_MAP[lang];
        utterance.rate = 0.9;
        utterance.onerror = () => playBackendTtsWeb(text, lang);
        synth?.speak(utterance);
        return;
      } catch {
        playBackendTtsWeb(text, lang);
        return;
      }
    }

    try {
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
  }, [stop, playBackendTtsWeb]);

  const speak = useCallback((text: string, lang: Language) => {
    if (isMutedRef.current) return;
    doSpeak(text, lang);
  }, [doSpeak]);

  const forceSpeak = useCallback((text: string, lang: Language) => {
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
        stop();
      }
      return next;
    });
  }, [stop]);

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
