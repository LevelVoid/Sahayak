import React, { useState } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  Modal,
} from 'react-native';
import { Colors, FontSizes } from '../theme';

interface TopHeaderBarProps {
  appName?: string;
  step?: number;
  totalSteps?: number;
  onReset: () => void;
  resetLabel: string;
  confirmTitle: string;
  confirmYes: string;
  confirmNo: string;
  isMuted: boolean;
  onToggleMute: () => void;
  muteLabel: string;
  unmuteLabel: string;
  onListenAgain?: () => void;
  listenLabel?: string;
}

export default function TopHeaderBar({
  appName = 'Sahayak',
  step,
  totalSteps = 6,
  onReset,
  resetLabel,
  confirmTitle,
  confirmYes,
  confirmNo,
  isMuted,
  onToggleMute,
  muteLabel,
  unmuteLabel,
  onListenAgain,
  listenLabel,
}: TopHeaderBarProps) {
  const [showConfirm, setShowConfirm] = useState(false);
  const showProgress = step !== undefined;
  const progress = showProgress ? step / totalSteps : 0;

  const handleResetPress = () => setShowConfirm(true);
  const handleConfirmYes = () => {
    setShowConfirm(false);
    onReset();
  };
  const handleConfirmNo = () => setShowConfirm(false);

  return (
    <View style={styles.container}>
      {/* Row 1: App name + mute + reset */}
      <View style={styles.row}>
        <Text style={styles.appName} numberOfLines={1}>{appName}</Text>

        <View style={styles.actionGroup}>
          <TouchableOpacity
            onPress={onToggleMute}
            style={[styles.headerActionBtn, styles.muteBtn, isMuted && styles.mutedBtn]}
            accessibilityRole="button"
          >
            <Text style={styles.headerActionText} numberOfLines={1}>
              {isMuted ? unmuteLabel : muteLabel}
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            onPress={handleResetPress}
            style={[styles.headerActionBtn, styles.resetBtn]}
            accessibilityRole="button"
          >
            <Text style={styles.headerActionText} numberOfLines={1}>{resetLabel}</Text>
          </TouchableOpacity>
        </View>
      </View>

      {/* Row 2: Step indicator + Listen Again */}
      {showProgress && (
        <View style={styles.row2}>
          <View style={styles.stepPill}>
            <Text style={styles.stepText}>Step {step} / {totalSteps}</Text>
          </View>
          {onListenAgain && listenLabel && (
            <TouchableOpacity
              onPress={onListenAgain}
              style={[styles.headerActionBtn, styles.listenBtn]}
              accessibilityRole="button"
            >
              <Text style={styles.headerActionText} numberOfLines={1}>{listenLabel}</Text>
            </TouchableOpacity>
          )}
        </View>
      )}

      {/* Row 2b: Listen Again on non-step screens */}
      {!showProgress && onListenAgain && listenLabel && (
        <View style={styles.row2}>
          <View style={{ flex: 1 }} />
          <TouchableOpacity
            onPress={onListenAgain}
            style={[styles.headerActionBtn, styles.listenBtn]}
            accessibilityRole="button"
          >
            <Text style={styles.headerActionText} numberOfLines={1}>{listenLabel}</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Progress bar */}
      {showProgress && (
        <View style={styles.progressBg}>
          <View style={[styles.progressFill, { flex: progress }]} />
          <View style={{ flex: 1 - progress }} />
        </View>
      )}

      {/* Reset Confirmation Modal */}
      <Modal
        visible={showConfirm}
        transparent
        animationType="fade"
        onRequestClose={handleConfirmNo}
      >
        <View style={styles.overlay}>
          <View style={styles.confirmBox}>
            <Text style={styles.confirmTitle}>{confirmTitle}</Text>
            <TouchableOpacity onPress={handleConfirmYes} style={styles.confirmYesBtn}>
              <Text style={styles.confirmYesBtnText}>{confirmYes}</Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={handleConfirmNo} style={styles.confirmNoBtn}>
              <Text style={styles.confirmNoBtnText}>{confirmNo}</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: Colors.primary,
    paddingTop: 48,
    paddingBottom: 12,
    paddingHorizontal: 14,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
  },
  appName: {
    fontSize: FontSizes.appName,
    fontWeight: '900',
    color: Colors.white,
    letterSpacing: 1,
    flex: 1,
    marginRight: 10,
  },
  actionGroup: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  headerActionBtn: {
    height: 40,
    borderRadius: 10,
    paddingHorizontal: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  headerActionText: {
    color: Colors.white,
    fontSize: 14,
    fontWeight: '700',
  },
  muteBtn: {
    backgroundColor: Colors.listenBtn,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.22)',
  },
  mutedBtn: {
    backgroundColor: Colors.mutedBtn,
  },
  resetBtn: {
    backgroundColor: '#D32F2F',
  },
  row2: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
  },
  stepPill: {
    backgroundColor: 'rgba(255,255,255,0.12)',
    borderRadius: 999,
    paddingVertical: 6,
    paddingHorizontal: 12,
  },
  stepText: {
    fontSize: 14,
    fontWeight: '700',
    color: '#D6E8F7',
  },
  listenBtn: {
    backgroundColor: Colors.listenBtn,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.22)',
  },
  progressBg: {
    flexDirection: 'row',
    height: 10,
    borderRadius: 5,
    backgroundColor: 'rgba(255,255,255,0.2)',
    overflow: 'hidden',
    marginTop: 4,
  },
  progressFill: {
    backgroundColor: Colors.progressFill,
    borderRadius: 5,
  },
  /* Confirm Modal */
  overlay: {
    flex: 1,
    backgroundColor: Colors.confirmOverlay,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  confirmBox: {
    backgroundColor: Colors.confirmBg,
    borderRadius: 20,
    padding: 32,
    width: '100%',
    maxWidth: 380,
  },
  confirmTitle: {
    fontSize: 28,
    fontWeight: '800',
    color: Colors.textPrimary,
    textAlign: 'center',
    marginBottom: 28,
    lineHeight: 40,
  },
  confirmYesBtn: {
    backgroundColor: Colors.confirmYes,
    borderRadius: 14,
    minHeight: 76,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 14,
  },
  confirmYesBtnText: {
    color: Colors.white,
    fontSize: 24,
    fontWeight: '800',
  },
  confirmNoBtn: {
    backgroundColor: Colors.confirmNo,
    borderRadius: 14,
    minHeight: 76,
    justifyContent: 'center',
    alignItems: 'center',
  },
  confirmNoBtnText: {
    color: Colors.white,
    fontSize: 24,
    fontWeight: '800',
  },
});
