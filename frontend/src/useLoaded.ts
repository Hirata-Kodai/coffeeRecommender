import { useCallback, useEffect, useState } from "react";

export type Loaded<T> =
  | { status: "loading" }
  | { status: "ready"; value: T }
  | { status: "failed"; retry: () => void };

/** key が変わるたびに読み直す。古い key の返事は捨てる。 */
export function useLoaded<T>(key: string, load: (signal: AbortSignal) => Promise<T>): Loaded<T> {
  const [attempt, setAttempt] = useState(0);
  const [done, setDone] = useState<{ key: string; attempt: number; value?: T } | null>(null);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).then(
      (value) => {
        if (!controller.signal.aborted) setDone({ key, attempt, value });
      },
      () => {
        if (!controller.signal.aborted) setDone({ key, attempt });
      },
    );
    return () => controller.abort();
    // load は key から決まるので、key だけを見る。
  }, [key, attempt]);

  if (done?.key !== key || done.attempt !== attempt) return { status: "loading" };
  return done.value === undefined
    ? { status: "failed", retry }
    : { status: "ready", value: done.value };
}
