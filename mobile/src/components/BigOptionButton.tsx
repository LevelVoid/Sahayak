import React from 'react';
import { TouchableOpacity, Text, StyleSheet, ViewStyle } from 'react-native';
import { Colors, FontSizes, ButtonHeight, GridButtonHeight } from '../theme';

interface BigOptionButtonProps {
  label: string;
  selected?: boolean;
  onPress: () => void;
  style?: ViewStyle;
  compact?: boolean;
}

export default function BigOptionButton({ label, selected = false, onPress, style, compact = false }: BigOptionButtonProps) {
  return (
    <TouchableOpacity
      activeOpacity={0.65}
      onPress={onPress}
      style={[
        styles.button,
        compact && styles.compactButton,
        selected && styles.selected,
        style,
      ]}
      accessibilityRole="button"
      accessibilityLabel={label}
    >
      <Text style={[styles.label, selected && styles.selectedLabel, compact && styles.compactLabel]} numberOfLines={2}>
        {label}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: ButtonHeight,
    backgroundColor: Colors.cardBg,
    borderWidth: 3,
    borderColor: Colors.cardBorder,
    borderRadius: 16,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 14,
    marginBottom: 14,
  },
  compactButton: {
    minHeight: GridButtonHeight,
    marginBottom: 10,
    paddingVertical: 10,
    borderRadius: 14,
  },
  selected: {
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
  },
  label: {
    fontSize: FontSizes.option,
    fontWeight: '800',
    color: Colors.textPrimary,
    textAlign: 'center',
    lineHeight: 34,
  },
  compactLabel: {
    fontSize: 22,
    lineHeight: 28,
  },
  selectedLabel: {
    color: Colors.white,
  },
});
