import { useCallback, useEffect, useState } from "react";

export type Loaded<T> =
  | { status: "loading" }
  | { status: "ready"; value: T }
  | { status: "failed"; error: unknown; retry: () => void };

type Done<T> = { key: string; attempt: number } & ({ value: T } | { error: unknown });

/** key が変わるたびに読み直す。古い key の返事は捨てる。 */
export function useLoaded<T>(key: string, load: (signal: AbortSignal) => Promise<T>): Loaded<T> {
  const [attempt, setAttempt] = useState(0);
  const [done, setDone] = useState<Done<T> | null>(null);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).then(
      (value) => {
        if (!controller.signal.aborted) setDone({ key, attempt, value });
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setDone({ key, attempt, error });
      },
    );
    return () => controller.abort();
    // load は key から決まるので、key だけを見る。
  }, [key, attempt]);

  if (done?.key !== key || done.attempt !== attempt) return { status: "loading" };
  return "error" in done
    ? { status: "failed", error: done.error, retry }
    : { status: "ready", value: done.value };
}
