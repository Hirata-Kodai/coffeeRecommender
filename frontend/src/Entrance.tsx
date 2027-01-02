import { type FormEvent, useState } from "react";
import { enter, NotInvited } from "./api";
import { InkFilter, Picture } from "./art";

const PROBLEMS = {
  wrong: "合言葉が違うようです。",
  offline: "つながりませんでした。もう一度お試しください。",
};

export function Entrance({ onEnter }: { onEnter: () => void }) {
  const [phrase, setPhrase] = useState("");
  const [state, setState] = useState<"ready" | "sending" | keyof typeof PROBLEMS>("ready");
  const problem = state === "wrong" || state === "offline" ? PROBLEMS[state] : null;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setState("sending");
    try {
      await enter(phrase);
      onEnter();
    } catch (error) {
      setState(error instanceof NotInvited ? "wrong" : "offline");
    }
  };

  return (
    <>
      <InkFilter />
      <header className="top">
        <strong>マスターの豆えらび</strong>
      </header>
      <section className="counter taste">
        <Picture step="taste" picks={0} />
        <div className="speech">
          <h1>合言葉をどうぞ。</h1>
        </div>
      </section>
      <main>
        <form className="go entrance" onSubmit={submit}>
          <input
            type="password"
            autoComplete="current-password"
            aria-label="合言葉"
            aria-describedby="entrance-problem"
            aria-invalid={state === "wrong"}
            value={phrase}
            onChange={(event) => {
              setPhrase(event.target.value);
              setState("ready");
            }}
          />
          <p id="entrance-problem" role="alert">
            {problem}
          </p>
          <button
            type="submit"
            className="pill primary"
            disabled={!phrase.trim() || state === "sending"}
          >
            入る
          </button>
        </form>
      </main>
    </>
  );
}
