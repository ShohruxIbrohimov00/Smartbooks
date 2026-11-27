import { Link, Redirect, Stack, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from "react-native";

import { Card, ErrorText, Loading } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { colors, space } from "@/lib/theme";
import type { Book } from "@/lib/types";

export default function HomeScreen() {
  const { user, loading } = useAuth();
  const [books, setBooks] = useState<Book[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setError(null);
      setBooks(await api.books());
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Xatolik");
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      if (user) load();
    }, [user, load]),
  );

  if (loading) return <Loading />;
  if (!user) return <Redirect href="/login" />;

  return (
    <>
      <Stack.Screen
        options={{
          headerRight: () => (
            <Link href="/profile" asChild>
              <Pressable hitSlop={12} accessibilityLabel="Natijalarim">
                <Text style={{ fontSize: 22 }}>👤</Text>
              </Pressable>
            </Link>
          ),
        }}
      />
      <FlatList
        contentContainerStyle={styles.list}
        data={books ?? []}
        keyExtractor={(b) => String(b.id)}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={async () => {
              setRefreshing(true);
              await load();
              setRefreshing(false);
            }}
          />
        }
        ListHeaderComponent={
          <View style={{ marginBottom: space(4) }}>
            <Text style={styles.hello}>Salom, {user.full_name.split(" ")[0]}! 👋</Text>
            <Text style={styles.sub}>Bugun qaysi kitob bilan ishlaymiz?</Text>
            <ErrorText message={error} />
          </View>
        }
        ListEmptyComponent={books === null ? <Loading /> : <Text style={styles.sub}>Hozircha kitoblar yo'q</Text>}
        renderItem={({ item }) => (
          <Link href={{ pathname: "/book/[id]", params: { id: item.id } }} asChild>
            <Pressable>
              <Card style={styles.book}>
                <Text style={styles.cover}>📗</Text>
                <View style={{ flex: 1 }}>
                  <Text style={styles.title}>{item.title}</Text>
                  <Text style={styles.meta}>
                    {item.grade ? `${item.grade}-sinf · ` : ""}
                    {item.display_mode === "pdf" ? "PDF kitob" : "Raqamli kitob"}
                  </Text>
                </View>
                <Text style={styles.chev}>›</Text>
              </Card>
            </Pressable>
          </Link>
        )}
      />
    </>
  );
}

const styles = StyleSheet.create({
  list: { padding: space(4), maxWidth: 720, width: "100%", alignSelf: "center" },
  hello: { fontSize: 24, fontWeight: "800", color: colors.text },
  sub: { fontSize: 15, color: colors.muted, marginTop: space(1) },
  book: { flexDirection: "row", alignItems: "center", gap: space(3), marginBottom: space(3) },
  cover: { fontSize: 36 },
  title: { fontSize: 17, fontWeight: "700", color: colors.text },
  meta: { fontSize: 13, color: colors.muted, marginTop: 2 },
  chev: { fontSize: 28, color: colors.muted },
});
