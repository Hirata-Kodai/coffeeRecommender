import { useState } from "react";
import type { Menu, Taste } from "./api";
import type { Action, BudgetAnswer, DetailAnswer } from "./conversation";
import { offeredDislikes, tasteOption } from "./taste";

type Dispatch = (action: Action) => void;

type ChoicesProps<Id extends string> = {
  title: string;
  options: { id: Id; label: string }[];
  none: string;
  /** null はまだ選んでいない。[] は none を選んだ。 */
  chosen: Id[] | null;
  choose: (chosen: Id[] | null) => void;
};

/** いくつでも選べる。none はほかの選択肢と同時には選べない。 */
function Choices<Id extends string>({ title, options, none, chosen, choose }: ChoicesProps<Id>) {
  function toggle(id: Id) {
    const rest = (chosen ?? []).filter((other) => other !== id);
    const next = chosen?.includes(id) ? rest : [...rest, id];
    choose(next.length ? next : null);
  }
  return (
    <section>
      <h2 className="ask">{title}</h2>
      <div className="options chips" role="group" aria-label={`${title}(いくつでも)`}>
        {options.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            className="option"
            aria-pressed={chosen?.includes(id) ?? false}
            onClick={() => toggle(id)}
          >
            {label}
          </button>
        ))}
        <button
          type="button"
          className="option"
          aria-pressed={chosen?.length === 0}
          onClick={() => choose(chosen?.length === 0 ? null : [])}
        >
          {none}
        </button>
      </div>
    </section>
  );
}

export function DetailQuestion({
  menu,
  taste,
  chosen,
  dispatch,
}: {
  menu: Menu;
  taste: Taste;
  chosen: DetailAnswer | null;
  dispatch: Dispatch;
}) {
  const [aromas, setAromas] = useState(chosen?.aromas ?? null);
  const [picked, setDislikes] = useState(chosen?.dislikes ?? null);
  const offered = offeredDislikes(menu, taste, aromas ?? []);
  // 好きな香りに選び直して候補から消えたものは、答えからも外す。全部消えたら選び直してもらう。
  const left = picked?.filter((id) => offered.some((d) => d.id === id)) ?? null;
  const dislikes = picked?.length && !left?.length ? null : left;
  return (
    <>
      <Choices
        title="好きな香り"
        options={tasteOption(menu, taste).aromas}
        none="おまかせ"
        chosen={aromas}
        choose={setAromas}
      />
      <Choices
        title="苦手なもの"
        options={offered}
        none="特になし"
        chosen={dislikes}
        choose={setDislikes}
      />
      <div className="actions">
        <button
          type="button"
          className="pill primary"
          disabled={!aromas || !dislikes}
          onClick={() => {
            if (aromas && dislikes) {
              dispatch({ type: "answerDetail", detail: { aromas, dislikes } });
            }
          }}
        >
          これでお願いします
        </button>
        <span>迷ったら「おまかせ」と「特になし」で進めます。</span>
      </div>
    </>
  );
}

export function BudgetQuestion({
  menu,
  chosen,
  dispatch,
}: {
  menu: Menu;
  chosen: BudgetAnswer | null;
  dispatch: Dispatch;
}) {
  const [answer, setAnswer] = useState<Partial<BudgetAnswer>>(chosen ?? {});
  const { value, priceOrder } = answer;
  return (
    <>
      <h2 className="ask" id="budget-label">
        100gの予算
      </h2>
      <div className="options five" role="group" aria-labelledby="budget-label">
        {menu.budgets.map((budget) => (
          <button
            key={budget.label}
            type="button"
            className="option"
            aria-pressed={value === budget.value}
            onClick={() => setAnswer({ ...answer, value: budget.value })}
          >
            {budget.label}
          </button>
        ))}
      </div>
      <h2 className="ask" id="price-order-label">
        味と香りの近さが同じなら
      </h2>
      <div className="options two" role="group" aria-labelledby="price-order-label">
        {menu.price_orders.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            className="option"
            aria-pressed={priceOrder === id}
            onClick={() => setAnswer({ ...answer, priceOrder: id })}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="actions">
        <button
          type="button"
          className="pill primary"
          disabled={value === undefined || !priceOrder}
          onClick={() => {
            if (value === undefined || !priceOrder) return;
            dispatch({ type: "answerBudget", budget: { value, priceOrder } });
          }}
        >
          これでお願いします
        </button>
      </div>
    </>
  );
}
