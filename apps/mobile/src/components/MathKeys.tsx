import { Pressable, StyleSheet, Text, View } from "react-native";

import { colors, radius, space } from "@/lib/theme";

const KEYS = ["−", "/", "√", "²", "(", ")", ";", "x"];

/** Telefon klaviaturasida yo'q belgilar uchun tezkor tugmalar. */
export function MathKeys({ onKey }: { onKey: (k: string) => void }) {
  return (
    <View style={styles.row}>
      {KEYS.map((k) => (
        <Pressable key={k} onPress={() => onKey(k === "−" ? "-" : k)} style={styles.key} accessibilityLabel={`${k} belgisi`}>
          <Text style={styles.text}>{k}</Text>
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", gap: space(2), marginTop: space(2) },
  key: {
    minWidth: 40,
    height: 40,
    borderRadius: radius.sm,
    backgroundColor: colors.primarySoft,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: space(2),
  },
  text: { fontSize: 18, color: colors.primary, fontWeight: "600" },
});
