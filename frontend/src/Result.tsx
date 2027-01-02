import type { Recommendation, Role, Tweak } from "./api";
import { Ground, Jar, ROLE_GROUND, roastColor } from "./art";
import type { Action } from "./conversation";
import { Lowered, LowerAgain, priceText, shippingText } from "./Stage";

const ROLE_LABELS: Record<Role, string> = {
  best: "いちばんのおすすめ",
  near: "味の近いもう一品",
  detour: "少し寄り道",
  variety: "味の違う一品",
};

type Props = {
  result: Recommendation;
  reasons: { bean_id: number; text: string }[] | null;
  tweak: Tweak | null;
  dispatch: (action: Action) => void;
};

export function Result({ result, reasons, tweak, dispatch }: Props) {
  return (
    <>
      <div className="picks">
        {result.picks.map(({ bean, role }) => (
          <article key={bean.id} className={`pick ${role}`}>
            <header>
              <Ground color={ROLE_GROUND[role]} />
              <div>
                <span className="role">{ROLE_LABELS[role]}</span>
                <h2>{bean.name}</h2>
              </div>
              <Jar color={roastColor(bean.roast)} width={92} />
            </header>
            <div className="about">
              <strong className="price">{priceText(bean)}</strong>
              <strong>{bean.taste.join("・")}</strong>
              <small>
                {bean.shop} / {shippingText(bean)}
              </small>
              <p>{reasons?.find((r) => r.bean_id === bean.id)?.text ?? "……"}</p>
              {bean.dislike_note && <p className="dislike-note">{bean.dislike_note}</p>}
              {bean.restored && <LowerAgain bean={bean} dispatch={dispatch} />}
              <a
                className="shop-link"
                href={bean.url}
                target="_blank"
                rel="noreferrer"
                aria-label={`${bean.name}の商品ページを見る(新しいタブ)`}
              >
                商品ページを見る
              </a>
            </div>
          </article>
        ))}
      </div>

      {result.relaxations.length > 0 && (
        <ul className="relaxations" aria-label="緩めるとよい条件">
          {result.relaxations.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
      )}

      {result.waiting.length > 0 && (
        <section className="lowered" aria-label="台に戻した豆">
          <h2>台に戻した豆</h2>
          <ul>
            {result.waiting.map(({ bean, rank }) => (
              <li key={bean.id}>
                <Jar color={roastColor(bean.roast)} width={46} />
                <div>
                  <strong>
                    {bean.name}　{priceText(bean)}
                  </strong>
                  <div>
                    {rank === null
                      ? "おすすめには入りませんでした"
                      : `いまの並びで${rank}番目のため、おすすめには入りませんでした`}
                  </div>
                </div>
                <LowerAgain bean={bean} dispatch={dispatch} />
              </li>
            ))}
          </ul>
        </section>
      )}

      <Lowered items={result.lowered} dispatch={dispatch} />

      <div className="actions" role="group" aria-label="マスターに続けて相談する">
        <span>マスターに続けて相談する</span>
        {result.tweaks.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            className="pill"
            aria-pressed={tweak === id}
            onClick={() => dispatch({ type: "consult", tweak: tweak === id ? null : id })}
          >
            {label}
          </button>
        ))}
        <button
          type="button"
          className="pill primary"
          onClick={() => dispatch({ type: "restart" })}
        >
          最初から話す
        </button>
      </div>
    </>
  );
}
