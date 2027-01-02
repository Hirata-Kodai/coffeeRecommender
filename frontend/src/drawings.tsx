import type { ReactNode } from "react";

const LIGHT = "#b9743c";
const MEDIUM = "#7d4322";
const DARK = "#3b1d12";

/** 焙煎度が選択式か記載なしの豆は、中煎りの色で描く。 */
export function roastColor(roast: string): string {
  if (roast.startsWith("浅") || roast === "中浅") return LIGHT;
  if (roast.startsWith("深") || roast === "中深") return DARK;
  return MEDIUM;
}

const BEAN_SPOTS = [0, 1, 2, 3].flatMap((row) =>
  [0, 1, 2, 3].map((column) => ({
    x: (row % 2 ? 28 : 22) + column * 19,
    y: 54 + row * 15,
    turn: ((column * 37 + row * 8) % 74) - 35,
  })),
);

export function Jar({ color, width }: { color: string; width: number }) {
  return (
    <svg viewBox="0 0 110 126" width={width} className="jar" aria-hidden="true">
      <rect x="24" y="2" width="62" height="17" rx="5" fill="#c43d22" />
      <path
        d="M20 19h70q12 8 12 22v72q0 12-12 12H20q-12 0-12-12V41q0-14 12-22z"
        fill="#fff8e4"
        stroke="#c9b48c"
        strokeWidth="2"
      />
      <path d="M14 46h82v66q0 8-8 8H22q-8 0-8-8z" fill={color} />
      {BEAN_SPOTS.map(({ x, y, turn }) => (
        <ellipse
          key={`${x}-${y}`}
          cx={x}
          cy={y}
          rx="9"
          ry="6"
          fill="#fff"
          opacity=".13"
          transform={`rotate(${turn} ${x} ${y})`}
        />
      ))}
      <path d="M22 32v76" stroke="#fff" strokeWidth="5" strokeLinecap="round" opacity=".55" />
    </svg>
  );
}

const CUP_COLORS = ["#efe4cf", "#a8322a", "#d9a441", "#efe4cf", "#5f93a0"];
const CUP_X = [40, 114, 188, 262, 620, 694, 768, 842, 916, 990, 1064, 1138, 1212];

export function ShopWall() {
  return (
    <svg
      viewBox="0 0 1280 430"
      preserveAspectRatio="xMidYMin slice"
      aria-hidden="true"
      className="shop-wall"
    >
      <rect width="1280" height="430" fill="#1b4238" />
      {[130, 250].map((y) => (
        <g key={y}>
          <rect y={y} width="1280" height="14" fill="#6d3820" />
          <rect y={y + 14} width="1280" height="8" fill="#0e2620" />
          {CUP_X.map((x, i) => {
            const color = CUP_COLORS[i % CUP_COLORS.length];
            return (
              <g key={x}>
                <path d={`M${x} ${y - 38}h40v14q0 20-20 20t-20-20z`} fill={color} />
                <path
                  d={`M${x + 40} ${y - 34}q14 2 10 12t-13 6`}
                  fill="none"
                  stroke={color}
                  strokeWidth="5"
                />
                <rect x={x - 5} y={y - 5} width="50" height="5" rx="2" fill={color} />
              </g>
            );
          })}
        </g>
      ))}
      <path d="M260 46L20 430h620L400 46z" fill="#f3c65c" opacity=".2" />
      <path d="M294 0h72l44 44H250z" fill="#a8322a" />
      <path d="M330 0h36l44 44h-60z" fill="#7c211b" />
      <rect x="250" y="42" width="160" height="9" rx="4" fill="#f3c65c" />
    </svg>
  );
}

export type Mood = "smiling" | "thinking" | "listening";

const SMILING_EYES = (
  <path
    d="M112 134q12-9 24 0M184 134q12-9 24 0"
    fill="none"
    stroke="#3a241a"
    strokeWidth="5"
    strokeLinecap="round"
  />
);

function openEyes(dx: number, y: number) {
  return (
    <>
      <ellipse cx="124" cy="133" rx="13" ry="10" fill="#fff" />
      <ellipse cx="196" cy="133" rx="13" ry="10" fill="#fff" />
      <circle cx={124 + dx} cy={y} r="6.5" fill="#3a241a" />
      <circle cx={196 + dx} cy={y} r="6.5" fill="#3a241a" />
    </>
  );
}

const EYES: Record<Mood, ReactNode> = {
  smiling: SMILING_EYES,
  thinking: openEyes(6, 127),
  listening: openEyes(3, 135),
};

const HAND_ON_CHIN = (
  <>
    <path d="M250 350c14-30 8-74-32-118l-28 16c22 34 26 66 18 102z" fill="#e9e0cf" />
    <path d="M216 236l-26 14-6-12 24-16z" fill="#fff" />
    <path
      d="M182 238c-14-6-18-22-8-32 8-7 14-2 18-6 8-6 18 0 20 10 3 12-4 22-12 26z"
      fill="#ecb990"
    />
    <path
      d="M178 214l16-6M182 224l16-6"
      stroke="#b97850"
      strokeWidth="3"
      strokeLinecap="round"
    />
  </>
);

export function MasterPortrait({ mood }: { mood: Mood }) {
  return (
    <svg
      viewBox="0 0 320 350"
      role="img"
      aria-label="白髪に丸眼鏡、口ひげのマスター"
      className="master"
    >
      <path d="M14 350c2-76 36-104 98-116h96c62 12 96 40 98 116z" fill="#f6f1e6" />
      <path d="M236 240c46 14 68 44 70 110h-52z" fill="#dcd3c1" />
      <path d="M92 238l24-6 44 52 44-52 24 6 16 112H76z" fill="#20483d" />
      <path d="M204 232l24 6 16 112h-40z" opacity=".16" />
      <path d="M132 196h56v42l-28 30-28-30z" fill="#d99f78" />
      <path d="M116 232l44 34 44-34-8-12-36 32-36-32z" fill="#fff" />
      <path d="M160 262l-34-16v34zM160 262l34-16v34z" fill="#a8322a" />
      <circle cx="160" cy="263" r="8" fill="#7c211b" />
      <ellipse cx="86" cy="136" rx="14" ry="21" fill="#d99f78" />
      <ellipse cx="234" cy="136" rx="14" ry="21" fill="#cf946d" />
      <path
        d="M88 112c0-56 30-80 72-80s72 24 72 80c0 66-28 108-72 108s-72-42-72-108z"
        fill="#ecb990"
      />
      <path
        d="M196 44c26 14 36 38 36 68 0 60-24 102-62 107 34-32 44-110 26-175z"
        fill="#d99f78"
        opacity=".55"
      />
      <path
        d="M82 124c-10-70 28-106 80-106 54 0 88 38 76 106-10-14-12-34-20-48-32 6-74 0-96-20-8 24-28 34-40 68z"
        fill="#e9e6df"
      />
      <path d="M200 26c30 16 46 50 38 98-10-14-12-34-20-48z" fill="#c9c5bb" />
      <path
        d="M106 108q16-11 34-3M180 105q18-8 34 3"
        fill="none"
        stroke="#c9c5bb"
        strokeWidth="8"
        strokeLinecap="round"
      />
      {EYES[mood]}
      <g fill="none" stroke="#4a2c1c" strokeWidth="4">
        <circle cx="124" cy="133" r="23" />
        <circle cx="196" cy="133" r="23" />
        <path d="M147 130q13-8 26 0M101 129l-13-3M219 129l13-3" />
      </g>
      <path
        d="M160 138q-10 22 2 25"
        fill="none"
        stroke="#b97850"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <path
        d="M160 170c-14-10-36-2-46 14 18 8 36 6 46-4 10 10 28 12 46 4-10-16-32-24-46-14z"
        fill="#f4f1ea"
      />
      <path
        d="M146 194q14 9 28 0"
        fill="none"
        stroke="#9c5a3c"
        strokeWidth="4"
        strokeLinecap="round"
      />
      {mood === "thinking" && HAND_ON_CHIN}
    </svg>
  );
}
