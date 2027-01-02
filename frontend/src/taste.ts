import type { Aroma, Menu, Taste } from "./api";

export const tasteOption = (menu: Menu, id: Taste) =>
  menu.tastes.find((taste) => taste.id === id)!;

/** 好きな香りに選んだものの仲間は、苦手の候補に出さない。 */
export function offeredDislikes(menu: Menu, taste: Taste, liked: Aroma[]) {
  const { aromas, disliked_tastes } = tasteOption(menu, taste);
  const families = aromas.filter((a) => liked.includes(a.id)).map((a) => a.family);
  return [...disliked_tastes, ...menu.disliked_aromas.filter((d) => !families.includes(d.id))];
}
