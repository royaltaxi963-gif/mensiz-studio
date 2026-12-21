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
const DURATION = 1021;
const C = (BEATS.hook[1] + BEATS.found[0]) / 2;
const SLIDE = 5.6;
const TURQ = "#19B7C9";
const SAND = "#FFC857";
const INK = "#10202A";
const f = (t: number) => Math.round(t * FPS);

// ---------- keywords highlighted in captions ----------
const KEY = new Set(
  ["to‘qqiz","yuz","yildan","zilzilalar","ichida.","bako","ikki","yil","toshdek","o‘n","uch","metr","topilmagan.","pishiq","g‘isht","keng,","tor","ganch","kuli","bir","besh","aylanma","zina","qirq","olti","metr.","kalon","minorasi.","mayoq."].map((s) => s.toLowerCase()),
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
  const shake = 0;
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div
        style={{
          marginTop: 300,
          fontFamily,
          fontWeight: 900,
          fontSize: 150,
          color: SAND,
          WebkitTextStroke: `14px ${INK}`,
          paintOrder: "stroke fill",
          transform: `scale(${p}) rotate(${shake * 0.4}deg)`,
          textShadow: "0 0 60px rgba(255,200,87,0.6)",
        }}
      >
        ≈900 YIL
      </div>
    </AbsoluteFill>
  );
};

const Heat2: React.FC = () => {
  const frame = useCurrentFrame();
  const p = spring({ frame, fps: FPS, config: { damping: 10 } });
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ marginTop: 300, fontFamily, fontWeight: 900, fontSize: 150, color: SAND, WebkitTextStroke: `14px ${INK}`, paintOrder: "stroke fill", transform: `scale(${p})` }}>
        46 METR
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
        BOBOLAR MUHANDISLIGI <span style={{ color: SAND }}>#2</span>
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
        <div style={{ fontFamily, fontWeight: 900, fontSize: 76, color: "#fff", letterSpacing: 2 }}>KALON MINORASI</div>
        <div style={{ fontFamily, fontWeight: 700, fontSize: 40, color: SAND, marginTop: 8 }}>1127-yil · Buxoro</div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- CTA end card ----------
const CTA: React.FC = () => {
  const frame = useCurrentFrame();
  const bg = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const opts = ["Karez", "Samarqand qog‘ozi", "Ulug‘bek rasadxonasi"];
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
  const [rs, re] = BEATS.rise;
  const t0 = rs + 0.2, t1 = re - 0.3;
  const bands = Array.from({ length: 16 }, (_, k) => t0 + ((t1 - t0) * k) / 16 + 0.3);
  const found = Array.from({ length: 5 }, (_, k) => BEATS.found[0] + 2.2 + k * 0.45 + 0.35);
  const top = Array.from({ length: 13 }, (_, k) => BEATS.mortar[0] + 0.1 + k * 0.17 + 0.28);
  const whooshes = [BEATS.deep[0], BEATS.rise[0], BEATS.mortar[0] + 2.4, BEATS.stairs[0], BEATS.final[0]];
  const snd = (name: string, t: number, v: number, key: string) => (
    <Sequence key={key} from={Math.max(0, f(t))} layout="none">
      <Audio src={staticFile(name)} volume={v} />
    </Sequence>
  );
  return (
    <>
      <Audio src={staticFile("wind.mp3")} volume={0.25} />
      {snd("slide.mp3", SLIDE - 0.1, 0.7, "sl")}
      {snd("rewind.mp3", C - 0.45, 0.6, "rw")}
      {snd("dig.mp3", BEATS.found[0] + 0.4, 0.45, "dg")}
      {found.map((t, i) => snd("brick.mp3", t, 0.45, "f" + i))}
      {snd("clock.mp3", 10.4, 0.5, "ck")}
      {whooshes.map((t, i) => snd("whoosh.mp3", t - 0.25, 0.35, "w" + i))}
      {bands.filter((_, i) => i % 2 === 0).map((t, i) => snd("brick.mp3", t, 0.35, "b" + i))}
      {top.filter((_, i) => i % 3 === 0).map((t, i) => snd("brick.mp3", t, 0.3, "t" + i))}
      {snd("rumble.mp3", 27.0, 0.75, "rm")}
      {snd("stone.mp3", BEATS.stairs[0], 0.45, "st")}
      {snd("ding.mp3", BEATS.final[0], 0.55, "dn")}
      {snd("pop.mp3", BEATS.cta[0], 0.6, "pp")}
    </>
  );
};

const Flash: React.FC = () => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [0, 3, 10], [0, 0.9, 0], { extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ background: "#fff", opacity: o }} />;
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

      <Sequence {...seq(0.15, 3.0)}>
        <Heat />
      </Sequence>
      <Sequence {...seq(3.0, SLIDE)}>
        <Chip text="ZILZILAGA BARDOSH" color="#C8642D" />
      </Sequence>
      <Sequence {...seq(SLIDE, C)}>
        <Chip text="SIRI — ICHIDA 👇" />
      </Sequence>
      <Sequence {...seq(C - 0.12, C + 0.5)}>
        <Flash />
      </Sequence>
      <Sequence {...seq(BEATS.found[0] + 0.3, 10.4)}>
        <Chip text="USTO BAKO · POYDEVOR" color="#C8642D" />
      </Sequence>
      <Sequence {...seq(10.4, BEATS.found[1])}>
        <Chip text="⏳ 2 YIL KUTISH" />
      </Sequence>
      <Sequence {...seq(BEATS.deep[0] + 0.2, BEATS.deep[1])}>
        <Chip text="13 M — TAGI TOPILMAGAN" color="#C8642D" size={52} />
      </Sequence>
      <Sequence {...seq(BEATS.rise[0] + 0.3, BEATS.rise[1])}>
        <Chip text="PASTDA KENG · TEPADA TOR" />
      </Sequence>
      <Sequence {...seq(BEATS.mortar[0] + 0.2, BEATS.mortar[1])}>
        <Chip text="GANCH + O‘SIMLIK KULI" color="#C8642D" />
      </Sequence>
      <Sequence {...seq(BEATS.stairs[0], BEATS.stairs[1] + 0.2)}>
        <Chip text="105 POG‘ONA" />
      </Sequence>
      <Sequence {...seq(BEATS.final[0], BEATS.final[0] + 2.4)}>
        <Heat2 />
      </Sequence>
      <Sequence {...seq(BEATS.final[0] + 2.4, BEATS.cta[0])}>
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
      id="Kalon"
      component={MyComponent}
      durationInFrames={DURATION}
      fps={FPS}
      width={1080}
      height={1920}
    />
  );
};
