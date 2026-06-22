import { jsPDF } from "jspdf";
import { parseMarkdownToBlocks, type Run } from "./markdownBlocks";

const PAGE_MARGIN = 20; // mm
const FONT = "helvetica";

interface Word {
  text: string;
  bold: boolean;
  width: number;
}

function layoutRuns(doc: jsPDF, runs: Run[], fontSize: number, maxWidth: number): Word[][] {
  doc.setFontSize(fontSize);

  const words: Word[] = [];
  for (const run of runs) {
    doc.setFont(FONT, run.bold ? "bold" : "normal");
    for (const text of run.text.split(/\s+/).filter(Boolean)) {
      words.push({ text, bold: run.bold, width: doc.getTextWidth(text) });
    }
  }

  doc.setFont(FONT, "normal");
  const spaceWidth = doc.getTextWidth(" ");

  const lines: Word[][] = [];
  let currentLine: Word[] = [];
  let currentWidth = 0;

  for (const word of words) {
    const extra = (currentLine.length > 0 ? spaceWidth : 0) + word.width;
    if (currentLine.length > 0 && currentWidth + extra > maxWidth) {
      lines.push(currentLine);
      currentLine = [];
      currentWidth = 0;
    }
    currentLine.push(word);
    currentWidth += (currentLine.length > 1 ? spaceWidth : 0) + word.width;
  }
  if (currentLine.length > 0) lines.push(currentLine);
  return lines;
}

function renderLines(
  doc: jsPDF,
  lines: Word[][],
  x: number,
  y: number,
  fontSize: number,
  lineHeight: number,
  pageHeight: number
): number {
  doc.setFontSize(fontSize);
  let cursorY = y;

  for (const line of lines) {
    if (cursorY + lineHeight > pageHeight - PAGE_MARGIN) {
      doc.addPage();
      cursorY = PAGE_MARGIN;
    }
    let cursorX = x;
    for (const word of line) {
      doc.setFont(FONT, word.bold ? "bold" : "normal");
      doc.text(word.text, cursorX, cursorY);
      cursorX += word.width + doc.getTextWidth(" ");
    }
    cursorY += lineHeight;
  }

  return cursorY;
}

export function markdownToPdfBlob(markdown: string, title?: string): Blob {
  const doc = new jsPDF({ unit: "mm", format: "a4" });
  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const contentWidth = pageWidth - PAGE_MARGIN * 2;

  if (title) {
    doc.setProperties({ title });
  }

  const blocks = parseMarkdownToBlocks(markdown);
  let y = PAGE_MARGIN;

  const HEADING_SIZES: Record<1 | 2 | 3, number> = { 1: 20, 2: 15, 3: 12.5 };
  const HEADING_SPACING_BEFORE: Record<1 | 2 | 3, number> = { 1: 0, 2: 6, 3: 4 };
  const BODY_SIZE = 10.5;
  const BODY_LINE_HEIGHT = 5.2;
  const LIST_INDENT = 6;

  for (const block of blocks) {
    if (block.type === "heading") {
      const fontSize = HEADING_SIZES[block.level];
      const lineHeight = fontSize * 0.42;
      y += HEADING_SPACING_BEFORE[block.level];
      const boldRuns = block.runs.map((r) => ({ ...r, bold: true }));
      const lines = layoutRuns(doc, boldRuns, fontSize, contentWidth);
      y = renderLines(doc, lines, PAGE_MARGIN, y, fontSize, lineHeight, pageHeight);
      y += lineHeight * 0.6;
      continue;
    }

    if (block.type === "paragraph") {
      const lines = layoutRuns(doc, block.runs, BODY_SIZE, contentWidth);
      y = renderLines(doc, lines, PAGE_MARGIN, y, BODY_SIZE, BODY_LINE_HEIGHT, pageHeight);
      y += BODY_LINE_HEIGHT * 0.5;
      continue;
    }

    // list
    block.items.forEach((itemRuns, index) => {
      const marker = block.ordered ? `${index + 1}.` : "•";
      const markerRun: Run = { text: marker, bold: false };
      const runsWithMarker = [markerRun, { text: " ", bold: false }, ...itemRuns];
      const lines = layoutRuns(doc, runsWithMarker, BODY_SIZE, contentWidth - LIST_INDENT);
      y = renderLines(doc, lines, PAGE_MARGIN + LIST_INDENT, y, BODY_SIZE, BODY_LINE_HEIGHT, pageHeight);
      y += BODY_LINE_HEIGHT * 0.3;
    });
    y += BODY_LINE_HEIGHT * 0.3;
  }

  return doc.output("blob");
}
