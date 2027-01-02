/** 苦手なものに選べる味と香り。 */
export type Flavor = "bitter" | "sour" | "rich" | "fruity" | "nutty" | "spicy" | "roasted";
export type Aroma =
  | "fruity"
  | "nutty"
  | "spicy"
  | "roasted"
  | "citrus_floral"
  | "berry"
  | "winey";

export type Taste =
  | "bitter_rich"
  | "bitter_light"
  | "sour_rich"
  | "sour_light"
  | "middle"
  | "unknown";
export type Tweak = "more_bitter" | "cheaper";
export type PriceOrder = "low_first" | "high_first";
export type Waiver = { bean_id: number; kind: "budget" | "dislike" };

export type Order = {
  taste: Taste;
  aromas: Aroma[];
  dislikes: Flavor[];
  budget: number | null;
  price_order: PriceOrder;
  waivers: Waiver[];
  tweak: Tweak | null;
};

/** hint があるのは地図の区画だけ。aromas と disliked_tastes は、この答えを選んだ人に出す候補。 */
export type TasteOption = {
  id: Taste;
  name: string;
  text: string;
  hint: string | null;
  aromas: { id: Aroma; label: string; family: Flavor }[];
  disliked_tastes: { id: Flavor; label: string }[];
};

export type Menu = {
  edges: Record<"top" | "bottom" | "left" | "right", string>;
  tastes: TasteOption[];
  disliked_aromas: { id: Flavor; label: string }[];
  budgets: { value: number | null; label: string }[];
  price_orders: { id: PriceOrder; label: string }[];
  checked_on: string;
};

export type Bean = {
  id: number;
  shop: string;
  name: string;
  roast: string;
  url: string;
  price_per_100g: number | null;
  grams_estimated: boolean;
  shipping_included: boolean;
  taste: string[];
  dislike_note: string | null;
  restored: boolean;
};

export type Lowered = { bean: Bean; reasons: string[]; waivers: Waiver[] };
export type Table = { stage: Bean[]; lowered: Lowered[] };
export type Role = "best" | "near" | "detour" | "variety";

export type Recommendation = {
  picks: { bean: Bean; role: Role }[];
  lowered: Lowered[];
  waiting: { bean: Bean; rank: number | null }[];
  relaxations: string[];
  tweaks: { id: Tweak; label: string }[];
};

export type Words = {
  headline: string;
  note: string;
  reasons: { bean_id: number; text: string }[];
  source: "gemini" | "template";
};

/** 合言葉をまだ入れていないか、使えなくなった。 */
export class NotInvited extends Error {}

async function request<T>(path: string, signal?: AbortSignal, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    signal,
    ...(body !== undefined && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  });
  if (response.status === 401) throw new NotInvited();
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.status === 204 ? (undefined as T) : (response.json() as Promise<T>);
}

export const enter = (phrase: string) =>
  request<void>("/api/entrance", undefined, { phrase });

export const fetchMenu = (signal: AbortSignal) => request<Menu>("/api/menu", signal);
export const fetchTable = (order: Order, signal: AbortSignal) =>
  request<Table>("/api/table", signal, order);
export const fetchRecommendation = (
  conversationId: string,
  order: Order,
  signal: AbortSignal,
) =>
  request<Recommendation>("/api/recommendation", signal, {
    conversation_id: conversationId,
    order,
  });
export const fetchWords = (
  step: "detail" | "budget" | "result",
  order: Order,
  signal: AbortSignal,
) => request<Words>("/api/words", signal, { step, order });
