import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";

import { AuthProvider } from "@/lib/auth";
import { colors } from "@/lib/theme";

export default function RootLayout() {
  return (
    <AuthProvider>
      <StatusBar style="dark" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: colors.card },
          headerTintColor: colors.text,
          headerTitleStyle: { fontWeight: "700" },
          contentStyle: { backgroundColor: colors.bg },
        }}
      >
        <Stack.Screen name="index" options={{ title: "SmartBooks" }} />
        <Stack.Screen name="login" options={{ title: "Kirish", headerBackVisible: false }} />
        <Stack.Screen name="book/[id]" options={{ title: "Kitob" }} />
        <Stack.Screen name="problem/[id]" options={{ title: "Misol" }} />
        <Stack.Screen name="profile" options={{ title: "Mening natijalarim" }} />
      </Stack>
    </AuthProvider>
  );
}
