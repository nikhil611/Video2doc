import { Document, HeadingLevel, Packer, Paragraph, TextRun } from "docx";
import { parseMarkdownToBlocks, type Run } from "./markdownBlocks";

function toTextRuns(runs: Run[]): TextRun[] {
  return runs.map((run) => new TextRun({ text: run.text, bold: run.bold }));
}

const HEADING_LEVELS = {
  1: HeadingLevel.HEADING_1,
  2: HeadingLevel.HEADING_2,
  3: HeadingLevel.HEADING_3,
} as const;

export async function markdownToDocxBlob(markdown: string): Promise<Blob> {
  const blocks = parseMarkdownToBlocks(markdown);

  const paragraphs: Paragraph[] = blocks.flatMap((block) => {
    if (block.type === "heading") {
      return [
        new Paragraph({
          heading: HEADING_LEVELS[block.level],
          spacing: { before: 240, after: 120 },
          children: toTextRuns(block.runs),
        }),
      ];
    }
    if (block.type === "paragraph") {
      return [
        new Paragraph({
          spacing: { after: 160 },
          children: toTextRuns(block.runs),
        }),
      ];
    }
    // list
    return block.items.map(
      (itemRuns) =>
        new Paragraph({
          bullet: block.ordered ? undefined : { level: 0 },
          numbering: block.ordered ? { reference: "ordered-list", level: 0 } : undefined,
          spacing: { after: 80 },
          children: toTextRuns(itemRuns),
        })
    );
  });

  const doc = new Document({
    numbering: {
      config: [
        {
          reference: "ordered-list",
          levels: [
            {
              level: 0,
              format: "decimal",
              text: "%1.",
              alignment: "start",
            },
          ],
        },
      ],
    },
    sections: [{ children: paragraphs }],
  });

  return Packer.toBlob(doc);
}
