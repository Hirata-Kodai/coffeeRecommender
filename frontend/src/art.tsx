import type { ReactNode } from "react";
import type { Taste } from "./api";
import type { Step } from "./conversation";

const P = "#e9e0cd";
const I = "#1d1a18";
const G = "#a59d8a";
const B = "#7c3c20";
const M = "#d9b548";
const R = "#b5432b";

/** 刷りむらと、線のゆがみ。 */
export const InkFilter = () => (
  <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden="true">
    <filter id="ink" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="2" seed="4" result="w" />
      <feDisplacementMap in="SourceGraphic" in2="w" scale="4" result="d" />
      <feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="2" seed="9" />
      <feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -16 12.6" result="s" />
      <feComposite in="d" in2="s" operator="in" />
    </filter>
  </svg>
);

/** 焙煎度の色。6色の中から選ぶ。 */
export function roastColor(roast: string): string {
  if (roast.startsWith("浅") || roast === "中浅") return M;
  if (roast.startsWith("深") || roast === "中深") return I;
  return B;
}

/** 瓶の底から積んだ豆。[x, y, 傾き] */
const PILE = [
  [33, 109, 12], [52, 110, -18], [71, 109, 15], [88, 108, -25],
  [29, 95, -30], [46, 96, 20], [64, 95, -12], [82, 94, 28],
  [36, 82, 15], [55, 81, -25], [74, 80, 18], [90, 81, -40],
  [47, 68, 24], [66, 67, -16],
];

export function Jar({ color, width }: { color: string; width: number }) {
  const line = color === I ? P : I;
  return (
    <svg viewBox="0 0 150 130" width={width} className="jar" aria-hidden="true">
      <g filter="url(#ink)">
        <path fill={G} d="M30 118L96 112L146 126L136 130H44Z" />
        <path
          fill={P}
          stroke={I}
          strokeWidth="4"
          d="M28 28H92Q102 34 102 46V112Q102 120 94 120H26Q18 120 18 112V46Q18 34 28 28Z"
        />
        {PILE.map(([x, y, turn]) => (
          <g key={`${x}-${y}`} transform={`translate(${x} ${y}) rotate(${turn})`}>
            <ellipse rx="10.5" ry="7.5" fill={color} stroke={line} strokeWidth={color === I ? 1 : 1.5} />
            <path fill="none" stroke={line} strokeWidth={color === I ? 1.5 : 2} d="M-9 0Q0 4 9 0" />
          </g>
        ))}
        <path fill={B} stroke={I} strokeWidth="4" d="M25 10H95V28H25Z" />
      </g>
    </svg>
  );
}

const berries = [3, 4, 3, 2].flatMap((n, y) =>
  Array.from({ length: n }, (_, k) => ({ x: 240 + (k - (n - 1) / 2) * 28, y: 62 + y * 24 })),
);

const TILES: Partial<Record<Taste, { ground: string; art: ReactNode }>> = {
  bitter_rich: {
    ground: I,
    art: (
      <>
        <path fill={B} d="M188 26L306 54L276 156L158 128Z" />
        <path fill="none" stroke={I} strokeWidth="5" d="M227 35L197 137M267 45L237 147M178 60L296 88M168 94L286 122" />
      </>
    ),
  },
  bitter_light: {
    ground: M,
    art: (
      <>
        <path fill={B} d="M214 142H266L330 164V190Z" />
        <path fill={P} stroke={I} strokeWidth="5" d="M198 28H282L270 144H210Z" />
        <path fill={B} d="M204 62H276L267 139H214Z" />
      </>
    ),
  },
  sour_rich: {
    ground: R,
    art: (
      <>
        {berries.map(({ x, y }) => (
          <circle key={`${x}-${y}`} cx={x} cy={y} r="14.5" fill={I} stroke={R} strokeWidth="3" />
        ))}
        <path fill={P} d="M240 54L204 46L226 38L216 22L238 32L242 12L250 32L270 22L258 40L278 48Z" />
      </>
    ),
  },
  sour_light: {
    ground: G,
    art: (
      <>
        <path fill={I} d="M224 142L268 134L330 152L312 166Z" />
        <circle cx="276" cy="58" r="33" fill={M} stroke={I} strokeWidth="4" />
        <path stroke={P} strokeWidth="4" d="M276 32V84M250 58H302M258 40L294 76M294 40L258 76" />
        <path fill={P} stroke={I} strokeWidth="5" d="M172 76H288C286 118 264 144 230 144C196 144 174 118 172 76Z" />
        <path fill="none" stroke={I} strokeWidth="7" d="M176 88C146 80 148 124 188 122" />
      </>
    ),
  },
};

export function Ground({ color }: { color: string }) {
  return (
    <svg className="ground" width="100%" height="100%" aria-hidden="true">
      <rect x="1%" y="1.5%" width="98%" height="97%" fill={color} filter="url(#ink)" />
    </svg>
  );
}

export function TileArt({ taste }: { taste: Taste }) {
  const tile = TILES[taste];
  if (!tile) return null;
  return (
    <>
      <Ground color={tile.ground} />
      <svg className="tile-art" viewBox="150 8 184 164" aria-hidden="true">
        <g filter="url(#ink)">{tile.art}</g>
      </svg>
    </>
  );
}

/** 暗がりの縁から紙へ、点を小さくしていく。 */
function Dots({ edge, height }: { edge: (y: number) => number; height: number }) {
  const dots = [];
  for (let y = 3; y < height; y += 7)
    for (let k = 0; k < 15; k++)
      dots.push(
        <circle
          key={`${y}-${k}`}
          cx={edge(y) - 4 + k * 7 + (((y / 7) | 0) % 2) * 3.5}
          cy={y}
          r={4.6 * (1 - k / 15)}
        />,
      );
  return <g fill={I}>{dots}</g>;
}

const EYES = {
  smile: <path strokeWidth="3.5" d="M324 158Q334 165 344 157" />,
  ahead: <circle cx="340" cy="157" r="3" fill={I} />,
  up: <circle cx="341" cy="149" r="3" fill={I} />,
};

const Shadow = () => (
  <path fill={G} d="M40 500C38 400 70 322 128 290C100 250 92 190 112 142C140 78 220 66 262 104C280 126 282 160 276 184L300 222L270 236C268 262 262 276 246 286L300 330L250 500Z" />
);

function Bust({ eye }: { eye: keyof typeof EYES }) {
  return (
    <>
      <path fill={P} d="M112 500C108 400 140 330 214 304L300 300C350 318 372 345 380 380L352 500Z" />
      <path fill={B} d="M176 500C168 420 178 350 212 308L262 372L300 306C330 330 340 400 334 500Z" />
      <g transform="rotate(9 270 260)">
        <path fill={P} d="M226 318L230 220L300 236L304 312C284 336 250 338 226 318Z" />
        <path fill={G} d="M232 244C252 262 280 268 302 262L303 284C276 290 250 284 230 268Z" />
        <path fill={P} d="M334 92C350 106 354 122 352 138C350 148 356 156 373 176C380 186 373 193 362 192L364 206L358 212L360 220C360 240 344 250 322 250C292 250 262 234 248 206L238 130C262 96 300 84 334 92Z" />
        <path fill={P} stroke={I} strokeWidth="3" d="M346 104C330 56 262 44 224 84C192 118 196 184 226 226L252 222C250 204 252 190 258 180L270 178L272 142C296 138 326 128 346 104Z" />
        <path fill="none" stroke={I} strokeWidth="2.5" d="M214 130C226 98 262 78 300 84M214 156C222 124 250 102 290 102M222 186C224 160 236 138 262 124" />
        <path fill={P} stroke={I} strokeWidth="3" d="M262 166C248 160 244 180 252 192C258 202 268 200 268 190" />
        <path fill={G} d="M366 190C350 186 332 194 322 210C317 219 310 224 300 224C310 234 328 234 340 227C346 232 358 230 366 222C374 212 375 196 366 190Z" />
        <path fill="none" stroke={I} strokeWidth="2.5" d="M360 196C348 198 338 206 332 220M366 202C358 206 352 212 348 222" />
        <g fill="none" stroke={I} strokeWidth="4">
          <circle cx="334" cy="156" r="18" />
          <path d="M316 152L262 160" />
          {EYES[eye]}
          <path stroke={G} strokeWidth="7" d="M322 130Q338 122 350 130" />
        </g>
        <path fill="none" stroke={I} strokeWidth="3" d="M340 235L352 234" />
      </g>
      <path fill={R} d="M268 330L296 312L302 346L270 338L248 358L240 322Z" />
    </>
  );
}

const pourEdge = (y: number) =>
  y < 300 ? 560 + 178 * Math.sin((Math.min(1, y / 270) * Math.PI) / 2) : 738 - 78 * ((y - 300) / 200) ** 1.5;
const POUR_DARK = "M0 0H560C690 40 745 170 738 300C735 390 700 450 660 500H0Z";
const POUR_STEAM =
  "M694 326C704 284 676 254 696 222C712 190 748 214 730 236C712 254 690 226 714 190C740 150 700 120 726 84C746 56 784 66 778 92C772 114 742 104 752 78C760 60 790 56 812 66";

/** 最初の画面。湯を注ぐマスター。 */
function Pouring() {
  return (
    <svg className="scene tall" viewBox="0 36 1200 464" preserveAspectRatio="xMinYMax slice" role="img" aria-label="白髪に丸眼鏡、口ひげのマスター">
      <g filter="url(#ink)">
        <path fill={I} d={POUR_DARK} />
        <Dots edge={pourEdge} height={500} />
        <path fill={M} d="M250 500C300 420 470 385 640 392C800 398 905 445 925 500Z" />
        <Shadow />
        <Bust eye="smile" />
        <path fill={P} d="M180 356C208 338 240 356 264 384C292 406 328 398 346 374L418 262L452 296L396 420C378 460 336 468 300 458L196 438Z" />
        <path fill="none" stroke={I} strokeWidth="3" strokeLinecap="round" d="M202 364C228 352 246 368 264 386C274 394 286 399 298 400M214 442C246 448 280 456 308 459M344 376C338 388 340 400 350 410" />
        <path fill="none" stroke={I} strokeWidth="5" d="M409 275L444 310" />
        <g transform="translate(473 254) rotate(20)">
          <path fill={P} d="M-44 26C-46 4 -36 -26 -10 -30L8 -26V30L-10 50Z" />
        </g>
        <g transform="translate(569 294) rotate(20) scale(.88) translate(-560 -310)">
          <path fill="none" stroke={R} strokeWidth="13" d="M504 262C452 244 436 282 446 326C452 350 474 360 496 356" />
          <path fill={R} d="M494 258L572 258L594 372L478 372Z" />
          <path fill={B} d="M550 258L572 258L594 372L556 372Z" />
          <path fill={R} d="M488 250L580 250L580 260L488 260ZM526 250L526 236L544 236L544 250Z" />
          <path fill="none" stroke={R} strokeWidth="10" strokeLinecap="round" d="M588 350C630 350 604 264 662 262" />
        </g>
        <g transform="translate(473 254) rotate(20)" fill={P} stroke={I} strokeWidth="2.5">
          <rect x="-14" y="17" width="28" height="13" rx="6.5" />
          <rect x="-14" y="5" width="31" height="13" rx="6.5" />
          <rect x="-14" y="-7" width="32" height="13" rx="6.5" />
          <rect x="-14" y="-19" width="31" height="13" rx="6.5" />
          <path d="M-30 -14C-24 -32 -4 -38 14 -34C22 -31 20 -22 12 -22C0 -23 -8 -18 -12 -8" />
        </g>
        <path fill="none" stroke={P} strokeWidth="3.5" d="M670 288C676 300 672 318 671 340" />
        <g transform="translate(101 69) scale(.85)">
          <path fill={I} d="M646 452L706 448L840 486L860 500H700Z" />
          <path fill={P} stroke={I} strokeWidth="4" d="M616 312H724L690 372H650Z" />
          <path fill={G} d="M690 314H722L689 370H674Z" />
          <path fill="none" stroke={I} strokeWidth="3" d="M640 318L660 366M664 318L668 366" />
          <path fill={I} d="M634 370H706V380H634Z" />
          <path fill={P} stroke={I} strokeWidth="4" d="M644 382H696L716 452C700 464 640 464 624 452Z" />
          <path fill={B} d="M635 420H705L713 450C698 460 642 460 627 450Z" />
          <path fill="none" stroke={I} strokeWidth="6" d="M704 398C742 392 744 436 712 438" />
        </g>
      </g>
      <Steam path={POUR_STEAM} dark={POUR_DARK} />
    </svg>
  );
}

/** 湯気。暗い所では黄、紙の上では黒。 */
function Steam({ path, dark }: { path: string; dark: string }) {
  return (
    <g fill="none" strokeWidth="4.5" strokeLinecap="round" filter="url(#ink)">
      <clipPath id="in-dark">
        <path d={dark} />
      </clipPath>
      <path d={path} stroke={I} />
      <path d={path} stroke={M} clipPath="url(#in-dark)" />
    </g>
  );
}

const LOW_DARK = "M0 0H620C700 40 742 110 738 190C736 235 722 270 700 300H0Z";
const lowEdge = (y: number) =>
  y < 190 ? 620 + 118 * Math.sin(((y / 190) * Math.PI) / 2) : 738 - 38 * ((y - 190) / 110) ** 1.5;

const Bean = ({ x, y, turn }: { x: number; y: number; turn: number }) => (
  <g transform={`translate(${x} ${y}) rotate(${turn})`}>
    <ellipse rx="13" ry="9" fill={B} stroke={I} strokeWidth="2.5" />
    <path fill="none" stroke={I} strokeWidth="2.5" d="M-12 0Q0 5 12 0" />
  </g>
);

/** 香りの画面。湯気の立つ一杯。 */
const Aroma = () => (
  <>
    <path fill={I} d="M556 262L640 254L812 292L800 300H640Z" />
    <ellipse cx="572" cy="262" rx="92" ry="11" fill={P} stroke={I} strokeWidth="4" />
    <path fill="none" stroke={P} strokeWidth="10" d="M636 192C684 180 682 236 626 236" />
    <path fill={P} stroke={I} strokeWidth="4" d="M504 174H640C638 226 612 256 572 256C532 256 506 226 504 174Z" />
    <ellipse cx="572" cy="175" rx="64" ry="9" fill={B} />
  </>
);
const AROMA_STEAM =
  "M556 160C540 132 574 116 560 90C548 66 514 78 524 100C534 118 566 100 562 70C558 46 574 34 590 30M594 160C584 138 616 126 606 100C598 76 640 62 652 86C660 108 628 112 628 88C630 56 680 44 720 62C750 76 776 64 786 46";

/** 予算の画面。手回しの豆挽き。 */
const Mill = () => (
  <>
    <path fill={I} d="M528 268L634 262L800 294L790 300H600Z" />
    <path fill={B} stroke={P} strokeWidth="3" d="M520 176H632V262H520Z" />
    <path fill={I} d="M608 178H630V260H608Z" />
    <path fill={B} stroke={P} strokeWidth="3" d="M510 164H642V178H510ZM508 260H644V272H508Z" />
    <path fill={M} stroke={I} strokeWidth="3" d="M538 200H600V242H538Z" />
    <circle cx="569" cy="221" r="6" fill={I} />
    <path fill={P} stroke={I} strokeWidth="3" d="M530 164C530 122 552 104 576 104C600 104 622 122 622 164Z" />
    <path fill={G} d="M600 112C614 122 620 138 620 162H602C604 142 604 126 600 112Z" />
    <path fill="none" stroke={M} strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" d="M576 104V76L668 60" />
    <path fill={R} stroke={I} strokeWidth="3" d="M658 32H680V60H658Z" />
    <Bean x={664} y={262} turn={-20} />
    <Bean x={692} y={270} turn={25} />
  </>
);

/** 1番目のおすすめだけ大きい。 */
const BAGS = [
  { x: 523, h: 142, band: R },
  { x: 437, h: 104, band: M },
  { x: 619, h: 104, band: G },
];

/** おすすめの画面。台に、薦めた数だけ並べた袋。 */
const Bags = ({ count }: { count: number }) => (
  <>
    {BAGS.slice(0, count).map(({ x, h, band }) => (
      <g key={x}>
        <path fill={I} d={`M${x + 20} 272L${x + 78} 264L${x + 176} 294L${x + 166} 300H${x + 60}Z`} />
        <path fill={P} stroke={I} strokeWidth="4" d={`M${x + 6} ${272 - h}H${x + 72}L${x + 78} 272H${x}Z`} />
        <path fill={G} d={`M${x + 62} ${274 - h}H${x + 70}L${x + 76} 270H${x + 62}Z`} />
        <path fill={I} d={`M${x + 4} ${272 - h}H${x + 74}V${286 - h}H${x + 4}Z`} />
        <path fill={band} d={`M${x + 4} ${306 - h}H${x + 75}L${x + 77} ${340 - h}H${x + 3}Z`} />
        <Bean x={x + 39} y={323 - h} turn={-28} />
      </g>
    ))}
  </>
);

const LOW: Record<
  Exclude<Step, "taste">,
  { eye: keyof typeof EYES; thing: (picks: number) => ReactNode; steam?: string }
> = {
  detail: { eye: "ahead", thing: () => <Aroma />, steam: AROMA_STEAM },
  budget: { eye: "up", thing: () => <Mill /> },
  result: { eye: "smile", thing: (picks) => <Bags count={picks} /> },
};

export function Picture({ step, picks }: { step: Step; picks: number }) {
  if (step === "taste") return <Pouring />;
  const { eye, thing, steam } = LOW[step];
  return (
    <svg className="scene" viewBox="0 0 1200 300" preserveAspectRatio="xMinYMax slice" role="img" aria-label="白髪に丸眼鏡、口ひげのマスター">
      <g filter="url(#ink)">
        <path fill={I} d={LOW_DARK} />
        <Dots edge={lowEdge} height={300} />
        <path fill={M} d="M300 300C360 256 500 236 640 238C790 241 900 266 930 300Z" />
        <g transform="translate(0 -46)">
          <Shadow />
          <Bust eye={eye} />
        </g>
        {thing(picks)}
      </g>
      {steam && <Steam path={steam} dark={LOW_DARK} />}
    </svg>
  );
}

export const ROLE_GROUND = { best: I, near: M, detour: G, variety: M } as const;
