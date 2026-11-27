import { Redirect } from "expo-router";
import { useState } from "react";
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { Button, Card, ErrorText } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { colors, radius, space } from "@/lib/theme";

export default function LoginScreen() {
  const { user, login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Redirect href="/" />;

  const submit = async () => {
    setError(null);
    setBusy(true);
    const cleanPhone = phone.replace(/[^0-9]/g, "");
    try {
      if (mode === "login") await login(cleanPhone, password);
      else await register({ phone: cleanPhone, full_name: name.trim(), password });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Xatolik yuz berdi");
    } finally {
      setBusy(false);
    }
  };

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <ScrollView contentContainerStyle={styles.wrap} keyboardShouldPersistTaps="handled">
        <Text style={styles.logo}>📘 SmartBooks</Text>
        <Text style={styles.tagline}>Har bir misol — kichik qadamlar bilan</Text>
        <Card>
          {mode === "register" && (
            <TextInput style={styles.input} placeholder="Ism familiya" value={name} onChangeText={setName} />
          )}
          <TextInput
            style={styles.input}
            placeholder="Telefon: 998901234567"
            keyboardType="phone-pad"
            value={phone}
            onChangeText={setPhone}
            autoComplete="tel"
          />
          <TextInput
            style={styles.input}
            placeholder="Parol"
            secureTextEntry
            value={password}
            onChangeText={setPassword}
            onSubmitEditing={submit}
          />
          <ErrorText message={error} />
          <Button
            title={mode === "login" ? "Kirish" : "Ro'yxatdan o'tish"}
            onPress={submit}
            loading={busy}
            disabled={!phone || password.length < 6 || (mode === "register" && name.trim().length < 2)}
            style={{ marginTop: space(3) }}
          />
          <Pressable onPress={() => setMode(mode === "login" ? "register" : "login")} style={styles.switch}>
            <Text style={styles.switchText}>
              {mode === "login" ? "Hisobingiz yo'qmi? Ro'yxatdan o'ting" : "Hisobingiz bormi? Kiring"}
            </Text>
          </Pressable>
        </Card>
        <View style={{ height: space(8) }} />
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  wrap: { padding: space(4), paddingTop: space(12), maxWidth: 480, width: "100%", alignSelf: "center" },
  logo: { fontSize: 32, fontWeight: "800", textAlign: "center", color: colors.text },
  tagline: { fontSize: 15, color: colors.muted, textAlign: "center", marginTop: space(2), marginBottom: space(6) },
  input: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    paddingHorizontal: space(3),
    height: 48,
    fontSize: 16,
    marginBottom: space(3),
    backgroundColor: colors.bg,
  },
  switch: { marginTop: space(4), alignItems: "center" },
  switchText: { color: colors.primary, fontSize: 14, fontWeight: "600" },
});
