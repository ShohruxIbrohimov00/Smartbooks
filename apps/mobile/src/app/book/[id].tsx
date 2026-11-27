import { Link, Stack, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { StatusBadge } from "@/components/StatusBadge";
import { Card, ErrorText, Loading } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { colors, radius, space } from "@/lib/theme";
import type { BookDetail, ProblemItem } from "@/lib/types";

function ProblemRow({ p }: { p: ProblemItem }) {
  return (
    <Link href={{ pathname: "/problem/[id]", params: { id: p.id } }} asChild>
      <Pressable style={({ pressed }) => [styles.row, pressed && { backgroundColor: colors.bg }]}>
        <View style={{ flex: 1 }}>
          <Text style={styles.rowTitle}>
            {p.number}-misol{p.kind === "example" ? "  · namuna" : ""}
          </Text>
          {p.page ? <Text style={styles.rowMeta}>{p.page}-bet</Text> : null}
        </View>
        <StatusBadge status={p.my_status} />
      </Pressable>
    </Link>
  );
}

export default function BookScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [book, setBook] = useState<BookDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [openTheory, setOpenTheory] = useState<number | null>(null);

  useFocusEffect(
    useCallback(() => {
      api
        .book(Number(id))
        .then(setBook)
        .catch((e) => setError(e instanceof ApiError ? e.message : "Xatolik"));
    }, [id]),
  );

  if (error) return <ErrorText message={error} />;
  if (!book) return <Loading />;

  return (
    <ScrollView contentContainerStyle={styles.wrap}>
      <Stack.Screen options={{ title: book.title }} />
      {book.display_mode === "digital" && (
        <Text style={styles.note}>📖 Qog'oz darslikni yoningizda oching: misol raqamlari kitobdagi bilan bir xil.</Text>
      )}
      {book.topics.map((t) => (
        <Card key={t.id} style={{ marginBottom: space(4), padding: 0 }}>
          <View style={styles.topicHead}>
            <Text style={styles.topicTitle}>{t.title}</Text>
            {t.theory ? (
              <Pressable onPress={() => setOpenTheory(openTheory === t.id ? null : t.id)} hitSlop={8}>
                <Text style={styles.link}>{openTheory === t.id ? "Yopish" : "Qisqa nazariya"}</Text>
              </Pressable>
            ) : null}
          </View>
          {openTheory === t.id && t.theory ? <Text style={styles.theory}>{t.theory}</Text> : null}
          {t.problems.map((p) => (
            <ProblemRow key={p.id} p={p} />
          ))}
        </Card>
      ))}
      {book.other_problems.length > 0 && (
        <Card style={{ padding: 0 }}>
          {book.other_problems.map((p) => (
            <ProblemRow key={p.id} p={p} />
          ))}
        </Card>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  wrap: { padding: space(4), maxWidth: 720, width: "100%", alignSelf: "center" },
  note: {
    fontSize: 14,
    color: colors.text,
    backgroundColor: colors.primarySoft,
    padding: space(3),
    borderRadius: radius.md,
    marginBottom: space(4),
  },
  topicHead: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", padding: space(4) },
  topicTitle: { fontSize: 18, fontWeight: "700", color: colors.text, flex: 1 },
  link: { color: colors.primary, fontWeight: "600" },
  theory: {
    fontSize: 15,
    lineHeight: 22,
    color: colors.text,
    paddingHorizontal: space(4),
    paddingBottom: space(4),
  },
  row: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: space(4),
    paddingVertical: space(3),
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  rowTitle: { fontSize: 16, fontWeight: "600", color: colors.text },
  rowMeta: { fontSize: 13, color: colors.muted, marginTop: 2 },
});
