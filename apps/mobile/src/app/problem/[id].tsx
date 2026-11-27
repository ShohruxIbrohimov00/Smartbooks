import { router, Stack, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type ScrollViewInstance,
} from "react-native";

import { MathKeys } from "@/components/MathKeys";
import { Parabola } from "@/components/Parabola";
import { Button, Card, ErrorText, Loading } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { colors, radius, space } from "@/lib/theme";
import type { SessionState } from "@/lib/types";

const HINT_STYLE = [
  null,
  { bg: colors.primarySoft, fg: colors.primary, icon: "🧭" },
  { bg: colors.warnSoft, fg: colors.warn, icon: "📐" },
];

export default function ProblemScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [s, setS] = useState<SessionState | null>(null);
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [blocked, setBlocked] = useState<string | null>(null);
  const [wait, setWait] = useState(0);
  const scroll = useRef<ScrollViewInstance>(null);

  const apply = useCallback((next: SessionState) => {
    setS(next);
    setWait(next.help_wait_seconds);
    setError(null);
    if (next.event?.type === "correct" || next.event?.type === "revealed") setAnswer("");
  }, []);

  useEffect(() => {
    setS(null);
    setBlocked(null);
    api
      .startProblem(Number(id))
      .then(apply)
      .catch((e) => setBlocked(e instanceof ApiError ? e.message : "Xatolik"));
  }, [id, apply]);

  // "Topa olmadim" uchun teskari sanoq
  useEffect(() => {
    if (wait <= 0) return;
    const t = setTimeout(() => setWait((w) => w - 1), 1000);
    return () => clearTimeout(t);
  }, [wait]);

  const run = async (fn: () => Promise<SessionState>) => {
    setBusy(true);
    try {
      apply(await fn());
      setTimeout(() => scroll.current?.scrollToEnd({ animated: true }), 50);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Xatolik");
    } finally {
      setBusy(false);
    }
  };

  if (blocked) {
    return (
      <View style={styles.wrap}>
        <Card>
          <Text style={styles.blockedTitle}>🔒 Bugungi limit</Text>
          <Text style={styles.body}>{blocked}</Text>
          <Button title="Orqaga" variant="secondary" onPress={() => router.back()} style={{ marginTop: space(4) }} />
        </Card>
      </View>
    );
  }
  if (!s) return <Loading />;

  const ev = s.event;
  const step = s.step;
  const submit = () => answer.trim() && run(() => api.answer(s.session_id, answer.trim()));
  const helpDisabled = !s.can_ask_help || wait > 0;

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <Stack.Screen options={{ title: `${s.problem.number}-misol` }} />
      <ScrollView ref={scroll} contentContainerStyle={styles.wrap} keyboardShouldPersistTaps="handled">
        <Card style={{ marginBottom: space(3) }}>
          <Text style={styles.kind}>{s.problem.kind === "example" ? "NAMUNA MISOL" : "MUSTAQIL MISOL"}</Text>
          <Text style={styles.statement}>{s.problem.statement}</Text>
        </Card>

        {ev?.type === "revealed" && (
          <Card style={{ ...styles.event, backgroundColor: colors.dangerSoft, borderColor: colors.dangerSoft }}>
            <Text style={styles.eventTitle}>👀 {ev.message}</Text>
            {ev.worked_solution ? <Text style={styles.solution}>{ev.worked_solution}</Text> : null}
          </Card>
        )}
        {ev?.type === "correct" && (
          <Card style={{ ...styles.event, backgroundColor: colors.successSoft, borderColor: colors.successSoft }}>
            <Text style={[styles.eventTitle, { color: colors.success }]}>{ev.message}</Text>
            {ev.explanation ? <Text style={styles.body}>{ev.explanation}</Text> : null}
          </Card>
        )}

        {step ? (
          <Card>
            <View style={styles.progressRow}>
              {Array.from({ length: step.total }).map((_, i) => (
                <View
                  key={i}
                  style={[
                    styles.dot,
                    i < step.index && { backgroundColor: colors.success },
                    i === step.index && { backgroundColor: colors.primary },
                  ]}
                />
              ))}
            </View>
            <Text style={styles.stepNo}>
              {step.index + 1}-bosqich / {step.total}
            </Text>
            <Text style={styles.prompt}>{step.prompt}</Text>

            {s.hints.map((h) => {
              const st = HINT_STYLE[h.level]!;
              return (
                <View key={h.level} style={[styles.hint, { backgroundColor: st.bg }]}>
                  <Text style={[styles.hintTitle, { color: st.fg }]}>
                    {st.icon} {h.level}-yordam · {h.title}
                  </Text>
                  <Text style={styles.body}>{h.text}</Text>
                </View>
              );
            })}

            {ev?.type === "wrong" || ev?.type === "invalid" ? (
              <Text style={styles.wrong}>✗ {ev.message}</Text>
            ) : null}

            {step.answer_kind === "choice" && step.choices ? (
              <View style={{ gap: space(2), marginTop: space(3) }}>
                {step.choices.map((c) => (
                  <Button key={c} title={c} variant="secondary" loading={busy} onPress={() => run(() => api.answer(s.session_id, c))} />
                ))}
              </View>
            ) : (
              <>
                <View style={styles.inputRow}>
                  {step.answer_label ? <Text style={styles.label}>{step.answer_label}</Text> : null}
                  <TextInput
                    style={styles.input}
                    value={answer}
                    onChangeText={setAnswer}
                    placeholder="Javobing"
                    autoCapitalize="none"
                    autoCorrect={false}
                    keyboardType={step.answer_kind === "number" ? "numbers-and-punctuation" : "default"}
                    onSubmitEditing={submit}
                    returnKeyType="done"
                  />
                </View>
                <MathKeys onKey={(k) => setAnswer((a) => a + k)} />
                <Button title="✓ Topdim" onPress={submit} loading={busy} disabled={!answer.trim()} style={{ marginTop: space(4) }} />
              </>
            )}

            <Pressable
              onPress={() => run(() => api.help(s.session_id))}
              disabled={helpDisabled || busy}
              style={[styles.helpBtn, (helpDisabled || busy) && { opacity: 0.45 }]}
              accessibilityRole="button"
            >
              <Text style={styles.helpText}>
                {s.hint_level >= s.max_hint_level
                  ? "Yordamlar tugadi — o'zing urinib ko'r 💪"
                  : wait > 0
                    ? `🤔 Topa olmadim (avval urinib ko'r · ${wait})`
                    : s.hint_level + 1 === 3
                      ? "🤔 Topa olmadim — ko'rsatib ber"
                      : "🤔 Topa olmadim"}
              </Text>
            </Pressable>
            <ErrorText message={error} />
          </Card>
        ) : (
          s.summary && (
            <Card>
              <Text style={styles.doneTitle}>
                {s.summary.outcome === "independent" ? "🏆 Zo'r! Mustaqil yechding" : "🎉 Misol yechildi"}
              </Text>
              {s.summary.visualization?.template === "parabola" && <Parabola {...s.summary.visualization.params} />}
              <Text style={styles.body}>
                Mustaqil: {s.summary.independent} · Yordam bilan: {s.summary.with_hint} · Ko'rsatildi: {s.summary.revealed}
              </Text>
              {s.summary.twin_problem ? (
                <>
                  <Text style={[styles.body, { marginTop: space(4) }]}>
                    Endi shunga o'xshash{" "}
                    <Text style={{ fontWeight: "700" }}>
                      {s.summary.twin_problem.number}-misolni
                      {s.summary.twin_problem.page ? ` (${s.summary.twin_problem.page}-bet)` : ""}
                    </Text>{" "}
                    o'zing ishla. U yerda to'liq ko'rsatish bo'lmaydi.
                  </Text>
                  <Button
                    title={`${s.summary.twin_problem.number}-misolga o'tish →`}
                    onPress={() => router.replace({ pathname: "/problem/[id]", params: { id: s.summary!.twin_problem!.id } })}
                    style={{ marginTop: space(3) }}
                  />
                </>
              ) : null}
              <Button title="Kitobga qaytish" variant="ghost" onPress={() => router.back()} style={{ marginTop: space(2) }} />
            </Card>
          )
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  wrap: { padding: space(4), maxWidth: 720, width: "100%", alignSelf: "center" },
  kind: { fontSize: 11, fontWeight: "700", letterSpacing: 1, color: colors.muted, marginBottom: space(1) },
  statement: { fontSize: 17, lineHeight: 24, color: colors.text },
  event: { marginBottom: space(3) },
  eventTitle: { fontSize: 16, fontWeight: "700", color: colors.text },
  solution: { fontSize: 16, lineHeight: 24, marginTop: space(2), color: colors.text, fontFamily: Platform.select({ ios: "Menlo", default: "monospace" }) },
  progressRow: { flexDirection: "row", gap: 6, marginBottom: space(3) },
  dot: { flex: 1, height: 6, borderRadius: 3, backgroundColor: colors.border },
  stepNo: { fontSize: 13, color: colors.muted, fontWeight: "600" },
  prompt: { fontSize: 19, lineHeight: 26, fontWeight: "600", color: colors.text, marginTop: space(1), marginBottom: space(2) },
  hint: { borderRadius: radius.md, padding: space(3), marginTop: space(3) },
  hintTitle: { fontSize: 13, fontWeight: "700", marginBottom: space(1) },
  body: { fontSize: 15, lineHeight: 22, color: colors.text },
  wrong: { color: colors.danger, fontSize: 15, marginTop: space(3), fontWeight: "600" },
  inputRow: { flexDirection: "row", alignItems: "center", gap: space(2), marginTop: space(4) },
  label: { fontSize: 18, fontWeight: "600", color: colors.text, flexShrink: 0 },
  input: {
    flex: 1,
    minWidth: 0,
    height: 52,
    borderWidth: 1.5,
    borderColor: colors.border,
    borderRadius: radius.md,
    paddingHorizontal: space(3),
    fontSize: 20,
    backgroundColor: colors.bg,
  },
  helpBtn: { marginTop: space(3), minHeight: 48, alignItems: "center", justifyContent: "center", borderRadius: radius.md },
  helpText: { color: colors.warn, fontSize: 15, fontWeight: "700" },
  blockedTitle: { fontSize: 20, fontWeight: "800", marginBottom: space(2), color: colors.text },
  doneTitle: { fontSize: 22, fontWeight: "800", color: colors.text, marginBottom: space(2) },
});
