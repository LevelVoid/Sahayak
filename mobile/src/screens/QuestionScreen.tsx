import React, { useEffect, useCallback } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  SafeAreaView,
} from 'react-native';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { RootStackParamList } from '../types/navigation';
import { useQuestionnaire } from '../context/QuestionnaireContext';
import { useSpeech } from '../context/SpeechContext';
import { translations } from '../i18n/translations';
import { Colors, FontSizes, Spacing, ButtonHeight, BackButtonHeight } from '../theme';
import TopHeaderBar from '../components/TopHeaderBar';
import BigOptionButton from '../components/BigOptionButton';
import { UserEligibilityProfile } from '../context/QuestionnaireContext';

type Props = NativeStackScreenProps<RootStackParamList, 'Question'>;

const TOTAL_STEPS = 6;

const STEP_TO_KEY: Record<number, keyof Omit<UserEligibilityProfile, 'language' | 'phoneNumber'>> = {
  1: 'gender',
  2: 'ageGroup',
  3: 'state',
  4: 'occupation',
  5: 'incomeBracket',
  6: 'benefitType',
};

export default function QuestionScreen({ route, navigation }: Props) {
  const { step } = route.params;
  const { profile, setAnswer, setLanguage, reset } = useQuestionnaire();
  const { speak, forceSpeak, stop, isMuted, toggleMute } = useSpeech();
  const lang = profile.language;
  const tr = translations[lang];
  const question = tr.questions[step];
  const answerKey = STEP_TO_KEY[step];
  const currentAnswer = profile[answerKey];
  const isStateStep = step === 3;
  const hasMany = question.options.length > 6;

  const speakQuestion = useCallback(() => {
    stop();
    speak(question.title, lang);
  }, [question.title, lang]);

  // forceSpeak version for Listen Again (auto-unmutes)
  const forceSpeakQuestion = useCallback(() => {
    stop();
    forceSpeak(question.title, lang);
  }, [question.title, lang]);

  useEffect(() => {
    speakQuestion();
  }, [speakQuestion]);

  const handleSelect = (option: string) => {
    stop();
    setAnswer(answerKey, option);
    if (step < TOTAL_STEPS) {
      navigation.push('Question', { step: step + 1 });
    } else {
      navigation.navigate('Phone');
    }
  };

  const handleBack = () => {
    stop();
    if (navigation.canGoBack()) {
      navigation.goBack();
    }
  };

  const handleReset = () => {
    stop();
    reset();
    setLanguage('en');
    navigation.reset({ index: 0, routes: [{ name: 'Language' }] });
  };

  return (
    <SafeAreaView style={styles.safe}>
      <TopHeaderBar
        appName={tr.appName}
        step={step}
        totalSteps={TOTAL_STEPS}
        onReset={handleReset}
        resetLabel={tr.reset}
        confirmTitle={tr.resetConfirmTitle}
        confirmYes={tr.resetConfirmYes}
        confirmNo={tr.resetConfirmNo}
        isMuted={isMuted}
        onToggleMute={toggleMute}
        muteLabel={tr.muteVoice}
        unmuteLabel={tr.unmuteVoice}
        onListenAgain={forceSpeakQuestion}
        listenLabel={tr.listenAgain}
      />

      <ScrollView
        contentContainerStyle={styles.container}
        keyboardShouldPersistTaps="handled"
        bounces={false}
        showsVerticalScrollIndicator={true}
        indicatorStyle="black"
      >
        {/* Question Banner */}
        <View style={styles.questionBanner}>
          <Text style={styles.questionText}>{question.title}</Text>
        </View>

        {/* Scroll Hint for long lists */}
        {hasMany && (
          <View style={styles.scrollHintBar}>
            <Text style={styles.scrollHintText}>{tr.scrollHint}</Text>
          </View>
        )}

        {/* Options */}
        {isStateStep ? (
          <View style={styles.stateGrid}>
            {question.options.map((option, index) => (
              <View key={index} style={styles.stateGridItem}>
                <BigOptionButton
                  label={option}
                  selected={currentAnswer === option}
                  onPress={() => handleSelect(option)}
                  compact
                  style={{ marginBottom: 0 }}
                />
              </View>
            ))}
          </View>
        ) : (
          <View style={styles.optionsContainer}>
            {question.options.map((option, index) => (
              <BigOptionButton
                key={index}
                label={option}
                selected={currentAnswer === option}
                onPress={() => handleSelect(option)}
              />
            ))}
          </View>
        )}

        {/* Back Button */}
        <TouchableOpacity onPress={handleBack} style={styles.backBtn} accessibilityRole="button">
          <Text style={styles.backLabel}>{tr.back}</Text>
        </TouchableOpacity>

        {/* Bottom Scroll Hint for long lists */}
        {hasMany && (
          <Text style={styles.bottomHint}>↑ {tr.scrollHint.replace('↓ ', '')}</Text>
        )}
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
    paddingTop: Spacing.md,
    paddingBottom: 24,
  },
  questionBanner: {
    backgroundColor: Colors.bannerBg,
    borderRadius: 16,
    paddingVertical: 20,
    paddingHorizontal: 20,
    marginBottom: Spacing.md,
  },
  questionText: {
    fontSize: FontSizes.question,
    fontWeight: '800',
    color: Colors.white,
    lineHeight: 46,
  },
  scrollHintBar: {
    backgroundColor: Colors.accent,
    borderRadius: 10,
    paddingVertical: 8,
    paddingHorizontal: 14,
    marginBottom: Spacing.md,
    alignItems: 'center',
  },
  scrollHintText: {
    color: Colors.white,
    fontSize: FontSizes.label,
    fontWeight: '700',
  },
  optionsContainer: {
    flex: 1,
  },
  stateGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 12,
    flex: 1,
  },
  stateGridItem: {
    width: '48%',
  },
  backBtn: {
    marginTop: Spacing.lg,
    minHeight: BackButtonHeight,
    justifyContent: 'center',
    alignItems: 'center',
    borderRadius: 14,
    borderWidth: 3,
    borderColor: Colors.cardBorder,
    backgroundColor: Colors.backBg,
  },
  backLabel: {
    fontSize: 22,
    fontWeight: '800',
    color: Colors.textSecondary,
  },
  bottomHint: {
    textAlign: 'center',
    color: Colors.scrollHint,
    fontSize: FontSizes.small,
    fontWeight: '600',
    marginTop: 12,
  },
});
