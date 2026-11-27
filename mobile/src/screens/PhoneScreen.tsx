import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  SafeAreaView,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { RootStackParamList } from '../types/navigation';
import { useQuestionnaire } from '../context/QuestionnaireContext';
import { useSpeech } from '../context/SpeechContext';
import { translations } from '../i18n/translations';
import { submitToBackend } from '../services/schemeService';
import { Colors, FontSizes, Spacing, PhonePrimaryHeight, PhoneSkipHeight, BackButtonHeight } from '../theme';
import TopHeaderBar from '../components/TopHeaderBar';

type Props = NativeStackScreenProps<RootStackParamList, 'Phone'>;

export default function PhoneScreen({ navigation }: Props) {
  const { profile, setPhone, reset } = useQuestionnaire();
  const { speak, forceSpeak, stop, isMuted, toggleMute } = useSpeech();
  const lang = profile.language;
  const tr = translations[lang].phone;
  const headerTr = translations[lang];
  const [phone, setPhoneInput] = useState('');
  const [error, setError] = useState('');

  const speakTitle = useCallback(() => {
    stop();
    speak(tr.title, lang);
  }, [tr.title, lang]);

  const forceSpeakTitle = useCallback(() => {
    stop();
    forceSpeak(tr.title, lang);
  }, [tr.title, lang]);

  useEffect(() => {
    speakTitle();
  }, [speakTitle]);

  const handleReset = () => {
    stop();
    reset();
    navigation.reset({ index: 0, routes: [{ name: 'Language' }] });
  };

  const handleProceed = async (phoneValue: string) => {
    stop();
    setPhone(phoneValue);
    await submitToBackend({ ...profile, phoneNumber: phoneValue });
    navigation.navigate('Results');
  };

  const handleSubmit = () => {
    const digits = phone.trim().replace(/\D/g, '');
    if (digits.length !== 10) {
      setError(tr.invalid);
      return;
    }
    setError('');
    handleProceed(digits);
  };

  const handleSkip = () => {
    setError('');
    handleProceed('');
  };

  const handleBack = () => {
    stop();
    if (navigation.canGoBack()) navigation.goBack();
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
        onListenAgain={forceSpeakTitle}
        listenLabel={headerTr.listenAgain}
      />
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled" bounces={false}>
          {/* Title Banner */}
          <View style={styles.titleBanner}>
            <Text style={styles.title}>{tr.title}</Text>
          </View>

          <Text style={styles.subtitle}>{tr.subtitle}</Text>

          <TextInput
            style={[styles.input, error ? styles.inputError : null]}
            placeholder={tr.placeholder}
            placeholderTextColor={Colors.textSecondary}
            keyboardType="number-pad"
            maxLength={10}
            value={phone}
            onChangeText={text => {
              setPhoneInput(text.replace(/\D/g, ''));
              setError('');
            }}
            returnKeyType="done"
            onSubmitEditing={handleSubmit}
            accessibilityLabel={tr.placeholder}
          />

          {error ? <Text style={styles.errorText}>{error}</Text> : null}

          <TouchableOpacity onPress={handleSubmit} style={styles.primaryBtn} activeOpacity={0.65}>
            <Text style={styles.primaryBtnText}>{tr.button}</Text>
          </TouchableOpacity>

          <TouchableOpacity onPress={handleSkip} style={styles.skipBtn} activeOpacity={0.65}>
            <Text style={styles.skipBtnText}>{tr.skip}</Text>
          </TouchableOpacity>

          <TouchableOpacity onPress={handleBack} style={styles.backBtn} activeOpacity={0.65}>
            <Text style={styles.backBtnText}>{headerTr.back}</Text>
          </TouchableOpacity>
        </ScrollView>
      </KeyboardAvoidingView>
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
    paddingBottom: 24,
  },
  titleBanner: {
    backgroundColor: Colors.bannerBg,
    borderRadius: 16,
    paddingVertical: 20,
    paddingHorizontal: 20,
    marginBottom: 16,
  },
  title: {
    fontSize: FontSizes.heading,
    fontWeight: '800',
    color: Colors.white,
    lineHeight: 44,
  },
  subtitle: {
    fontSize: FontSizes.body,
    color: Colors.textSecondary,
    marginBottom: Spacing.lg,
    lineHeight: 30,
  },
  input: {
    backgroundColor: Colors.cardBg,
    borderWidth: 3,
    borderColor: Colors.cardBorder,
    borderRadius: 16,
    height: 80,
    paddingHorizontal: 20,
    fontSize: 36,
    fontWeight: '700',
    color: Colors.textPrimary,
    letterSpacing: 3,
    marginBottom: 10,
  },
  inputError: {
    borderColor: Colors.reset,
  },
  errorText: {
    color: Colors.reset,
    fontSize: FontSizes.label,
    fontWeight: '700',
    marginBottom: 10,
    marginLeft: 4,
  },
  primaryBtn: {
    backgroundColor: Colors.accent,
    borderRadius: 16,
    minHeight: PhonePrimaryHeight,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: Spacing.md,
  },
  primaryBtnText: {
    color: Colors.white,
    fontSize: FontSizes.option,
    fontWeight: '800',
  },
  skipBtn: {
    borderWidth: 3,
    borderColor: Colors.cardBorder,
    borderRadius: 16,
    minHeight: PhoneSkipHeight,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 16,
    backgroundColor: Colors.cardBg,
  },
  skipBtnText: {
    color: Colors.textSecondary,
    fontSize: 22,
    fontWeight: '700',
  },
  backBtn: {
    borderWidth: 3,
    borderColor: Colors.cardBorder,
    borderRadius: 16,
    minHeight: BackButtonHeight,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 16,
    backgroundColor: Colors.backBg,
  },
  backBtnText: {
    color: Colors.textSecondary,
    fontSize: 22,
    fontWeight: '800',
  },
});
