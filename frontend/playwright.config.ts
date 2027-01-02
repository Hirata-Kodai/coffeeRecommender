import { tmpdir } from "node:os";
import { join } from "node:path";
import { defineConfig } from "@playwright/test";

const PORT = 8765;

export default defineConfig({
  testDir: "e2e",
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    viewport: { width: 1280, height: 960 },
    locale: "ja-JP",
  },
  reporter: [["list"]],
  webServer: {
    command: `uv run uvicorn --factory coffee_app.main:app --host 127.0.0.1 --port ${PORT}`,
    cwd: "../backend",
    url: `http://127.0.0.1:${PORT}/api/menu`,
    env: { GEMINI_API_KEY: "", COFFEE_LOG_PATH: join(tmpdir(), "coffee-e2e.jsonl") },
    reuseExistingServer: false,
  },
});
