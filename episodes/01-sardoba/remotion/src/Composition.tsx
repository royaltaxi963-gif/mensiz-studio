import React from "react";
import {
  AbsoluteFill,
  Composition,
  Easing,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Audio, Video } from "@remotion/media";
import { loadFont } from "@remotion/fonts";
import { BEATS, WORDS } from "./timing";

const fontFamily = "MontserratLocal";
loadFont({ family: fontFamily, url: staticFile("Montserrat.ttf"), weight: "100 900" });

const FPS = 24;
const DURATION = 1363;
const TURQ = "#19B7C9";
const SAND = "#FFC857";
const INK = "#10202A";
const f = (t: number) => Math.round(t * FPS);

// ---------- keywords highlighted in captions ----------
const KEY = new Set(
  [
    "qirq",
    "besh",
    "daraja",
    "muzdek",
    "o‘n",
    "birinchi",
    "asrda,",
    "ikki",
    "metr",
    "salqin.",
    "g‘ishtdan",
    "qorishma",
    "Zarafshondan",
    "gumbaz",
    "soya",
    "zinapoya",
    "muzlatgich",
    "Malik",
    "sardobasi.",
    "ming",
    "yilga",
  ].map((s) => s.toLowerCase()),
);

// ---------- caption: one word at a time, center ----------
const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  let idx = -1;
  for (let i = 0; i < WORDS.length; i++) {
    if (t >= WORDS[i].s - 0.03) idx = i;
  }
  if (idx < 0 || t >= BEATS.cta[0]) return null;
  const w = WORDS[idx];
  const next = WORDS[idx + 1];
  if (t > w.e + 0.45 && (!next || t < next.s)) return null;
  const local = frame - f(w.s);
  const pop = spring({ frame: local, fps: FPS, config: { damping: 12, stiffness: 220 } });
  const scale = interpolate(pop, [0, 1], [0.6, 1]);
  const isKey = KEY.has(w.w.toLowerCase());
  return (
    <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "center" }}>
      <div
        style={{
          marginTop: 700,
          fontFamily,
          fontWeight: 900,
          fontSize: isKey ? 104 : 92,
          color: isKey ? SAND : "#ffffff",
          transform: `scale(${scale})`,
          WebkitTextStroke: `14px ${INK}`,
          paintOrder: "stroke fill",
          textShadow: "0 10px 30px rgba(0,0,0,0.45)",
          letterSpacing: -1,
          textAlign: "center",
          padding: "0 60px",
        }}
      >
        {w.w}
      </div>
    </AbsoluteFill>
  );
};

// ---------- heading chip ----------
const Chip: React.FC<{ text: string; color?: string; top?: number; size?: number }> = ({
  text,
  color = TURQ,
  top = 300,
  size = 58,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const inP = spring({ frame, fps: FPS, config: { damping: 14 } });
  const out = interpolate(frame, [durationInFrames - 6, durationInFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div
        style={{
          marginTop: top,
          transform: `translateY(${interpolate(inP, [0, 1], [-60, 0])}px) scale(${interpolate(inP, [0, 1], [0.8, 1])})`,
          opacity: Math.min(inP, out),
          background: color,
          color: "#fff",
          fontFamily,
          fontWeight: 900,
          fontSize: size,
          padding: "18px 44px",
          borderRadius: 999,
          letterSpacing: 2,
          boxShadow: "0 14px 40px rgba(0,0,0,0.35)",
          border: "5px solid rgba(255,255,255,0.85)",
          whiteSpace: "nowrap",
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};

// ---------- thermometer for hook ----------
const Heat: React.FC = () => {
  const frame = useCurrentFrame();
  const p = spring({ frame, fps: FPS, config: { damping: 10 } });
  const shake = Math.sin(frame * 1.7) * 4;
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div
        style={{
          marginTop: 300,
          fontFamily,
          fontWeight: 900,
          fontSize: 170,
          color: "#FF4D2E",
          WebkitTextStroke: `12px #fff`,
          paintOrder: "stroke fill",
          transform: `scale(${p}) rotate(${shake * 0.4}deg)`,
          textShadow: "0 0 60px rgba(255,90,40,0.7)",
        }}
      >
        +45°C
      </div>
    </AbsoluteFill>
  );
};

// ---------- brand + progress ----------
const Brand: React.FC = () => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, f(BEATS.final[0] + 2)], [0, 1], {
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: 70, left: 60, right: 60, height: 14, borderRadius: 8, background: "rgba(16,32,42,0.35)" }}>
        <div style={{ width: `${progress * 100}%`, height: "100%", borderRadius: 8, background: `linear-gradient(90deg, ${SAND}, ${TURQ})` }} />
      </div>
      <div
        style={{
          position: "absolute",
          top: 104,
          left: 60,
          fontFamily,
          fontWeight: 800,
          fontSize: 34,
          color: "#fff",
          letterSpacing: 3,
          textShadow: "0 3px 12px rgba(0,0,0,0.5)",
        }}
      >
        BOBOLAR MUHANDISLIGI <span style={{ color: SAND }}>#1</span>
      </div>
      <div
        style={{
          position: "absolute",
          bottom: 210,
          width: "100%",
          textAlign: "center",
          fontFamily,
          fontWeight: 700,
          fontSize: 32,
          color: "rgba(255,255,255,0.8)",
          textShadow: "0 3px 10px rgba(0,0,0,0.6)",
        }}
      >
        @mensiz_im
      </div>
    </AbsoluteFill>
  );
};

// ---------- final title card ----------
const TitleCard: React.FC = () => {
  const frame = useCurrentFrame();
  const p = spring({ frame, fps: FPS, config: { damping: 15 } });
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div
        style={{
          marginTop: 250,
          transform: `scale(${interpolate(p, [0, 1], [0.7, 1])})`,
          opacity: p,
          background: "rgba(16,32,42,0.82)",
          borderRadius: 36,
          padding: "34px 60px",
          textAlign: "center",
          border: `5px solid ${TURQ}`,
          boxShadow: "0 20px 60px rgba(0,0,0,0.4)",
        }}
      >
        <div style={{ fontFamily, fontWeight: 900, fontSize: 76, color: "#fff", letterSpacing: 2 }}>MALIK SARDOBASI</div>
        <div style={{ fontFamily, fontWeight: 700, fontSize: 40, color: SAND, marginTop: 8 }}>XI asr · Navoiy viloyati</div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- CTA end card ----------
const CTA: React.FC = () => {
  const frame = useCurrentFrame();
  const bg = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const opts = ["Karez", "Kalon minorasi", "Samarqand qog‘ozi"];
  return (
    <AbsoluteFill style={{ background: `rgba(16,32,42,${0.62 * bg})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ fontFamily, fontWeight: 900, fontSize: 84, color: "#fff", opacity: bg, textAlign: "center" }}>
        Keyingi qism?
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 26, marginTop: 50, alignItems: "center" }}>
        {opts.map((o, i) => {
          const p = spring({ frame: frame - 6 - i * 5, fps: FPS, config: { damping: 13 } });
          return (
            <div
              key={o}
              style={{
                fontFamily,
                fontWeight: 800,
                fontSize: 54,
                color: INK,
                background: i === 0 ? SAND : "#fff",
                padding: "20px 56px",
                borderRadius: 999,
                transform: `scale(${p})`,
                boxShadow: "0 12px 30px rgba(0,0,0,0.35)",
              }}
            >
              {o}
            </div>
          );
        })}
      </div>
      <div
        style={{
          marginTop: 60,
          fontFamily,
          fontWeight: 800,
          fontSize: 50,
          color: TURQ,
          opacity: interpolate(frame, [22, 30], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
          transform: `translateY(${Math.sin(frame / 4) * 8}px)`,
        }}
      >
        Izohga yozing 👇
      </div>
    </AbsoluteFill>
  );
};

// ---------- sound effects timeline (mirrors Blender timings) ----------
const Sfx: React.FC = () => {
  const [ws, we] = BEATS.wall;
  const [cs] = BEATS.canal;
  const [dms, dme] = BEATS.dome;
  const [ss] = BEATS.stairs;
  const [fs] = BEATS.final;
  const span = (we - ws) * 0.62;
  const bricks = Array.from({ length: 20 }, (_, k) => ws + 0.3 + (span * k) / 20 + 0.3);
  const d0 = dms + (dme - dms) * 0.32;
  const d1 = dme - 0.8;
  const domes = Array.from({ length: 14 }, (_, k) => d0 + ((d1 - d0) * k) / 14 + 0.35);
  const whooshes = [BEATS.road[0], BEATS.dig[0], BEATS.wall[0], BEATS.canal[0], BEATS.dome[0], BEATS.stairs[0], BEATS.final[0]];
  return (
    <>
      <Audio src={staticFile("wind.mp3")} volume={0.35} />
      {whooshes.map((t, i) => (
        <Sequence key={"w" + i} from={f(t - 0.25)} layout="none">
          <Audio src={staticFile("whoosh.mp3")} volume={0.35} />
        </Sequence>
      ))}
      <Sequence from={f(BEATS.dig[0] + 0.3)} layout="none">
        <Audio src={staticFile("dig.mp3")} volume={0.5} />
      </Sequence>
      {bricks.filter((_, i) => i % 2 === 0).map((t, i) => (
        <Sequence key={"b" + i} from={f(t)} layout="none">
          <Audio src={staticFile("brick.mp3")} volume={0.35} />
        </Sequence>
      ))}
      {domes.filter((_, i) => i % 2 === 0).map((t, i) => (
        <Sequence key={"d" + i} from={f(t)} layout="none">
          <Audio src={staticFile("brick.mp3")} volume={0.3} />
        </Sequence>
      ))}
      <Sequence from={f(cs + 1.3)} layout="none">
        <Audio src={staticFile("water.mp3")} volume={0.55} />
      </Sequence>
      <Sequence from={f(ss)} layout="none">
        <Audio src={staticFile("stone.mp3")} volume={0.45} />
      </Sequence>
      <Sequence from={f(fs)} layout="none">
        <Audio src={staticFile("ding.mp3")} volume={0.55} />
      </Sequence>
      <Sequence from={f(BEATS.cta[0])} layout="none">
        <Audio src={staticFile("pop.mp3")} volume={0.6} />
      </Sequence>
    </>
  );
};

const seq = (a: number, b: number) => ({ from: f(a), durationInFrames: Math.max(1, f(b) - f(a)) });

export const MyComponent: React.FC = () => {
  const frame = useCurrentFrame();
  const musicVol = interpolate(frame, [0, 12, DURATION - 30, DURATION], [0, 0.16, 0.16, 0], {
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.ease),
  });
  return (
    <AbsoluteFill style={{ background: INK }}>
      <Video src={staticFile("scene.mp4")} style={{ width: "100%", height: "100%", objectFit: "cover" }} muted />
      <Audio src={staticFile("voice.mp3")} volume={1} />
      <Audio src={staticFile("music.mp3")} volume={musicVol} />
      <Sfx />

      <Sequence {...seq(2.8, 6.4)}>
        <Heat />
      </Sequence>
      <Sequence {...seq(6.6, BEATS.hook[1])}>
        <Chip text="MUZDEK SUV?" />
      </Sequence>
      <Sequence {...seq(BEATS.road[0], BEATS.road[1])}>
        <Chip text="XI ASR · KARVON YO‘LI" color="#C8642D" />
      </Sequence>
      <Sequence {...seq(BEATS.dig[0] + 0.3, BEATS.dig[1])}>
        <Chip text="12 METR CHUQUR" />
      </Sequence>
      <Sequence {...seq(BEATS.wall[0] + 1.5, BEATS.wall[1])}>
        <Chip text="PISHIQ G‘ISHT DEVOR" color="#C8642D" />
      </Sequence>
      <Sequence {...seq(BEATS.canal[0], BEATS.canal[1] + 0.4)}>
        <Chip text="YER OSTI KANALI" />
      </Sequence>
      <Sequence {...seq(BEATS.dome[0] + 3.2, BEATS.dome[1])}>
        <Chip text="GUMBAZ = SOYA" color="#C8642D" />
      </Sequence>
      <Sequence {...seq(BEATS.stairs[0], BEATS.stairs[1] + 0.3)}>
        <Chip text="ZINAPOYA" />
      </Sequence>
      <Sequence {...seq(BEATS.final[0] + 3.0, BEATS.cta[0])}>
        <TitleCard />
      </Sequence>

      <Captions />
      <Brand />
      <Sequence from={f(BEATS.cta[0])}>
        <CTA />
      </Sequence>
    </AbsoluteFill>
  );
};

export const MyComposition = () => {
  return (
    <Composition
      id="Sardoba"
      component={MyComponent}
      durationInFrames={DURATION}
      fps={FPS}
      width={1080}
      height={1920}
    />
  );
};
