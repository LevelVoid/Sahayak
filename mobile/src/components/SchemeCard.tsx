import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import { Colors, FontSizes, Spacing, ListenButtonHeight } from '../theme';
import { Language } from '../i18n/translations';
import { Scheme, getLocalizedField, getLocalizedList } from '../data/mockSchemes';
import { translations } from '../i18n/translations';
import { useSpeech } from '../context/SpeechContext';

interface SchemeCardProps {
  scheme: Scheme;
  lang: Language;
  phoneNumber: string;
  featured?: boolean;
}

export default function SchemeCard({ scheme, lang, phoneNumber, featured = false }: SchemeCardProps) {
  const [expanded, setExpanded] = useState(false);
  const [smsSent, setSmsSent] = useState(false);
  const tr = translations[lang].results;
  const { forceSpeak } = useSpeech();

  const handleApply = () => {
    setSmsSent(true);
    console.log('[Sahayak] Apply pressed:', { schemeId: scheme.id, phone: phoneNumber || 'no phone' });
    setTimeout(() => setSmsSent(false), 4000);
  };

  const handleReadAloud = () => {
    const name = getLocalizedField(scheme.name, lang);
    const summary = getLocalizedField(scheme.summary, lang);
    forceSpeak(`${name}. ${summary}`, lang);
  };

  return (
    <View style={[styles.card, featured && styles.featuredCard]}>
      {featured && (
        <View style={styles.badge}>
          <Text style={styles.badgeText}>{tr.bestMatch}</Text>
        </View>
      )}

      <Text style={styles.name}>{getLocalizedField(scheme.name, lang)}</Text>
      <Text style={styles.summary}>{getLocalizedField(scheme.summary, lang)}</Text>

      <View style={styles.eligTag}>
        <Text style={styles.eligText}>{getLocalizedField(scheme.eligibility, lang)}</Text>
      </View>

      {/* Read Aloud Button */}
      <TouchableOpacity
        onPress={handleReadAloud}
        style={styles.readAloudBtn}
        accessibilityRole="button"
      >
        <Text style={styles.readAloudText}>{translations[lang].readAloud}</Text>
      </TouchableOpacity>

      <TouchableOpacity
        onPress={() => setExpanded(e => !e)}
        style={styles.detailsToggle}
        accessibilityRole="button"
      >
        <Text style={styles.detailsToggleText}>
          {expanded ? tr.hideDetails : tr.seeDetails}
        </Text>
      </TouchableOpacity>

      {expanded && (
        <View style={styles.details}>
          <Text style={styles.sectionTitle}>{tr.documents}</Text>
          {getLocalizedList(scheme.documents, lang).map((doc, i) => (
            <Text key={i} style={styles.listItem}>• {doc}</Text>
          ))}
          <Text style={styles.sectionTitle}>{tr.nextSteps}</Text>
          {getLocalizedList(scheme.nextSteps, lang).map((step, i) => (
            <Text key={i} style={styles.listItem}>{step}</Text>
          ))}
        </View>
      )}

      {smsSent ? (
        <View style={styles.smsSentBanner}>
          <Text style={styles.smsSentText}>{tr.smsSent}</Text>
        </View>
      ) : (
        <TouchableOpacity onPress={handleApply} style={styles.applyBtn} accessibilityRole="button">
          <Text style={styles.applyBtnText}>{tr.apply}</Text>
        </TouchableOpacity>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: Colors.cardBg,
    borderRadius: 18,
    borderWidth: 3,
    borderColor: Colors.cardBorder,
    padding: Spacing.lg,
    marginBottom: Spacing.lg,
  },
  featuredCard: {
    borderColor: Colors.featuredBorder,
    backgroundColor: Colors.featuredBg,
  },
  badge: {
    backgroundColor: Colors.badgeBg,
    borderRadius: 10,
    paddingVertical: 8,
    paddingHorizontal: 16,
    alignSelf: 'flex-start',
    marginBottom: Spacing.sm,
  },
  badgeText: {
    color: Colors.white,
    fontSize: FontSizes.body,
    fontWeight: '800',
  },
  name: {
    fontSize: 26,
    fontWeight: '800',
    color: Colors.primary,
    marginBottom: 10,
    lineHeight: 36,
  },
  summary: {
    fontSize: FontSizes.body,
    color: Colors.textPrimary,
    marginBottom: 12,
    lineHeight: 30,
  },
  eligTag: {
    backgroundColor: Colors.eligBg,
    borderRadius: 10,
    paddingVertical: 8,
    paddingHorizontal: 14,
    alignSelf: 'flex-start',
    marginBottom: 14,
  },
  eligText: {
    color: Colors.eligText,
    fontSize: FontSizes.label,
    fontWeight: '700',
  },
  readAloudBtn: {
    backgroundColor: Colors.listenBtn,
    borderRadius: 12,
    minHeight: ListenButtonHeight,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 12,
  },
  readAloudText: {
    color: Colors.white,
    fontSize: 20,
    fontWeight: '800',
  },
  detailsToggle: {
    paddingVertical: 12,
  },
  detailsToggleText: {
    color: Colors.accent,
    fontSize: FontSizes.body,
    fontWeight: '800',
  },
  details: {
    marginTop: 8,
    borderTopWidth: 2,
    borderTopColor: Colors.cardBorder,
    paddingTop: 12,
  },
  sectionTitle: {
    fontSize: FontSizes.body,
    fontWeight: '800',
    color: Colors.primary,
    marginTop: 12,
    marginBottom: 6,
  },
  listItem: {
    fontSize: FontSizes.label,
    color: Colors.textPrimary,
    marginBottom: 6,
    lineHeight: 26,
  },
  applyBtn: {
    backgroundColor: Colors.accent,
    borderRadius: 14,
    paddingVertical: 18,
    alignItems: 'center',
    marginTop: 16,
    minHeight: 72,
    justifyContent: 'center',
  },
  applyBtnText: {
    color: Colors.white,
    fontSize: 22,
    fontWeight: '800',
  },
  smsSentBanner: {
    backgroundColor: Colors.smsSentBg,
    borderRadius: 14,
    paddingVertical: 18,
    alignItems: 'center',
    marginTop: 16,
    minHeight: 72,
    justifyContent: 'center',
  },
  smsSentText: {
    color: Colors.smsSentText,
    fontSize: 22,
    fontWeight: '800',
  },
});
