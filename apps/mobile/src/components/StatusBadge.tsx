import { StyleSheet, Text, View } from "react-native";

import { colors } from "@/lib/theme";
import type { ProblemStatus } from "@/lib/types";

const MAP: Record<ProblemStatus, { label: string; fg: string; bg: string }> = {
  not_started: { label: "Boshlanmagan", fg: colors.muted, bg: colors.bg },
  in_progress: { label: "Davom etmoqda", fg: colors.primary, bg: colors.primarySoft },
  independent: { label: "✓ Mustaqil", fg: colors.success, bg: colors.successSoft },
  with_help: { label: "Yordam bilan", fg: colors.warn, bg: colors.warnSoft },
  shown: { label: "Ko'rsatildi", fg: colors.danger, bg: colors.dangerSoft },
};

export function StatusBadge({ status }: { status: ProblemStatus }) {
  const s = MAP[status];
  return (
    <View style={[styles.badge, { backgroundColor: s.bg }]}>
      <Text style={[styles.text, { color: s.fg }]}>{s.label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999 },
  text: { fontSize: 12, fontWeight: "600" },
});
