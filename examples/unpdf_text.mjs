// Run with: pdf-text-torture run -- node examples/unpdf_text.mjs {pdf}
import { readFileSync } from "node:fs";
import { extractText, getDocumentProxy } from "unpdf";

const document = await getDocumentProxy(new Uint8Array(readFileSync(process.argv[2])));
const { text } = await extractText(document, { mergePages: true });
console.log(text);
