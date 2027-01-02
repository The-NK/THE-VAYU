import { Component, type ReactNode } from "react";
import { formatAnswer, safeAnswerHref, type AnswerBlock } from "../answerFormat";

export type AnswerCopy = {
  copyCode: string;
  copied: string;
  answerTable: string;
  linkBlocked: string;
  answerRecovered: string;
};

function Inline({ text, blocked }: { text: string; blocked: string }) {
  const parts = text.split(/(`[^`]+`|\$[^$]+\$|https:\/\/[^\s]+|javascript:[^\s]+)/g).filter(Boolean);
  return (
    <>
      {parts.map((part, index) => {
        if (part.startsWith("`") && part.endsWith("`")) {
          return <bdi key={index} dir="ltr"><code>{part.slice(1, -1)}</code></bdi>;
        }
        if (part.startsWith("$") && part.endsWith("$")) {
          return (
            <code key={index} className="answer-math">
              {part}
            </code>
          );
        }
        if (part.startsWith("javascript:")) {
          return <span key={index}>{blocked}</span>;
        }
        if (part.startsWith("https://")) {
          const href = safeAnswerHref(part.replace(/[),.]+$/, ""));
          const tail = part.slice(href ? part.replace(/[),.]+$/, "").length : 0);
          if (!href) return <span key={index}>{blocked}{tail}</span>;
          return (
            <span key={index}>
              <a href={href} rel="noreferrer noopener" target="_blank">
                {href}
              </a>
              {tail}
            </span>
          );
        }
        return (
          <span key={index}>
            {part.split(/(\d+(?:[.,]\d+)?)/g).filter(Boolean).map((piece, pieceIndex) =>
              /^\d/.test(piece) ? <bdi key={pieceIndex} dir="ltr">{piece}</bdi> : piece,
            )}
          </span>
        );
      })}
    </>
  );
}

function Block({
  block,
  copy,
  onCopy,
}: {
  block: AnswerBlock;
  copy: AnswerCopy;
  onCopy: (text: string) => void;
}) {
  if (block.kind === "heading") return <h3 className="answer-heading">{block.text}</h3>;
  if (block.kind === "equation") {
    return (
      <p className="answer-equation">
        <bdi dir="ltr"><code className="answer-math">{block.text}</code></bdi>
      </p>
    );
  }
  if (block.kind === "list") {
    const List = block.ordered ? "ol" : "ul";
    return (
      <List className="answer-list">
        {block.items.map((item) => (
          <li key={item}>
            <Inline text={item} blocked={copy.linkBlocked} />
          </li>
        ))}
      </List>
    );
  }
  if (block.kind === "code") {
    return (
      <div className="answer-code">
        <pre>
          <bdi dir="ltr"><code>{block.text}</code></bdi>
        </pre>
        <button type="button" onClick={() => onCopy(block.text)}>
          {copy.copyCode}
        </button>
      </div>
    );
  }
  if (block.kind === "table") {
    return (
      <div className="answer-table-wrap">
        <table aria-label={copy.answerTable}>
          <thead>
            <tr>
              {block.headers.map((header) => (
                <th key={header} scope="col">
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {block.rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {row.map((cell, cellIndex) => (
                  <td key={`${rowIndex}-${cellIndex}`}>
                    <Inline text={cell} blocked={copy.linkBlocked} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  return (
    <p>
      <Inline text={block.text} blocked={copy.linkBlocked} />
    </p>
  );
}

function hasControlCharacter(text: string) {
  for (const char of text) {
    const code = char.codePointAt(0) ?? 0;
    if (code < 32 && code !== 9 && code !== 10 && code !== 13) return true;
  }
  return false;
}

function answerLang(text: string) {
  const telugu = /[\u0C00-\u0C7F]/.test(text);
  const hindi = /[\u0900-\u097F]/.test(text);
  if (telugu && !hindi) return "te";
  if (hindi && !telugu) return "hi";
  return undefined;
}

export function AnswerBody({ text, copy }: { text: string; copy: AnswerCopy }) {
  if (hasControlCharacter(text)) throw new Error("Answer text cannot be displayed.");
  const blocks = formatAnswer(text);
  const copyBlock = (value: string) => {
    navigator.clipboard?.writeText(value).catch(() => {});
  };
  return (
    <div className="answer-body" lang={answerLang(text)}>
      {blocks.map((block, index) => (
        <Block key={`${block.kind}-${index}`} block={block} copy={copy} onCopy={copyBlock} />
      ))}
    </div>
  );
}

export class AnswerBoundary extends Component<
  { text: string; copy: AnswerCopy; children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return (
        <div className="answer-body">
          <p role="status">{this.props.copy.answerRecovered}</p>
          <pre>{this.props.text}</pre>
        </div>
      );
    }
    return this.props.children;
  }
}
