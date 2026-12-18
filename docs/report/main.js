const fs = require("fs");
const H = require("./build_report.js");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Header, Footer, PageNumber, NumberFormat, PageBreak, convertInchesToTwip,
  TabStopType, TabStopPosition,
} = H;

const prelim = require("./prelim.js");
const { chapter1 } = require("./ch1.js");
const { chapter2 } = require("./ch2.js");
const { chapter3 } = require("./ch3.js");
const { chapter4 } = require("./ch4.js");
const { chapter5 } = require("./ch5.js");
const { chapter6 } = require("./ch6.js");
const { chapter7 } = require("./ch7.js");
const { chapter8 } = require("./ch8.js");
const { chapter9 } = require("./ch9.js");
const { chapter10 } = require("./ch10.js");
const { appendixA } = require("./appendixA.js");
const { appendixB } = require("./appendixB.js");

const TNR = H.TNR;
const MARGINS = {
  top: convertInchesToTwip(0.75),
  bottom: convertInchesToTwip(0.75),
  left: convertInchesToTwip(1.25),
  right: convertInchesToTwip(1.0),
};
const PAGE = { size: { width: 12240, height: 15840 } }; // US Letter

function plainHeader() {
  return new Header({ children: [new Paragraph({ children: [new TextRun("")] })] });
}
function plainFooter() {
  return new Footer({ children: [new Paragraph({ children: [new TextRun("")] })] });
}
function mainHeader() {
  return new Header({
    children: [
      new Paragraph({
        border: { bottom: { style: "single", size: 4, color: "888888", space: 4 } },
        children: [
          new TextRun({ text: "AASE: Agent Autopsy & Self-Evolution Engine", font: TNR, size: 18, italics: true }),
          new TextRun({ text: "\tAug - Dec 2026", font: TNR, size: 18, italics: true }),
        ],
        tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
      }),
    ],
  });
}
function mainFooter() {
  return new Footer({
    children: [
      new Paragraph({
        border: { top: { style: "single", size: 4, color: "888888", space: 4 } },
        tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
        children: [
          new TextRun({ text: "PES University, Department of Computer Applications", font: TNR, size: 18 }),
          new TextRun({ text: "\t", font: TNR, size: 18 }),
          new TextRun({ children: [PageNumber.CURRENT], font: TNR, size: 18 }),
        ],
      }),
    ],
  });
}

const doc = new Document({
  styles: {
    default: {
      document: { run: { font: TNR, size: 24 } },
    },
    paragraphStyles: [
      {
        id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: TNR, size: 32, bold: true },
        paragraph: { spacing: { before: 0, after: 480 }, keepNext: true, outlineLevel: 0 },
      },
      {
        id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: TNR, size: 28, bold: true },
        paragraph: { spacing: { before: 240, after: 240 }, keepNext: true, outlineLevel: 1 },
      },
      {
        id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: TNR, size: 26, bold: true, italics: true },
        paragraph: { spacing: { before: 200, after: 160 }, keepNext: true, outlineLevel: 2 },
      },
      {
        id: "Title", name: "Title", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: TNR, size: 36, bold: true },
        paragraph: { spacing: { before: 0, after: 240 }, keepNext: true },
      },
    ],
  },
  sections: [
    {
      properties: {
        page: { ...PAGE, margin: MARGINS },
        titlePage: false,
      },
      headers: { default: plainHeader() },
      footers: { default: plainFooter() },
      children: [
        ...prelim.titlePage(),
        ...prelim.certificatePage(),
        ...prelim.declarationPage(),
        ...prelim.acknowledgmentPage(),
        ...prelim.abstractPage(),
        ...prelim.tocPage(),
        ...prelim.listOfTablesPage(),
        ...prelim.listOfFiguresPage(),
      ],
    },
    {
      properties: {
        page: { ...PAGE, margin: MARGINS, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } },
      },
      headers: { default: mainHeader() },
      footers: { default: mainFooter() },
      children: [
        ...chapter1(),
        ...chapter2(),
        ...chapter3(),
        ...chapter4(),
        ...chapter5(),
        ...chapter6(),
        ...chapter7(),
        ...chapter8(),
        ...chapter9(),
        ...chapter10(),
        ...appendixA(),
        ...appendixB(),
      ],
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync("/home/claude/report/AASE_Capstone_Phase1_Report.docx", buf);
  console.log("wrote AASE_Capstone_Phase1_Report.docx", buf.length, "bytes");
}).catch((e) => {
  console.error("BUILD ERROR:", e);
  process.exit(1);
});
