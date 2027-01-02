const NAME = /\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b/g;
const NUMBER = /\b\d+(?:\.\d+)?\b/g;
const LINK = /https:\/\/[^\s]+/g;

export function translationTokens(source: string) {
  return [...new Set([...(source.match(NAME) || []), ...(source.match(NUMBER) || []), ...(source.match(LINK) || [])])];
}

export function preserveTranslation(source: string, answer: string) {
  const missing = translationTokens(source).filter((token) => !answer.includes(token));
  return missing.length ? `${answer}\n${missing.join(" ")}` : answer;
}
