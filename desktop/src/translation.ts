const NAME = /\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b/g;
const NUMBER = /\b\d+(?:\.\d+)?\b/g;
const LINK = /https:\/\/[^\s]+/g;
const QUOTED = /"([^"]+)"|“([^”]+)”|`([^`]+)`/g;
const TECHNICAL = /\b(?:[A-Z]{2,}[A-Za-z0-9]*|[A-Za-z]+[A-Z][A-Za-z0-9]*)\b/g;

function quotedParts(source: string) {
  return [...source.matchAll(QUOTED)].map((match) => match[1] || match[2] || match[3]).filter(Boolean);
}

export function translationTokens(source: string) {
  return [...new Set([
    ...(source.match(NAME) || []),
    ...(source.match(NUMBER) || []),
    ...(source.match(LINK) || []),
    ...(source.match(TECHNICAL) || []),
    ...quotedParts(source),
  ])];
}

function dropInventedQuotes(source: string, answer: string) {
  return answer.replace(QUOTED, (full, straight, curly, tick) => {
    const inner = straight || curly || tick;
    if (!inner || source.includes(full) || source.includes(`"${inner}"`) || source.includes(`“${inner}”`) || source.includes(`\`${inner}\``)) {
      return full;
    }
    return source.includes(inner) ? inner : full;
  });
}

export function preserveTranslation(source: string, answer: string) {
  const cleaned = dropInventedQuotes(source, answer);
  const missing = translationTokens(source).filter((token) => !cleaned.includes(token));
  return missing.length ? `${cleaned}\n${missing.join(" ")}` : cleaned;
}
