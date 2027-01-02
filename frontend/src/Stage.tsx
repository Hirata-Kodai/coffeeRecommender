import type { Bean, Lowered as LoweredBean } from "./api";
import type { Action } from "./conversation";
import { Jar, roastColor } from "./drawings";

export function priceText(bean: Bean): string {
  if (bean.price_per_100g === null) return "価格不明";
  const estimated = bean.grams_estimated ? "(推定)" : "";
  return `100g ${bean.price_per_100g.toLocaleString("ja-JP")}円${estimated}`;
}

export const shippingText = (bean: Bean) => (bean.shipping_included ? "送料込み" : "送料別");

type Dispatch = (action: Action) => void;

export function LowerAgain({ bean, dispatch }: { bean: Bean; dispatch: Dispatch }) {
  return (
    <button
      type="button"
      className="text-button"
      aria-label={`${bean.name}をもう一度下げる`}
      onClick={() => dispatch({ type: "lowerAgain", beanId: bean.id })}
    >
      もう一度下げる
    </button>
  );
}

export function Stage({ beans, dispatch }: { beans: Bean[]; dispatch: Dispatch }) {
  if (!beans.length) return <p className="empty">台に並べられる豆がありません。</p>;
  return (
    <ul className="stage" aria-label="台の上の豆">
      {beans.map((bean) => (
        <li key={bean.id}>
          <Jar color={roastColor(bean.roast)} width={120} />
          <div className="shadow" />
          <strong className="bean-name">{bean.name}</strong>
          <span>{bean.taste.join("・")}</span>
          <strong>{priceText(bean)}</strong>
          <small>{shippingText(bean)}</small>
          {bean.restored && <LowerAgain bean={bean} dispatch={dispatch} />}
        </li>
      ))}
    </ul>
  );
}

export function Lowered({ items, dispatch }: { items: LoweredBean[]; dispatch: Dispatch }) {
  if (!items.length) return null;
  return (
    <section className="lowered" aria-label="下げた豆">
      <h2>下げた豆</h2>
      <ul>
        {items.map(({ bean, reasons, waivers }) => (
          <li key={bean.id}>
            <Jar color={roastColor(bean.roast)} width={46} />
            <div>
              <strong>
                {bean.name}　{priceText(bean)}
              </strong>
              {reasons.map((reason) => (
                <div key={reason}>{reason}</div>
              ))}
            </div>
            <button
              type="button"
              className="pill outline"
              aria-label={`${bean.name}を台に戻す`}
              onClick={() => dispatch({ type: "restore", waivers })}
            >
              台に戻す
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
