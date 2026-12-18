const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType,
  ImageRun, Header, Footer, PageNumber, PageNumberFormat, PageBreak,
  SectionType, convertInchesToTwip, LevelFormat, Tab, TabStopType,
  TabStopPosition, VerticalAlign, UnderlineType, NumberFormat
} = require("docx");
const fs = require("fs");

const FIG = "/home/claude/report/figs/";
const TNR = "Times New Roman";

// ---------- low-level helpers ----------
function R(text, opts = {}) {
  return new TextRun({ text, font: TNR, size: 24, ...opts }); // 24 half-points = 12pt
}
function P(children, opts = {}) {
  const { align = AlignmentType.JUSTIFIED, spacingAfter = 200, indentFirst = 0, ...rest } = opts;
  return new Paragraph({
    children: Array.isArray(children) ? children : [R(children)],
    alignment: align,
    spacing: { line: 360, lineRule: "auto", after: spacingAfter }, // 360 twips/20=1.5 line approx (240*1.5)
    indent: indentFirst ? { firstLine: convertInchesToTwip(0.3) } : undefined,
    ...rest,
  });
}
function Body(text, opts = {}) { return P([R(text)], opts); }

function H1(num, title) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    pageBreakBefore: true,
    spacing: { before: 0, after: 120 },
    children: [new TextRun({ text: `Chapter ${num}`, bold: true, font: TNR, size: 28 })],
  });
}
// Second line of a chapter opening: the chapter title in caps.
function H1Title(title) {
  return new Paragraph({
    spacing: { before: 0, after: 400 },
    keepNext: true,
    children: [new TextRun({ text: title.toUpperCase(), bold: true, font: TNR, size: 32 })],
  });
}
function H2(num, title) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 240, after: 240 },
    children: [new TextRun({ text: `${num}  ${title}`, bold: true, font: TNR, size: 28 })],
  });
}
function H3(num, title) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 200, after: 160 },
    children: [new TextRun({ text: `${num}  ${title}`, bold: true, italics: true, font: TNR, size: 26 })],
  });
}

function imgPara(path, widthIn, heightIn, opts = {}) {
  const buf = fs.readFileSync(path);
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 240, after: 120 },
    children: [new ImageRun({ data: buf, transformation: { width: widthIn * 96, height: heightIn * 96 }, type: "png" })],
    ...opts,
  });
}
function figCaption(num, text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 60, after: 280 },
    children: [new TextRun({ text: `Fig. ${num}. ${text}`, font: TNR, size: 20, italics: true })],
  });
}
function tabCaption(num, text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 240, after: 80 },
    children: [new TextRun({ text: `Table ${num}. ${text}`, font: TNR, size: 20, bold: true })],
  });
}

function cell(text, opts = {}) {
  const { width = 2000, bold = false, shade = null, align = AlignmentType.LEFT, size = 20, rowSpan, columnSpan } = opts;
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    shading: shade ? { type: ShadingType.CLEAR, fill: shade } : undefined,
    verticalAlign: VerticalAlign.CENTER,
    rowSpan, columnSpan,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      alignment: align,
      children: [new TextRun({ text, font: TNR, size, bold })],
    })],
  });
}
function row(cells, isHeader = false) { return new TableRow({ children: cells, tableHeader: isHeader, cantSplit: isHeader }); }

function simpleTable(widths, rows) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: widths,
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: "1b2a4a" },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: "1b2a4a" },
      left: { style: BorderStyle.SINGLE, size: 4, color: "1b2a4a" },
      right: { style: BorderStyle.SINGLE, size: 4, color: "1b2a4a" },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: "888888" },
      insideVertical: { style: BorderStyle.SINGLE, size: 2, color: "888888" },
    },
    rows,
  });
}

function refEntry(num, text) {
  return new Paragraph({
    spacing: { after: 160, line: 276 },
    indent: { left: convertInchesToTwip(0.3), hanging: convertInchesToTwip(0.3) },
    children: [new TextRun({ text: `[${num}]  ${text}`, font: TNR, size: 22 })],
  });
}

function tocLine(text, pageNum, bold = false) {
  return new Paragraph({
    spacing: { after: 120 },
    tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX, leader: "dot" }],
    children: [
      new TextRun({ text, font: TNR, size: 24, bold }),
      new TextRun({ children: [new Tab(), `${pageNum}`], font: TNR, size: 24, bold }),
    ],
  });
}

module.exports = {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType,
  ImageRun, Header, Footer, PageNumber, PageNumberFormat, PageBreak,
  SectionType, convertInchesToTwip, LevelFormat, Tab, TabStopType,
  TabStopPosition, VerticalAlign, UnderlineType, NumberFormat,
  R, P, Body, H1, H1Title, H2, H3, imgPara, figCaption, tabCaption, cell, row,
  simpleTable, refEntry, tocLine, FIG, TNR,
};
