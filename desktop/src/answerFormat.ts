export type AnswerBlock =
  | { kind: "prose"; text: string }
  | { kind: "heading"; text: string }
  | { kind: "list"; ordered: boolean; items: string[] }
  | { kind: "code"; text: string }
  | { kind: "table"; headers: string[]; rows: string[][] }
  | { kind: "equation"; text: string };

const FENCE = /^```/;
const HEADING = /^(#{1,3})\s+(.+)$/;
const UL = /^[-*]\s+(.+)$/;
const OL = /^\d+\.\s+(.+)$/;
const EQUATION = /^(\$\$.+\$\$|\$[^$]+\$)$/;

function splitRow(line: string) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isSeparator(line: string) {
  return /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
}

function parseAnswer(source: string): AnswerBlock[] {
  const lines = source.replace(/\r\n/g, "\n").split("\n");
  const blocks: AnswerBlock[] = [];
  const prose: string[] = [];
  let index = 0;
  const flush = () => {
    const text = prose.join("\n").trim();
    prose.length = 0;
    if (text) blocks.push({ kind: "prose", text });
  };
  while (index < lines.length) {
    const line = lines[index];
    if (FENCE.test(line.trim())) {
      flush();
      index += 1;
      const code: string[] = [];
      while (index < lines.length && !FENCE.test(lines[index].trim())) {
        code.push(lines[index]);
        index += 1;
      }
      if (index < lines.length) index += 1;
      blocks.push({ kind: "code", text: code.join("\n") });
      continue;
    }
    const heading = line.match(HEADING);
    if (heading) {
      flush();
      blocks.push({ kind: "heading", text: heading[2].trim() });
      index += 1;
      continue;
    }
    if (EQUATION.test(line.trim())) {
      flush();
      blocks.push({ kind: "equation", text: line.trim() });
      index += 1;
      continue;
    }
    if (line.includes("|") && index + 1 < lines.length && isSeparator(lines[index + 1])) {
      flush();
      const headers = splitRow(line);
      index += 2;
      const rows: string[][] = [];
      while (index < lines.length && lines[index].includes("|") && lines[index].trim()) {
        rows.push(splitRow(lines[index]));
        index += 1;
      }
      blocks.push({ kind: "table", headers, rows });
      continue;
    }
    const unordered = line.match(UL);
    const ordered = line.match(OL);
    if (unordered || ordered) {
      flush();
      const items: string[] = [];
      const listOrdered = !!ordered;
      while (index < lines.length) {
        const item = listOrdered ? lines[index].match(OL) : lines[index].match(UL);
        if (!item) break;
        items.push(item[1]);
        index += 1;
      }
      blocks.push({ kind: "list", ordered: listOrdered, items });
      continue;
    }
    if (!line.trim()) {
      flush();
      index += 1;
      continue;
    }
    prose.push(line);
    index += 1;
  }
  flush();
  return blocks;
}

export function formatAnswer(source: string): AnswerBlock[] {
  try {
    const blocks = parseAnswer(source);
    return blocks.length ? blocks : [{ kind: "prose", text: source }];
  } catch {
    return [{ kind: "prose", text: source }];
  }
}

export function safeAnswerHref(url: string) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.username || parsed.password) return "";
    return parsed.href;
  } catch {
    return "";
  }
}
