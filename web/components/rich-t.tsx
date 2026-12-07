import { Fragment, type ReactNode } from "react";

/**
 * Puts elements (links, bold text) into a translated sentence (WS1). The sentence keeps its
 * placeholders, "I accept the {terms} and have read the {privacy}.", so each language can put the
 * links where its own word order needs them.
 */
export function richT(text: string, parts: Record<string, ReactNode>): ReactNode {
  return text.split(/(\{\w+\})/).map((piece, i) => {
    const m = /^\{(\w+)\}$/.exec(piece);
    return <Fragment key={i}>{m && m[1] in parts ? parts[m[1]] : piece}</Fragment>;
  });
}
