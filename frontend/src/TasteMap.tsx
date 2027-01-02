import { useState } from "react";
import type { Menu, Taste } from "./api";
import { TileArt } from "./art";
import type { Action } from "./conversation";
import { tasteOption } from "./taste";

type Props = { menu: Menu; chosen: Taste | null; dispatch: (action: Action) => void };

export function TasteQuestion({ menu, chosen, dispatch }: Props) {
  const [taste, setTaste] = useState(chosen);
  const shown = taste && tasteOption(menu, taste);
  return (
    <section className="taste" aria-labelledby="taste-prompt">
      <h2 id="taste-prompt">いちばん近い味はどれですか。</h2>
      <div className="taste-map">
        {(["top", "left", "right", "bottom"] as const).map((at) => (
          <span key={at} className={`edge at-${at}`} aria-hidden="true">
            {menu.edges[at]}
          </span>
        ))}
        <div className="pad" role="group" aria-label="味の地図">
          {menu.tastes
            .filter(({ hint }) => hint)
            .map(({ id, name, hint }) => (
              <button
                key={id}
                type="button"
                className={`zone ${id}`}
                aria-pressed={taste === id}
                onClick={() => setTaste(id)}
              >
                <TileArt taste={id} />
                <span className="zone-words">
                  <strong>{name}</strong>
                  <span>{hint}</span>
                </span>
              </button>
            ))}
        </div>
      </div>
      <div className="actions">
        {menu.tastes
          .filter(({ hint }) => !hint)
          .map(({ id, name }) => (
            <button
              key={id}
              type="button"
              className="pill"
              aria-pressed={taste === id}
              onClick={() => setTaste(id)}
            >
              {name}
            </button>
          ))}
      </div>
      <div className="go">
        <div className="taste-result" aria-live="polite" aria-atomic="true">
          <strong>{shown?.name ?? "まだ選んでいません"}</strong>
          {shown && <span>{shown.text}</span>}
        </div>
        <button
          type="button"
          className="pill primary"
          disabled={!taste}
          onClick={() => taste && dispatch({ type: "answerTaste", taste })}
        >
          これでお願いします
        </button>
      </div>
    </section>
  );
}
