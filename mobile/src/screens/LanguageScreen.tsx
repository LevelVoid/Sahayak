import React, { useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  SafeAreaView,
  Linking,
} from 'react-native';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { API_BASE_URL } from '../config';
import { RootStackParamList } from '../types/navigation';
import { Language } from '../i18n/translations';
import { useQuestionnaire } from '../context/QuestionnaireContext';
import { useSpeech } from '../context/SpeechContext';
import { Colors, FontSizes, Spacing } from '../theme';

type Props = NativeStackScreenProps<RootStackParamList, 'Language'>;

const LANGUAGES: { code: Language; display: string; native: string }[] = [
  { code: 'hi', display: 'हिन्दी', native: 'Hindi' },
  { code: 'en', display: 'English', native: 'English' },
  { code: 'mr', display: 'मराठी', native: 'Marathi' },
  { code: 'ta', display: 'தமிழ்', native: 'Tamil' },
  { code: 'bn', display: 'বাংলা', native: 'Bengali' },
];

const PROMPT_TEXT = 'Choose Your Language. अपनी भाषा चुनें.';

export default function LanguageScreen({ navigation }: Props) {
  const { setLanguage } = useQuestionnaire();
  const { speak, stop } = useSpeech();

  useEffect(() => {
    stop();
    speak(PROMPT_TEXT, 'hi');
  }, []);

  const handleSelect = (lang: Language) => {
    stop();
    setLanguage(lang);
    navigation.navigate('Question', { step: 1 });
  };

  const handleLiveVoiceCall = () => {
    stop();
    Linking.openURL(`${API_BASE_URL}/demo`);
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container} bounces={false} showsVerticalScrollIndicator={true}>
        {/* App Title */}
        <View style={styles.header}>
          <Text style={styles.appName}>Sahayak</Text>
          <Text style={styles.appNameHi}>सहायक</Text>
          <Text style={styles.tagline}>Government Scheme Finder</Text>
          <Text style={styles.tagline}>सरकारी योजना खोजक</Text>
        </View>

        {/* Prompt */}
        <View style={styles.promptBanner}>
          <Text style={styles.prompt}>Choose Your Language</Text>
          <Text style={styles.prompt}>अपनी भाषा चुनें</Text>
        </View>

        {/* Live Voice Call CTA */}
        <TouchableOpacity
          onPress={handleLiveVoiceCall}
          style={styles.voiceBtn}
          activeOpacity={0.75}
          accessibilityRole="button"
          accessibilityLabel="Talk to Sahayak Live Voice"
        >
          <Text style={styles.voiceBtnTitle}>🎙️ Talk to Sahayak (Live Voice)</Text>
          <Text style={styles.voiceBtnSub}>सहायक से सीधे बात करें</Text>
        </TouchableOpacity>

        {/* Language Buttons */}
        <View style={styles.grid}>
          {LANGUAGES.map(lang => (
            <TouchableOpacity
              key={lang.code}
              onPress={() => handleSelect(lang.code)}
              style={styles.langCard}
              activeOpacity={0.65}
              accessibilityRole="button"
              accessibilityLabel={lang.native}
            >
              <Text style={styles.langDisplay}>{lang.display}</Text>
              <Text style={styles.langNative}>{lang.native}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: Colors.primary,
  },
  container: {
    flexGrow: 1,
    backgroundColor: Colors.primary,
    paddingHorizontal: Spacing.lg,
    paddingTop: 50,
    paddingBottom: 24,
  },
  header: {
    alignItems: 'center',
    marginBottom: 16,
  },
  appName: {
    fontSize: 52,
    fontWeight: '900',
    color: Colors.white,
    letterSpacing: 2,
  },
  appNameHi: {
    fontSize: 28,
    fontWeight: '700',
    color: Colors.accent,
    letterSpacing: 1,
    marginTop: 2,
  },
  tagline: {
    fontSize: FontSizes.label,
    color: '#A8C8E0',
    marginTop: 4,
  },
  promptBanner: {
    backgroundColor: 'rgba(255,255,255,0.1)',
    borderRadius: 14,
    paddingVertical: 16,
    paddingHorizontal: 18,
    marginBottom: 20,
    alignItems: 'center',
  },
  prompt: {
    fontSize: 24,
    fontWeight: '800',
    color: Colors.white,
    textAlign: 'center',
    lineHeight: 34,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 14,
  },
  langCard: {
    width: '47%',
    backgroundColor: Colors.cardBg,
    borderRadius: 16,
    paddingVertical: 24,
    paddingHorizontal: 10,
    alignItems: 'center',
    minHeight: 110,
    justifyContent: 'center',
    borderWidth: 3,
    borderColor: Colors.accent,
  },
  langDisplay: {
    fontSize: 32,
    fontWeight: '800',
    color: Colors.primary,
    textAlign: 'center',
  },
  langNative: {
    fontSize: FontSizes.label,
    fontWeight: '600',
    color: Colors.textSecondary,
    marginTop: 6,
  },
  voiceBtn: {
    backgroundColor: '#1B7A43',
    borderRadius: 16,
    paddingVertical: 18,
    paddingHorizontal: 16,
    alignItems: 'center',
    marginBottom: 20,
    borderWidth: 2,
    borderColor: '#A7F3D0',
  },
  voiceBtnTitle: {
    fontSize: 22,
    fontWeight: '800',
    color: Colors.white,
    textAlign: 'center',
  },
  voiceBtnSub: {
    fontSize: 16,
    fontWeight: '600',
    color: '#DCFCE7',
    marginTop: 4,
    textAlign: 'center',
  },
});
