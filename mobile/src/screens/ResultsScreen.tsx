import React, { useEffect, useCallback, useState } from 'react';
import {
  ActivityIndicator,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  SafeAreaView,
  View,
} from 'react-native';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { RootStackParamList } from '../types/navigation';
import { useQuestionnaire } from '../context/QuestionnaireContext';
import { useSpeech } from '../context/SpeechContext';
import { translations } from '../i18n/translations';
import {
  clearCachedSchemes,
  fetchEligibleSchemes,
  getCachedSchemesForProfile,
  getProfileKey,
} from '../services/schemeService';
import { getLocalizedField, Scheme } from '../data/mockSchemes';
import { Colors, FontSizes, Spacing, ButtonHeight } from '../theme';
import TopHeaderBar from '../components/TopHeaderBar';
import SchemeCard from '../components/SchemeCard';

type Props = NativeStackScreenProps<RootStackParamList, 'Results'>;

export default function ResultsScreen({ navigation }: Props) {
  const { profile, reset } = useQuestionnaire();
  const { speak, forceSpeak, stop, isMuted, toggleMute } = useSpeech();
  const lang = profile.language;
  const tr = translations[lang].results;
  const headerTr = translations[lang];

  const profileKey = getProfileKey(profile);
  const [schemes, setSchemes] = useState<Scheme[]>(() => getCachedSchemesForProfile(profile) ?? []);
  const [loading, setLoading] = useState<boolean>(() => getCachedSchemesForProfile(profile) === null);

  useEffect(() => {
    let active = true;
    const cached = getCachedSchemesForProfile(profile);
    if (cached !== null) {
      setSchemes(cached);
      setLoading(false);
    } else {
      setLoading(true);
      fetchEligibleSchemes(profile).then(result => {
        if (active) {
          setSchemes(result);
          setLoading(false);
        }
      });
    }
    return () => {
      active = false;
    };
  }, [profileKey]);

  const featured = schemes.find(s => s.isFeatured) ?? schemes[0] ?? null;
  const others = schemes.filter(s => s !== featured);

  const speakResults = useCallback(() => {
    stop();
    if (featured) {
      const name = getLocalizedField(featured.name, lang);
      const summary = getLocalizedField(featured.summary, lang);
      speak(`${tr.title}. ${tr.bestMatch}: ${name}. ${summary}`, lang);
    } else {
      speak(tr.title, lang);
    }
  }, [featured, tr, lang]);

  const forceSpeakResults = useCallback(() => {
    stop();
    if (featured) {
      const name = getLocalizedField(featured.name, lang);
      const summary = getLocalizedField(featured.summary, lang);
      forceSpeak(`${tr.title}. ${tr.bestMatch}: ${name}. ${summary}`, lang);
    } else {
      forceSpeak(tr.title, lang);
    }
  }, [featured, tr, lang]);

  useEffect(() => {
    speakResults();
  }, [speakResults]);

  const handleReset = () => {
    stop();
    clearCachedSchemes();
    reset();
    navigation.reset({ index: 0, routes: [{ name: 'Language' }] });
  };

  return (
    <SafeAreaView style={styles.safe}>
      <TopHeaderBar
        appName={headerTr.appName}
        onReset={handleReset}
        resetLabel={headerTr.reset}
        confirmTitle={headerTr.resetConfirmTitle}
        confirmYes={headerTr.resetConfirmYes}
        confirmNo={headerTr.resetConfirmNo}
        isMuted={isMuted}
        onToggleMute={toggleMute}
        muteLabel={headerTr.muteVoice}
        unmuteLabel={headerTr.unmuteVoice}
        onListenAgain={forceSpeakResults}
        listenLabel={headerTr.listenAgain}
      />
      <ScrollView contentContainerStyle={styles.container} bounces={false} showsVerticalScrollIndicator={true}>
        <Text style={styles.title}>{tr.title}</Text>

        {loading && (
          <View style={{ paddingVertical: 32, alignItems: 'center' }}>
            <ActivityIndicator size="large" color={Colors.primary} />
          </View>
        )}

        {/* Featured Scheme */}
        {!loading && featured && (
          <SchemeCard
            scheme={featured}
            lang={lang}
            phoneNumber={profile.phoneNumber}
            featured
          />
        )}

        {/* Other Schemes */}
        {!loading &&
          others.map(scheme => (
            <SchemeCard
              key={scheme.id}
              scheme={scheme}
              lang={lang}
              phoneNumber={profile.phoneNumber}
            />
          ))}

        {/* Reset Button */}
        <TouchableOpacity onPress={handleReset} style={styles.resetBtn} activeOpacity={0.65}>
          <Text style={styles.resetBtnText}>{tr.reset}</Text>
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  container: {
    flexGrow: 1,
    paddingHorizontal: Spacing.md,
    paddingTop: Spacing.lg,
    paddingBottom: 32,
  },
  title: {
    fontSize: FontSizes.heading,
    fontWeight: '800',
    color: Colors.primary,
    marginBottom: Spacing.lg,
    lineHeight: 44,
  },
  resetBtn: {
    backgroundColor: Colors.primary,
    borderRadius: 16,
    minHeight: ButtonHeight,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: Spacing.md,
  },
  resetBtnText: {
    color: Colors.white,
    fontSize: FontSizes.option,
    fontWeight: '800',
  },
});
