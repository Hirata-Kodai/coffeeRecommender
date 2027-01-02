import type { Menu } from "./api";
import type { Action, Conversation, Question, Step } from "./conversation";
import { tasteOption } from "./taste";

const TITLES: Record<Question, string> = {
  taste: "好きな味",
  detail: "香りと苦手なもの",
  budget: "100gの予算",
};

function answerText(menu: Menu, state: Conversation, question: Question): string | null {
  switch (question) {
    case "taste":
      return state.taste && tasteOption(menu, state.taste).name;
    case "detail": {
      if (!state.taste || !state.detail) return null;
      const { aromas, dislikes } = state.detail;
      const option = tasteOption(menu, state.taste);
      const liked = option.aromas.filter((a) => aromas.includes(a.id));
      const disliked = [...option.disliked_tastes, ...menu.disliked_aromas].filter((d) =>
        dislikes.includes(d.id),
      );
      const names = (items: { label: string }[], empty: string) =>
        items.map((item) => item.label).join("、") || empty;
      return `好き: ${names(liked, "おまかせ")} / 苦手: ${names(disliked, "特になし")}`;
    }
    case "budget":
      if (!state.budget) return null;
      return [
        menu.budgets.find((b) => b.value === state.budget?.value)?.label,
        menu.price_orders.find((p) => p.id === state.budget?.priceOrder)?.label,
      ].join("、");
  }
}

type Props = {
  menu: Menu;
  state: Conversation;
  step: Step;
  dispatch: (action: Action) => void;
};

export function Answers({ menu, state, step, dispatch }: Props) {
  return (
    <div className="answers">
      {(["taste", "detail", "budget"] as const).map((question) => {
        if (question === step) {
          return (
            <div key={question} className="answer asking" aria-current="step">
              <strong>{TITLES[question]}</strong>
              <span>いま聞いています</span>
            </div>
          );
        }
        const text = answerText(menu, state, question);
        if (text === null) {
          return (
            <div key={question} className="answer waiting">
              {TITLES[question]}
            </div>
          );
        }
        return (
          <button
            key={question}
            type="button"
            className="answer given"
            onClick={() => dispatch({ type: "edit", question })}
          >
            <span>
              <small>{TITLES[question]}</small>
              <strong>{text}</strong>
            </span>
            <span className="change">変える</span>
          </button>
        );
      })}
    </div>
  );
}
