import { tmpdir } from "node:os";
import { join } from "node:path";
import { defineConfig } from "@playwright/test";

const PORT = 8765;
export const GUARDED = { url: "http://127.0.0.1:8766", phrase: "e2e-no-tame-no-aikotoba" };

const server = (url: string, env: Record<string, string> = {}) => ({
  command: `uv run uvicorn --factory coffee_app.main:app --host 127.0.0.1 --port ${new URL(url).port}`,
  cwd: "../backend",
  url,
  env: {
    GEMINI_API_KEY: "",
    COFFEE_LOG_PATH: join(tmpdir(), "coffee-e2e.jsonl"),
    COFFEE_PHRASE: "",
    ...env,
  },
  reuseExistingServer: false,
});

export default defineConfig({
  testDir: "e2e",
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    viewport: { width: 1280, height: 960 },
    locale: "ja-JP",
  },
  reporter: [["list"]],
  webServer: [
    server(`http://127.0.0.1:${PORT}`),
    server(GUARDED.url, { COFFEE_PHRASE: GUARDED.phrase }),
  ],
});
