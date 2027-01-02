import type { Aroma, Flavor, Order, PriceOrder, Taste, Tweak, Waiver } from "./api";

export type Question = "taste" | "detail" | "budget";
export type Step = Question | "result";

/** aromas の [] は「おまかせ」、dislikes の [] は「特になし」。 */
export type DetailAnswer = { aromas: Aroma[]; dislikes: Flavor[] };
export type BudgetAnswer = { value: number | null; priceOrder: PriceOrder };

/** null はまだ答えていない。 */
export type Conversation = {
  id: string;
  taste: Taste | null;
  detail: DetailAnswer | null;
  budget: BudgetAnswer | null;
  waivers: Waiver[];
  tweak: Tweak | null;
  editing: Question | null;
};

export type Action =
  | { type: "answerTaste"; taste: Taste }
  | { type: "answerDetail"; detail: DetailAnswer }
  | { type: "answerBudget"; budget: BudgetAnswer }
  | { type: "edit"; question: Question }
  | { type: "restore"; waivers: Waiver[] }
  | { type: "lowerAgain"; beanId: number }
  | { type: "consult"; tweak: Tweak | null }
  | { type: "restart" };

export const start = (): Conversation => ({
  id: crypto.randomUUID(),
  taste: null,
  detail: null,
  budget: null,
  waivers: [],
  tweak: null,
  editing: null,
});

export function converse(state: Conversation, action: Action): Conversation {
  switch (action.type) {
    case "answerTaste":
      return {
        ...state,
        taste: action.taste,
        // 地図の答えが変わると、香りと苦手の候補も変わるので聞き直す。
        detail: action.taste === state.taste ? state.detail : null,
        waivers: [],
        tweak: null,
        editing: null,
      };
    case "answerDetail":
      return {
        ...state,
        detail: action.detail,
        waivers: state.waivers.filter((w) => w.kind !== "dislike"),
        tweak: null,
        editing: null,
      };
    case "answerBudget":
      return {
        ...state,
        budget: action.budget,
        waivers: state.waivers.filter((w) => w.kind !== "budget"),
        tweak: null,
        editing: null,
      };
    case "edit":
      return { ...state, editing: action.question };
    case "restore":
      return { ...state, waivers: [...state.waivers, ...action.waivers] };
    case "lowerAgain":
      return { ...state, waivers: state.waivers.filter((w) => w.bean_id !== action.beanId) };
    case "consult":
      return { ...state, tweak: action.tweak };
    case "restart":
      return start();
  }
}

export function currentStep(state: Conversation): Step {
  if (state.editing) return state.editing;
  if (!state.taste) return "taste";
  if (!state.detail) return "detail";
  if (!state.budget) return "budget";
  return "result";
}

/** その場面までの答えだけを送る。前の質問に戻った時、後の答えは台に影響しない。 */
export function orderAt(state: Conversation, step: Step): Order {
  const detail = step === "budget" || step === "result" ? state.detail : null;
  const budget = step === "result" ? state.budget : null;
  return {
    taste: state.taste ?? "unknown",
    aromas: detail?.aromas ?? [],
    dislikes: detail?.dislikes ?? [],
    budget: budget?.value ?? null,
    price_order: budget?.priceOrder ?? "low_first",
    waivers: detail ? state.waivers : [],
    tweak: step === "result" ? state.tweak : null,
  };
}
