import { readFile } from "node:fs/promises";
import path from "node:path";

/** A font for the build-time images (/og.png, /story.png). Satori cannot
 * read woff2, so these are the woff files @fontsource ships. */
export const fontFile = (file: string) =>
  readFile(path.join(process.cwd(), "node_modules/@fontsource", file));

/** Public Sans at the two weights both images use. */
export const publicSans = async () => [
  {
    name: "Public Sans",
    data: await fontFile("public-sans/files/public-sans-latin-400-normal.woff"),
    weight: 400 as const,
  },
  {
    name: "Public Sans",
    data: await fontFile("public-sans/files/public-sans-latin-700-normal.woff"),
    weight: 700 as const,
  },
];
