// Packs the token table o200k_base and the classes of Unicode characters into tokens/table.blood.
//   npm pack tiktoken && tar xzf tiktoken-*.tgz && node tools/pack_tokens.mjs package/encoders/o200k_base.json
// The table is OpenAI's (MIT, from the npm package `tiktoken`).
import { readFileSync, writeFileSync } from "node:fs";
import { deflateSync } from "node:zlib";

const { bpe_ranks } = JSON.parse(readFileSync(process.argv[2], "utf8"));
const byRank = [];
for (const line of bpe_ranks.split("\n")) {
  if (!line) continue;
  const [, offset, ...tokens] = line.split(" ");
  tokens.forEach((t, i) => (byRank[Number(offset) + i] = Buffer.from(t, "base64")));
}
const n = byRank.length;
for (let i = 0; i < n; i++) if (!byRank[i]?.length || byRank[i].length > 255) throw new Error("token " + i);
const words = Buffer.concat([Buffer.from(byRank.map((b) => b.length)), ...byRank]);

// 1 upper case (Lu Lt), 2 lower case (Ll), 3 other letters (Lm Lo), 4 marks, 5 numbers, 6 white space
const classes = [/\p{Lu}|\p{Lt}/u, /\p{Ll}/u, /\p{Lm}|\p{Lo}/u, /\p{M}/u, /\p{N}/u, /\p{White_Space}/u];
const ranges = [];
for (let c = 0; c <= 0x10ffff; c++) {
  if (c >= 0xd800 && c < 0xe000) continue;
  const s = String.fromCodePoint(c);
  const k = classes.findIndex((r) => r.test(s)) + 1;
  if (!ranges.length || ranges.at(-1)[1] !== k) ranges.push([c, k]);
}
const r = Buffer.alloc(ranges.length * 4);
ranges.forEach(([c, k], i) => r.writeUInt32LE(c | (k << 24), i * 4));

const pack = (b) => deflateSync(b, { level: 9 }).toString("base64");
writeFileSync(new URL("../tokens/table.blood", import.meta.url), `/// The token table o200k_base of OpenAI (MIT, see THIRD_PARTY.md) and the classes of Unicode ${process.versions.unicode},
/// packed (zlib, base64) by \`tools/pack_tokens.mjs\`.
namespace bloodbank.tokens

priv const COUNT: u64 = ${n}
priv const WORDS_SIZE: u64 = ${words.length}
priv const WORDS: str = "${pack(words)}"
priv const RANGES_SIZE: u64 = ${r.length}
priv const RANGES: str = "${pack(r)}"
`);
console.log(n, "tokens,", words.length, "bytes,", ranges.length, "ranges");
