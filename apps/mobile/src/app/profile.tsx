import { useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";

import { Button, Card, ErrorText, Loading } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { colors, space } from "@/lib/theme";
import type { Progress } from "@/lib/types";

function Bar({ value }: { value: number }) {
  const color = value >= 0.75 ? colors.success : value >= 0.5 ? colors.warn : colors.danger;
  return (
    <View style={styles.barBg}>
      <View style={[styles.barFill, { width: `${Math.round(value * 100)}%`, backgroundColor: color }]} />
    </View>
  );
}

export default function ProfileScreen() {
  const { user, logout } = useAuth();
  const [p, setP] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);

  useFocusEffect(
    useCallback(() => {
      api
        .progress()
        .then(setP)
        .catch((e) => setError(e instanceof ApiError ? e.message : "Xatolik"));
    }, []),
  );

  if (error) return <ErrorText message={error} />;
  if (!p) return <Loading />;

  return (
    <ScrollView contentContainerStyle={styles.wrap}>
      <Text style={styles.name}>{user?.full_name}</Text>

      <Card style={{ marginBottom: space(4) }}>
        <Text style={styles.h}>Yechilgan misollar</Text>
        <View style={styles.stats}>
          <Stat n={p.solved.independent} label="Mustaqil" color={colors.success} />
          <Stat n={p.solved.with_help} label="Yordam bilan" color={colors.warn} />
          <Stat n={p.solved.shown} label="Ko'rsatildi" color={colors.danger} />
        </View>
      </Card>

      {p.weak_spots.length > 0 && (
        <Card style={{ marginBottom: space(4) }}>
          <Text style={styles.h}>🎯 Kuchsiz joylarim</Text>
          {p.weak_spots.map((w) => (
            <View key={w.skill.code} style={{ marginTop: space(3) }}>
              <Text style={styles.skill}>{w.skill.name}</Text>
              <Bar value={w.mastery} />
              {w.root_causes.length > 0 && (
                <Text style={styles.root}>
                  Sababi bo'lishi mumkin: {w.root_causes.map((r) => `${r.name}${r.grade ? ` (${r.grade}-sinf)` : ""}`).join(", ")}
                </Text>
              )}
            </View>
          ))}
        </Card>
      )}

      <Card style={{ marginBottom: space(4) }}>
        <Text style={styles.h}>Ko'nikmalar</Text>
        {p.skills.length === 0 ? <Text style={styles.root}>Hali ma'lumot yo'q — birinchi misolni yech!</Text> : null}
        {p.skills.map((s) => (
          <View key={s.code} style={{ marginTop: space(3) }}>
            <Text style={styles.skill}>
              {s.name} · {Math.round(s.mastery * 100)}%
            </Text>
            <Bar value={s.mastery} />
          </View>
        ))}
      </Card>

      <Button title="Chiqish" variant="ghost" onPress={logout} />
    </ScrollView>
  );
}

function Stat({ n, label, color }: { n: number; label: string; color: string }) {
  return (
    <View style={{ alignItems: "center", flex: 1 }}>
      <Text style={{ fontSize: 28, fontWeight: "800", color }}>{n}</Text>
      <Text style={{ fontSize: 12, color: colors.muted }}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { padding: space(4), maxWidth: 720, width: "100%", alignSelf: "center" },
  name: { fontSize: 22, fontWeight: "800", color: colors.text, marginBottom: space(4) },
  h: { fontSize: 16, fontWeight: "700", color: colors.text },
  stats: { flexDirection: "row", marginTop: space(3) },
  skill: { fontSize: 14, color: colors.text, marginBottom: space(1) },
  root: { fontSize: 13, color: colors.muted, marginTop: space(1) },
  barBg: { height: 8, borderRadius: 4, backgroundColor: colors.border, overflow: "hidden" },
  barFill: { height: 8, borderRadius: 4 },
});
