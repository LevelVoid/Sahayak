import React, { useState } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  Modal,
} from 'react-native';
import { Colors, FontSizes, ResetButtonHeight, ListenButtonHeight } from '../theme';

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

        <TouchableOpacity
          onPress={onToggleMute}
          style={[styles.muteBtn, isMuted && styles.mutedBtn]}
          accessibilityRole="button"
        >
          <Text style={styles.muteBtnText}>
            {isMuted ? unmuteLabel : muteLabel}
          </Text>
        </TouchableOpacity>

        <TouchableOpacity
          onPress={handleResetPress}
          style={styles.resetBtn}
          accessibilityRole="button"
        >
          <Text style={styles.resetLabel}>{resetLabel}</Text>
        </TouchableOpacity>
      </View>

      {/* Row 2: Step indicator + Listen Again */}
      {showProgress && (
        <View style={styles.row2}>
          <Text style={styles.stepText}>Step {step} / {totalSteps}</Text>
          {onListenAgain && listenLabel && (
            <TouchableOpacity
              onPress={onListenAgain}
              style={styles.listenBtn}
              accessibilityRole="button"
            >
              <Text style={styles.listenBtnText}>{listenLabel}</Text>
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
            style={styles.listenBtn}
            accessibilityRole="button"
          >
            <Text style={styles.listenBtnText}>{listenLabel}</Text>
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
    marginBottom: 8,
  },
  appName: {
    fontSize: FontSizes.appName,
    fontWeight: '900',
    color: Colors.white,
    letterSpacing: 1,
    flex: 1,
  },
  muteBtn: {
    backgroundColor: Colors.listenBtn,
    borderRadius: 10,
    paddingVertical: 10,
    paddingHorizontal: 14,
    marginRight: 8,
    minHeight: 50,
    justifyContent: 'center',
  },
  mutedBtn: {
    backgroundColor: Colors.mutedBtn,
  },
  muteBtnText: {
    color: Colors.white,
    fontSize: 16,
    fontWeight: '800',
  },
  resetBtn: {
    backgroundColor: Colors.reset,
    borderRadius: 10,
    paddingVertical: 10,
    paddingHorizontal: 16,
    minHeight: ResetButtonHeight,
    justifyContent: 'center',
    alignItems: 'center',
  },
  resetLabel: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: '800',
  },
  row2: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  stepText: {
    fontSize: FontSizes.stepIndicator,
    fontWeight: '800',
    color: '#A8C8E0',
  },
  listenBtn: {
    backgroundColor: Colors.listenBtn,
    borderRadius: 10,
    paddingVertical: 10,
    paddingHorizontal: 16,
    minHeight: ListenButtonHeight,
    justifyContent: 'center',
    alignItems: 'center',
  },
  listenBtnText: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: '800',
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
