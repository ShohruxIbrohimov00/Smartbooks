import { View } from "react-native";
import Svg, { Circle, Line, Path, Text as SvgText } from "react-native-svg";

import { colors } from "@/lib/theme";

/** y = ax² + bx + c grafigi: uchi va nollari belgilangan. */
export function Parabola({ a, b, c, size = 280 }: { a: number; b: number; c: number; size?: number }) {
  const x0 = -b / (2 * a);
  const y0 = a * x0 * x0 + b * x0 + c;
  const d = b * b - 4 * a * c;
  const roots = d >= 0 ? [(-b - Math.sqrt(d)) / (2 * a), (-b + Math.sqrt(d)) / (2 * a)] : [];

  // Ko'rinish oynasi: uch va nollar sig'adigan qilib
  const span = Math.max(4, ...roots.map((r) => Math.abs(r - x0) + 2));
  const xMin = x0 - span;
  const xMax = x0 + span;
  const ys = [0, y0, a * xMin * xMin + b * xMin + c];
  const yLo = Math.min(...ys, y0 - 1);
  const yHi = Math.max(...ys, y0 + 1);
  const yMin = a > 0 ? yLo - 1 : Math.max(yLo, y0 - 3 * span) - 1;
  const yMax = a > 0 ? Math.min(yHi, y0 + 3 * span) + 1 : yHi + 1;

  const sx = (x: number) => ((x - xMin) / (xMax - xMin)) * size;
  const sy = (y: number) => size - ((y - yMin) / (yMax - yMin)) * size;

  let path = "";
  for (let i = 0; i <= 80; i++) {
    const x = xMin + ((xMax - xMin) * i) / 80;
    const y = a * x * x + b * x + c;
    path += `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${sy(y).toFixed(1)} `;
  }

  const fmt = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(2));

  return (
    <View style={{ alignItems: "center" }} accessibilityLabel={`Parabola grafigi, uchi ${fmt(x0)}; ${fmt(y0)}`}>
      <Svg width={size} height={size}>
        {yMin < 0 && yMax > 0 && <Line x1={0} x2={size} y1={sy(0)} y2={sy(0)} stroke={colors.border} strokeWidth={1.5} />}
        {xMin < 0 && xMax > 0 && <Line x1={sx(0)} x2={sx(0)} y1={0} y2={size} stroke={colors.border} strokeWidth={1.5} />}
        <Line x1={sx(x0)} x2={sx(x0)} y1={0} y2={size} stroke={colors.primarySoft} strokeDasharray="4 4" />
        <Path d={path} stroke={colors.primary} strokeWidth={3} fill="none" />
        <Circle cx={sx(x0)} cy={sy(y0)} r={5} fill={colors.warn} />
        <SvgText x={sx(x0) + 8} y={sy(y0) + (a > 0 ? 16 : -8)} fontSize={12} fill={colors.text}>
          ({fmt(x0)}; {fmt(y0)})
        </SvgText>
        {roots.map((r) => (
          <Circle key={r} cx={sx(r)} cy={sy(0)} r={4.5} fill={colors.success} />
        ))}
      </Svg>
    </View>
  );
}
