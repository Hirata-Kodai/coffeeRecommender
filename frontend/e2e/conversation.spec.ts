import { expect, type Page, test } from "@playwright/test";

const shot = (page: Page, name: string) =>
  page.screenshot({ path: `../docs/screenshots/${name}.png`, fullPage: true });

const press = (page: Page, name: string) => page.getByRole("button", { name, exact: true }).click();
const done = (page: Page) => press(page, "これでお願いします");
const zone = (page: Page, name: string) =>
  page.getByRole("group", { name: "味の地図" }).getByRole("button", { name });
const liked = (page: Page, name: string) =>
  page.getByRole("group", { name: "好きな香り" }).getByRole("button", { name, exact: true });
const disliked = (page: Page, name: string) =>
  page.getByRole("group", { name: "苦手なもの" }).getByRole("button", { name, exact: true });
const picks = (page: Page) => page.getByRole("article").getByRole("heading");
const stage = (page: Page) => page.getByRole("list", { name: "台の上の豆" }).getByRole("listitem");
const lowered = (page: Page) => page.getByRole("region", { name: "下げた豆" });
const speech = (page: Page) => page.getByRole("heading", { level: 1 });

const overflow = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

async function answerTaste(page: Page, name: string) {
  await page.goto("/");
  await zone(page, name).click();
  await done(page);
}

async function answerDetail(page: Page, like = "おまかせ", dislike = "特になし") {
  await liked(page, like).click();
  await disliked(page, dislike).click();
  await done(page);
}

async function answerBudget(page: Page, budget: string, priceOrder = "お手頃な方から") {
  await press(page, budget);
  await press(page, priceOrder);
  await done(page);
}

test("3つの画面に答えると、3件を理由付きで薦める", async ({ page }) => {
  await page.goto("/");
  await expect(speech(page)).toContainText("いらっしゃい");
  await expect(page.getByText("価格と在庫は2027年1月1日時点です")).toBeVisible();
  await expect(page.getByRole("button", { name: "これでお願いします" })).toBeDisabled();
  await shot(page, "1-map");

  await zone(page, "濃いビターチョコ").click();
  await expect(page.getByText("ビターチョコのように苦く、どっしりした味です。")).toBeVisible();
  await expect(zone(page, "濃いビターチョコ")).toHaveAttribute("aria-pressed", "true");
  await expect(zone(page, "レモンティー")).toBeVisible();
  await shot(page, "2-map-chosen");

  await done(page);
  await expect(speech(page)).toContainText("「濃いビターチョコ」のような味なら、この4つ");
  await expect(stage(page)).toHaveCount(4);
  await expect(liked(page, "おまかせ")).toHaveAttribute("aria-pressed", "true");
  await expect(disliked(page, "特になし")).toHaveAttribute("aria-pressed", "true");
  await liked(page, "ナッツやチョコ").click();
  await expect(liked(page, "おまかせ")).toHaveAttribute("aria-pressed", "false");
  await disliked(page, "果物のようなすっぱさ").click();
  await shot(page, "3-detail");

  await done(page);
  await expect(speech(page)).toContainText("いまの候補は");
  await press(page, "800円まで");
  await expect(page.getByRole("button", { name: "これでお願いします" })).toBeDisabled();
  await press(page, "お手頃な方から");
  await shot(page, "4-budget");

  await done(page);
  await expect(picks(page)).toHaveText(["ハウスブレンド", "ブレンド コクの極み", "ブラジル"]);
  await expect(page.getByRole("article").nth(2)).toContainText("味の近いもう一品");
  await expect(page.getByRole("article").nth(0)).toContainText("苦み寄りで、どっしりした豆です");
  await expect(page.getByRole("article").nth(0)).toContainText("「果物のようなすっぱさ」は記載なし");
  await expect(
    page.getByRole("link", { name: "ハウスブレンドの商品ページを見る" }),
  ).toHaveAttribute("href", /^https:\/\/item\.rakuten\.co\.jp\/dripcoffee\//);

  await page.getByRole("button", { name: /香りと苦手なもの/ }).click();
  await disliked(page, "果物のようなすっぱさ").click();
  await disliked(page, "特になし").click();
  await done(page);
  await expect(picks(page)).toHaveText([
    "ハウスブレンド",
    "ブレンド コクの極み",
    "takechiyoブレンド",
  ]);
  await expect(page.getByRole("article").nth(2)).toContainText("少し寄り道");
  await shot(page, "5-result");
});

test("区画は、進む前なら押すだけで選び直せる", async ({ page }) => {
  await page.goto("/");
  await zone(page, "濃いビターチョコ").click();
  await zone(page, "レモンティー").click();

  await expect(page.getByRole("button", { pressed: true })).toHaveCount(1);
  await expect(page.getByText("レモンティーのようにさわやかで、さらっと飲める味です。")).toBeVisible();
  await done(page);
  await expect(page.getByRole("button", { name: /好きな味/ })).toContainText("レモンティー");
});

test("キーボードだけで最後まで進める", async ({ page }) => {
  await page.goto("/");
  const focusTo = async (name: string) => {
    for (let i = 0; i < 40; i++) {
      await page.keyboard.press("Tab");
      const text = await page.evaluate(() => {
        const now = document.activeElement;
        return now?.getAttribute("aria-label") ?? now?.textContent ?? "";
      });
      if (text.startsWith(name)) return;
    }
    throw new Error(`Tab で届かない: ${name}`);
  };

  await focusTo("濃いビターチョコ");
  await page.keyboard.press("Enter");
  await expect(zone(page, "濃いビターチョコ")).toHaveAttribute("aria-pressed", "true");

  for (const name of [
    "これでお願いします",
    "おまかせ",
    "特になし",
    "これでお願いします",
    "こだわらない",
    "お手頃な方から",
    "これでお願いします",
  ]) {
    await focusTo(name);
    await page.keyboard.press("Enter");
  }
  await expect(picks(page)).toHaveCount(3);
});

test("好きな香りに選んだものと、地図で好きと分かった味は、苦手の候補に出ない", async ({ page }) => {
  await answerTaste(page, "レモンティー");

  await expect(disliked(page, "ビターチョコのような苦み")).toBeVisible();
  await expect(disliked(page, "どっしりした濃さ")).toBeVisible();
  await expect(disliked(page, "果物のようなすっぱさ")).toHaveCount(0);

  await disliked(page, "花や果物の香り").click();
  await liked(page, "ベリーやぶどう").click();
  await expect(disliked(page, "花や果物の香り")).toHaveCount(0);
  await expect(disliked(page, "特になし")).toHaveAttribute("aria-pressed", "true");
});

test("地図の答えを変えると、香りと苦手なものを聞き直す", async ({ page }) => {
  await answerTaste(page, "濃いビターチョコ");
  await answerDetail(page);
  await answerBudget(page, "こだわらない");
  await expect(picks(page)).toHaveCount(3);

  await page.getByRole("button", { name: /好きな味/ }).click();
  await expect(zone(page, "濃いビターチョコ")).toHaveAttribute("aria-pressed", "true");
  await zone(page, "濃いベリージュース").click();
  await done(page);

  await expect(liked(page, "ベリーやぶどう")).toBeVisible();
  await answerDetail(page);
  await expect(picks(page)).toHaveCount(3);
});

test("香りと苦手なものは、何も選ばずに進め、選んだものを外すと元に戻る", async ({ page }) => {
  await answerTaste(page, "濃いビターチョコ");
  await disliked(page, "花や果物の香り").click();
  await disliked(page, "花や果物の香り").click();
  await expect(disliked(page, "特になし")).toHaveAttribute("aria-pressed", "true");
  await done(page);

  await expect(page.getByRole("button", { name: /香りと苦手なもの/ })).toContainText(
    "好き: おまかせ / 苦手: 特になし",
  );
});

test("高めの方からを選ぶと、同じ近さの中で高い豆から薦める", async ({ page }) => {
  await answerTaste(page, "濃いビターチョコ");
  await answerDetail(page);
  await answerBudget(page, "2,000円まで", "高めの方から");
  const high = await picks(page).allTextContents();
  await expect(page.getByRole("button", { name: /100gの予算/ })).toContainText(
    "2,000円まで、高めの方から",
  );

  await page.getByRole("button", { name: /100gの予算/ }).click();
  await expect(page.getByRole("button", { name: "高めの方から", pressed: true })).toBeVisible();
  await press(page, "お手頃な方から");
  await done(page);

  await expect(picks(page).first()).toHaveText("ハウスブレンド");
  expect(high[0]).not.toBe("ハウスブレンド");
});

test("足りない時は緩めるとよい条件を出し、予算だけ変えられる", async ({ page }) => {
  await answerTaste(page, "レモンティー");
  await answerDetail(page, "花やレモン");
  await answerBudget(page, "800円まで");
  await expect(picks(page)).toHaveCount(2);
  await expect(page.getByRole("list", { name: "緩めるとよい条件" })).toContainText(
    "ご予算を1,000円までにすると、3つお薦めできます。",
  );
  await shot(page, "6-not-enough");

  await page.getByRole("button", { name: /100gの予算/ }).click();
  await press(page, "1,000円まで");
  await done(page);

  await expect(picks(page)).toHaveCount(3);
  await expect(page.getByRole("button", { name: /香りと苦手なもの/ })).toContainText("花やレモン");
});

test("下げた豆を台に戻すと、その豆だけ予算を外して並べ直す", async ({ page }) => {
  await answerTaste(page, "濃いビターチョコ");
  await answerDetail(page);
  await answerBudget(page, "800円まで");
  await expect(lowered(page)).toContainText("ご予算を30円超えます");

  await press(page, "気品あるブレンドを台に戻す");
  const restored = page.getByRole("region", { name: "台に戻した豆" });
  await expect(restored).toContainText("いまの並びで4番目");
  await shot(page, "7-restored");

  await press(page, "気品あるブレンドをもう一度下げる");
  await expect(restored).toHaveCount(0);
  await expect(lowered(page)).toContainText("気品あるブレンド");
});

test("おすすめの後に「もう少し苦めがいい」と相談し、最初から話せる", async ({ page }) => {
  await page.goto("/");
  await press(page, "真ん中くらい");
  await done(page);
  await answerDetail(page);
  await answerBudget(page, "1,000円まで");

  await press(page, "もう少し苦めがいい");
  await expect(speech(page)).toContainText("苦");
  await expect(page.getByRole("button", { name: "もう少し苦めがいい", pressed: true })).toBeVisible();
  await shot(page, "8-more-bitter");

  await press(page, "最初から話す");
  await expect(speech(page)).toContainText("いらっしゃい");
  await expect(page.getByRole("button", { pressed: true })).toHaveCount(0);
});

test("「よく分からない」でも、味の違う3件を薦める", async ({ page }) => {
  await page.goto("/");
  await press(page, "よく分からない");
  await expect(page.getByText("味の違う豆を並べます。")).toBeVisible();
  await done(page);
  await expect(disliked(page, "ビターチョコのような苦み")).toBeVisible();
  await expect(disliked(page, "果物のようなすっぱさ")).toBeVisible();
  await answerDetail(page);
  await answerBudget(page, "こだわらない");

  await expect(page.getByText("味の違う一品")).toHaveCount(3);
  await shot(page, "9-unknown");
});

for (const width of [390, 320]) {
  test(`幅${width}pxのスマホでも横にはみ出さない`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    expect(await overflow(page)).toBe(0);
    if (width === 390) await shot(page, "10-mobile-map");
    await zone(page, "香ばしい麦茶").click();
    expect(await overflow(page)).toBe(0);
    await done(page);
    await liked(page, "スパイスや、発酵した香り").click();
    await disliked(page, "特になし").click();
    expect(await overflow(page)).toBe(0);
    if (width === 390) await shot(page, "11-mobile-detail");
    await done(page);
    await answerBudget(page, "2,000円まで");
    await expect(picks(page)).not.toHaveCount(0);
    expect(await overflow(page)).toBe(0);
    if (width === 390) await shot(page, "12-mobile-result");
  });
}

test("サーバーにつながらない時は知らせ、もう一度試せる", async ({ page }) => {
  await page.goto("/");
  await page.route("**/api/table", (route) => route.abort());
  await zone(page, "濃いビターチョコ").click();
  await done(page);
  await expect(page.getByRole("alert")).toBeVisible();

  await page.unroute("**/api/table");
  await press(page, "もう一度試す");
  await expect(stage(page)).toHaveCount(4);
});
