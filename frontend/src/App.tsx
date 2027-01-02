import { useEffect, useReducer, useRef } from "react";
import { fetchMenu, fetchRecommendation, fetchTable, fetchWords, type Menu } from "./api";
import { Answers } from "./Answers";
import {
  type Action,
  type Conversation,
  converse,
  currentStep,
  orderAt,
  type Step,
  start,
} from "./conversation";
import { MasterPortrait, type Mood, ShopWall } from "./drawings";
import { BudgetQuestion, DetailQuestion } from "./questions";
import { Result } from "./Result";
import { Lowered, Stage } from "./Stage";
import { TasteQuestion } from "./TasteMap";
import { useLoaded } from "./useLoaded";

const MOODS: Record<Step, Mood> = {
  taste: "smiling",
  detail: "listening",
  budget: "thinking",
  result: "smiling",
};

const GREETING = {
  headline: "いらっしゃい。どんな味がお好きですか。",
  note: "コーヒーに詳しくなくても大丈夫ですよ。近い味を選んでください。",
};

export function App() {
  const menu = useLoaded("menu", fetchMenu);
  if (menu.status === "failed") return <Trouble retry={menu.retry} />;
  if (menu.status === "loading") return null;
  return <Counter menu={menu.value} />;
}

function Counter({ menu }: { menu: Menu }) {
  const [state, dispatch] = useReducer(converse, undefined, start);
  const step = currentStep(state);

  return (
    <>
      <header className="top">
        <strong>マスターの豆えらび</strong>
        <span>価格と在庫は{japaneseDate(menu.checked_on)}時点です</span>
      </header>
      {step === "taste" ? (
        <>
          <Speech step={step} {...GREETING} />
          <main>
            <Answers menu={menu} state={state} step={step} dispatch={dispatch} />
            <TasteQuestion menu={menu} chosen={state.taste} dispatch={dispatch} />
          </main>
        </>
      ) : (
        <Scene menu={menu} state={state} step={step} dispatch={dispatch} />
      )}
    </>
  );
}

type SceneProps = {
  menu: Menu;
  state: Conversation;
  step: Exclude<Step, "taste">;
  dispatch: (action: Action) => void;
};

function Scene({ menu, state, step, dispatch }: SceneProps) {
  const order = orderAt(state, step);
  const key = JSON.stringify({ step, order });
  const words = useLoaded(key, (signal) => fetchWords(step, order, signal));
  const speech = words.status === "ready" ? words.value : null;

  return (
    <>
      <Speech step={step} headline={speech?.headline} note={speech?.note} />
      <main>
        <Answers menu={menu} state={state} step={step} dispatch={dispatch} />
        {step === "result" ? (
          <ResultScene
            sceneKey={key}
            conversationId={state.id}
            order={order}
            reasons={speech?.reasons ?? null}
            dispatch={dispatch}
          />
        ) : (
          <TableScene sceneKey={key} order={order} dispatch={dispatch}>
            {step === "budget" ? (
              <BudgetQuestion menu={menu} chosen={state.budget} dispatch={dispatch} />
            ) : (
              <DetailQuestion
                menu={menu}
                taste={order.taste}
                chosen={state.detail}
                dispatch={dispatch}
              />
            )}
          </TableScene>
        )}
        {words.status === "failed" && <Trouble retry={words.retry} />}
      </main>
    </>
  );
}

type LoadedSceneProps = {
  sceneKey: string;
  order: ReturnType<typeof orderAt>;
  dispatch: (action: Action) => void;
};

function TableScene({
  sceneKey,
  order,
  dispatch,
  children,
}: LoadedSceneProps & { children: React.ReactNode }) {
  const table = useLoaded(sceneKey, (signal) => fetchTable(order, signal));
  return (
    <>
      {table.status === "ready" && <Stage beans={table.value.stage} dispatch={dispatch} />}
      {table.status === "failed" && <Trouble retry={table.retry} />}
      {children}
      {table.status === "ready" && <Lowered items={table.value.lowered} dispatch={dispatch} />}
    </>
  );
}

function ResultScene({
  sceneKey,
  conversationId,
  order,
  reasons,
  dispatch,
}: LoadedSceneProps & {
  conversationId: string;
  reasons: { bean_id: number; text: string }[] | null;
}) {
  const result = useLoaded(sceneKey, (signal) =>
    fetchRecommendation(conversationId, order, signal),
  );
  if (result.status === "failed") return <Trouble retry={result.retry} />;
  if (result.status === "loading") return null;
  return (
    <Result result={result.value} reasons={reasons} tweak={order.tweak} dispatch={dispatch} />
  );
}

function Speech({ step, headline, note }: { step: Step; headline?: string; note?: string }) {
  const heading = useRef<HTMLHeadingElement>(null);
  const shownStep = useRef(step);

  useEffect(() => {
    if (shownStep.current === step) return;
    shownStep.current = step;
    heading.current?.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }, [step]);

  return (
    <section className="counter">
      <ShopWall />
      <MasterPortrait mood={MOODS[step]} />
      <div className="speech" aria-live="polite" aria-busy={!headline}>
        <svg width="30" height="30" viewBox="0 0 34 34" aria-hidden="true">
          <path d="M34 0v34L0 26z" fill="#fbf5e6" />
        </svg>
        <h1 ref={heading} tabIndex={-1}>
          {headline ?? "そうですね……"}
        </h1>
        <p>{note ?? "少しお待ちください。"}</p>
      </div>
    </section>
  );
}

function Trouble({ retry }: { retry: () => void }) {
  return (
    <div className="trouble" role="alert">
      <span>サーバーから返事がありません。動いているか確かめて、もう一度お試しください。</span>
      <button type="button" className="pill" onClick={retry}>
        もう一度試す
      </button>
    </div>
  );
}

function japaneseDate(iso: string): string {
  const [year, month, day] = iso.split("-").map(Number);
  return `${year}年${month}月${day}日`;
}
