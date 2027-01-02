import { expect, test } from "@playwright/test";
import { GUARDED } from "../playwright.config";

test.use({ baseURL: GUARDED.url });

test("合言葉を一度入れれば、次からは聞かれない", async ({ page }) => {
  await page.goto("/");
  const phrase = page.getByLabel("合言葉");
  const enter = page.getByRole("button", { name: "入る" });
  await expect(enter).toBeDisabled();

  await phrase.fill("chigau-aikotoba-desu");
  await enter.click();
  await expect(page.getByRole("alert")).toHaveText("合言葉が違うようです。");

  await phrase.fill(GUARDED.phrase);
  await page.screenshot({ path: "../docs/screenshots/13-entrance.png" });
  await enter.click();
  await expect(page.getByText("いちばん近い味はどれですか。")).toBeVisible();

  await page.reload();
  await expect(page.getByText("いちばん近い味はどれですか。")).toBeVisible();
  await expect(phrase).toHaveCount(0);
});

test("幅320pxのスマホでも合言葉の画面がはみ出さない", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await page.goto("/");
  await expect(page.getByLabel("合言葉")).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBe(0);
  await page.screenshot({ path: "test-results/entrance-mobile.png" });
});
