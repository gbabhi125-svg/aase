// Preliminary pages: Title, Certificate, Declaration, Abstract, TOC
const fs = require("fs");
const H = require("./build_report.js");
const {
  Paragraph, TextRun, AlignmentType, Table, TableRow, TableCell,
  WidthType, BorderStyle, ImageRun, PageBreak, convertInchesToTwip,
  VerticalAlign,
} = H;

const TNR = H.TNR;
function C(text, opts = {}) { return new TextRun({ text, font: TNR, ...opts }); }
function Pc(children, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 120 },
    children: Array.isArray(children) ? children : [children],
    ...opts,
  });
}

function titlePage() {
  const logoBuf = fs.readFileSync(H.FIG + "pes_logo.png");
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 120 },
      children: [new ImageRun({ data: logoBuf, transformation: { width: 85, height: 104 }, type: "png" })],
    }),
    Pc(C("PES UNIVERSITY", { bold: true, size: 32 })),
    Pc(C("(Established under Karnataka Act No. 16 of 2013)", { bold: true, size: 22 })),
    Pc(C("100-ft Ring Road, Bengaluru - 560 085, Karnataka, India", { bold: true, size: 22 }), { spacing: { after: 600 } }),
    Pc(C("Capstone Project Report (Phase-1)", { bold: true, italics: true, size: 28 })),
    Pc(C("on", { italics: true, size: 24 }), { spacing: { after: 300 } }),
    Pc(C("AASE: Agent Autopsy & Self-Evolution Engine -- A Multi-Agent Framework for", { bold: true, size: 28 })),
    Pc(C("Diagnosing and Regression-Safe Repair of Failing LLM Agents", { bold: true, size: 28 }), { spacing: { after: 500 } }),
    Pc(C("Submitted by", { italics: true, size: 24 })),
    Pc(C("G B ABHILASH - (PES1PG25CA064)", { bold: true, size: 26 }), { spacing: { after: 300 } }),
    Pc(C("August 2026 - December 2026", { bold: true, size: 24 }), { spacing: { after: 400 } }),
    Pc(C("under the guidance of", { size: 24 }), { spacing: { after: 240 } }),
    new Table({
      alignment: AlignmentType.CENTER,
      width: { size: 6000, type: WidthType.DXA },
      columnWidths: [6000],
      borders: {
        top: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
        bottom: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
        left: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
        right: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
        insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: "000000" },
        insideVertical: { style: BorderStyle.SINGLE, size: 2, color: "000000" },
      },
      rows: [
        new TableRow({ children: [new TableCell({
          width: { size: 6000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
          children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [C("Guide Details", { bold: true, size: 22 })] })],
        })] }),
        new TableRow({ children: [new TableCell({
          width: { size: 6000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
          children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [C("Ms. Pooja T S", { size: 22 })] })],
        })] }),
        new TableRow({ children: [new TableCell({
          width: { size: 6000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
          children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [C("Assistant Professor", { size: 22 })] })],
        })] }),
        new TableRow({ children: [new TableCell({
          width: { size: 6000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
          children: [
            new Paragraph({ alignment: AlignmentType.CENTER, children: [C("Department of Computer Applications,", { size: 22 })] }),
            new Paragraph({ alignment: AlignmentType.CENTER, children: [C("PESU, Bengaluru - 560085", { size: 22 })] }),
          ],
        })] }),
      ],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

function certificatePage() {
  const logoBuf = fs.readFileSync(H.FIG + "pes_logo.png");
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 120 },
      children: [new ImageRun({ data: logoBuf, transformation: { width: 85, height: 104 }, type: "png" })],
    }),
    Pc(C("FACULTY OF ENGINEERING", { bold: true, size: 26 })),
    Pc(C("DEPARTMENT OF COMPUTER APPLICATIONS", { bold: true, size: 26 })),
    Pc(C("PROGRAM - MASTER OF COMPUTER APPLICATIONS", { bold: true, size: 26 }), { spacing: { after: 400 } }),
    Pc(C("CERTIFICATE", { bold: true, size: 30, underline: { type: H.UnderlineType.SINGLE } }), { spacing: { after: 300 } }),
    H.P([C("This is to certify that the project entitled", { italics: true, size: 24 })], { align: AlignmentType.CENTER, spacingAfter: 120 }),
    Pc(C("AASE: Agent Autopsy & Self-Evolution Engine -- A Multi-Agent Framework for Diagnosing and Regression-Safe Repair of Failing LLM Agents", { bold: true, size: 24 }), { spacing: { after: 120 } }),
    H.P([C("is a bonafide work carried out by", { italics: true, size: 24 })], { align: AlignmentType.CENTER, spacingAfter: 120 }),
    Pc(C("G B ABHILASH - PES1PG25CA064", { bold: true, size: 24 }), { spacing: { after: 240 } }),
    H.P("in partial fulfillment for the completion of Capstone Project, Phase-1 work in the Program of Study MCA under rules and regulations of PES University, Bengaluru during the period Aug - Dec 2026. The project report has been approved as it satisfies the academic requirements of 3rd semester MCA.", { align: AlignmentType.JUSTIFIED, spacingAfter: 500 }),
    new Table({
      width: { size: 9500, type: WidthType.DXA },
      columnWidths: [4750, 4750],
      borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE }, insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE } },
      rows: [
        new TableRow({ children: [
          new TableCell({ width: { size: 4750, type: WidthType.DXA }, children: [
            new Paragraph({ children: [C("Signature with date", { italics: true, size: 22 })] }),
            new Paragraph({ children: [C("")] }),
            new Paragraph({ children: [C("Guide", { bold: true, size: 22 })] }),
            new Paragraph({ children: [C("Ms. Pooja T S, Assistant Professor", { size: 22 })] }),
            new Paragraph({ children: [C("Department of Computer Applications,", { size: 22 })] }),
            new Paragraph({ children: [C("PES University, Bengaluru - 560085", { size: 22 })] }),
          ]}),
          new TableCell({ width: { size: 4750, type: WidthType.DXA }, children: [
            new Paragraph({ children: [C("Signature with date & Seal", { italics: true, size: 22 })] }),
            new Paragraph({ children: [C("")] }),
            new Paragraph({ children: [C("Chairperson", { bold: true, size: 22 })] }),
            new Paragraph({ children: [C("Dr. Veena S", { size: 22 })] }),
            new Paragraph({ children: [C("Department of Computer Applications,", { size: 22 })] }),
            new Paragraph({ children: [C("PES University, Bengaluru - 560085", { size: 22 })] }),
          ]}),
        ]}),
      ],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

function declarationPage() {
  return [
    Pc(C("DECLARATION", { bold: true, size: 30, underline: { type: H.UnderlineType.SINGLE } }), { spacing: { after: 400 } }),
    H.P([
      C("I, "), C("G B Abhilash", { bold: true }), C(", bearing "), C("PES1PG25CA064", { bold: true }),
      C(" hereby declare that the Capstone project phase-1 entitled, "),
      C("AASE: Agent Autopsy & Self-Evolution Engine -- A Multi-Agent Framework for Diagnosing and Regression-Safe Repair of Failing LLM Agents", { italics: true, bold: true }),
      C(", is an original work done by me under the guidance of "), C("Ms. Pooja T S", { bold: true }),
      C(", Assistant Professor, Department of Computer Applications, PES University, and is being submitted in partial fulfillment of the requirements for completion of 3rd Semester course in the Program of Study MCA. All corrections/suggestions indicated for internal assessment have been incorporated in the report."),
    ], { spacingAfter: 600 }),
    H.P([C("PLACE: ", { bold: true }), C("Bengaluru")], { align: AlignmentType.LEFT, spacingAfter: 200 }),
    H.P([C("DATE: ", { bold: true })], { align: AlignmentType.LEFT, spacingAfter: 600 }),
    H.P([C("<Signature>", { italics: true })], { align: AlignmentType.LEFT, spacingAfter: 120 }),
    H.P([C("G B Abhilash")], { align: AlignmentType.LEFT, spacingAfter: 40 }),
    H.P([C("PES1PG25CA064")], { align: AlignmentType.LEFT, spacingAfter: 0 }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

function acknowledgmentPage() {
  return [
    new Paragraph({ children: [new TextRun("")], spacing: { after: 240 } }),
    Pc(C("ACKNOWLEDGMENT", { bold: true, size: 30 }), { spacing: { after: 500 } }),
    H.P("I take great pleasure in expressing my sincere gratitude to everyone who guided and supported me in completing this project.", { spacingAfter: 320 }),
    H.P("I express my sincere gratitude to the Vice Chancellor of PES University, Dr. J Suryaprasad, and to the Chairperson, Dr. Veena S, Department of Computer Applications, who gave me the opportunity to take up this project.", { spacingAfter: 320 }),
    H.P("I am grateful to my guide, Ms. Pooja T S, Assistant Professor, Department of Computer Applications, who has been a source of inspiration and who provided guidance, encouragement and support throughout the course of this project.", { spacingAfter: 320 }),
    H.P("I also thank the faculty members of the Department of Computer Applications for their suggestions during the review sessions, and my family and friends for their constant encouragement.", { spacingAfter: 700 }),
    H.P([C("G B Abhilash", { bold: true })], { align: AlignmentType.LEFT, spacingAfter: 60 }),
    H.P([C("PES1PG25CA064")], { align: AlignmentType.LEFT, spacingAfter: 0 }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

function abstractPage() {
  return [
    new Paragraph({ children: [new TextRun("")], spacing: { after: 240 } }),
    new Paragraph({ children: [new TextRun("")], spacing: { after: 240 } }),
    Pc(C("ABSTRACT", { bold: true, size: 24 })),
    new Paragraph({ children: [new TextRun("")], spacing: { after: 240 } }),
    new Paragraph({ children: [new TextRun("")], spacing: { after: 240 } }),
    H.P("LLM agents now run customer support queues, enterprise reporting and multi-step automation, and their failures have followed them into all three. They state facts nobody's data supports. They run commands nobody authorized. They lose context partway through a task, loop on retries, or drift away from what the user asked for in the first place. The usual response is manual: someone notices, reads the logs and patches the prompt, with no way of knowing whether that patch broke something else. Two cases show what this costs. Air Canada was held liable in 2024 for a chatbot that invented a refund policy, and in 2023 a US court sanctioned two lawyers over a brief full of citations ChatGPT had fabricated. This project builds AASE, the Agent Autopsy and Self-Evolution Engine, to take that process out of manual hands. It diagnoses a failing agent and repairs it without ever trusting the model's own account of what happened.", { size: 24, spacingAfter: 200 }),
    H.P("Five agents do the work. A Prosecutor and a Defender argue opposite sides of an observed failure. A Coroner rules on one of several predefined failure types, using evidence signals instead of anything the model reports about itself. A Strategy Selector picks the repair approach, and a Surgeon drafts the actual prompt-level fix. That fix does not ship on the Surgeon's say-so. It first has to clear a two-condition regression gate: fix the target failure, and leave every previously passing control task untouched. Repairs that clear the gate are saved into an embedding-indexed Repair Ledger, so the same failure signature never has to go through the whole council twice.", { size: 24, spacingAfter: 200 }),
    H.P("Testing covered controlled synthetic traces and real-world ones, and the two told different stories: 100% diagnostic accuracy on 70 synthetic cases against 34.2% (50 of 146) on pooled real-world traces. That gap is reported here as an open finding. Across two evolution runs, regression-gated repair cut the failure rate from 18.3% to 7.1% with zero unsafe rollouts, against 5.0% for an ungated policy that offers no such guarantee. A held-out generalisation probe went from 2-of-6 to 6-of-6 after repair, while the fixed control tasks stayed at 6-of-6 throughout. The system was also run against a live, previously unseen flight-status agent and a two-node distributed deployment. Of 70 automated software tests covering the confidence-scoring function, the API layer and end-to-end pipeline integration, 69 passed, and the one that failed is documented here as a known limitation. These results suggest that regression-gated, evidence-based repair is a workable and auditable way to make self-improving LLM agents safer to run.", { size: 24, spacingAfter: 0 }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

function tocPage() {
  const L = H.tocLine;
  return [
    Pc(C("CONTENTS", { bold: true, size: 30 }), { spacing: { after: 100 } }),
    new Paragraph({ alignment: AlignmentType.RIGHT, children: [C("Page No.", { bold: true, italics: true, size: 22 })], spacing: { after: 160 } }),

    L("Chapter 1   INTRODUCTION", 1, true),
    L("        1.1  Project Description", 1),
    L("        1.2  Problem Definition", 3),
    L("        1.3  Proposed Solution", 3),
    L("        1.4  Purpose", 4),
    L("        1.5  Scope", 4),
    L("Chapter 2   LITERATURE SURVEY", 5, true),
    L("        2.1  Related Work (Research Paper Summary)", 5),
    L("        2.2  Existing Systems", 9),
    L("Chapter 3   HARDWARE AND SOFTWARE REQUIREMENTS", 11, true),
    L("        3.1  Hardware Requirements", 11),
    L("        3.2  Software Requirements (with versions)", 11),
    L("Chapter 4   SOFTWARE REQUIREMENTS SPECIFICATION", 13, true),
    L("        4.1  Target Audience", 13),
    L("        4.2  Functional Requirements", 13),
    L("        4.3  Requirements Other Than Functional Requirements", 15),
    L("Chapter 5   SYSTEM DESIGN", 17, true),
    L("        5.1  Architecture Diagram", 17),
    L("        5.2  Block Diagram / Context Flow Diagram", 19),
    L("Chapter 6   DETAILED DESIGN", 21, true),
    L("        6.1  Process Flow Diagram with Design Methodology", 21),
    L("        6.2  Use Case Diagram", 22),
    L("        6.3  Sequence Diagram / Activity Diagram", 23),
    L("        6.4  Database Design", 24),
    L("Chapter 7   IMPLEMENTATION", 26, true),
    L("        7.1  Pseudo Code with Description", 26),
    L("        7.2  Screenshots", 29),
    L("Chapter 8   SOFTWARE TESTING", 32, true),
    L("        8.1  Model Testing / User Interface Testing", 32),
    L("        8.2  Manual Test Cases for All Functionalities", 35),
    L("Chapter 9   CONCLUSION", 37, true),
    L("Chapter 10  FUTURE ENHANCEMENTS", 39, true),
    L("Appendix A  BIBLIOGRAPHY (REFERENCES)", 41, true),
    L("Appendix B  USER MANUAL", 43, true),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}


function listOfTablesPage() {
  const L = H.tocLine;
  return [
    Pc(C("LIST OF TABLES", { bold: true, size: 30 }), { spacing: { after: 100 } }),
    new Paragraph({ alignment: AlignmentType.RIGHT, children: [C("Page No.", { bold: true, italics: true, size: 22 })], spacing: { after: 240 } }),
    L("Table 1.1  The five agents of the AASE council: role, method and output", 2),
    L("Table 2.1  Comparison of AASE against the most closely related existing systems", 9),
    L("Table 3.1  Minimum hardware requirements for development and deployment", 11),
    L("Table 3.2  Software requirements with version numbers", 11),
    L("Table 8.1  Automated test suite results by category", 34),
    L("Table 8.2  Console UI logic test cases U01 to U09 and their results", 34),
    L("Table 8.3  Defects found during UI testing, their resolution and covering test IDs", 35),
    L("Table 8.4  Test case scenarios 1 of 3: core diagnosis and validation", 35),
    L("Table 8.5  Test case scenarios 2 of 3: API and system behaviour", 36),
    L("Table 8.6  Test case scenarios 3 of 3: end-to-end repair pipeline", 36),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

function listOfFiguresPage() {
  const L = H.tocLine;
  return [
    Pc(C("LIST OF FIGURES", { bold: true, size: 30 }), { spacing: { after: 100 } }),
    new Paragraph({ alignment: AlignmentType.RIGHT, children: [C("Page No.", { bold: true, italics: true, size: 22 })], spacing: { after: 240 } }),
    L("Figure 5.1  AASE whole-system architecture: Presentation, Application, Data and External layers", 18),
    L("Figure 5.2  AASE context/process flow from trace submission to a logged outcome", 20),
    L("Figure 6.1  Use case diagram for AASE: Operator and Target Agent System", 23),
    L("Figure 6.2  Sequence diagram for the diagnose-and-repair interaction", 24),
    L("Figure 6.3  Document structure of a Repair Ledger entry", 25),
    L("Figure 7.1  Operator console (dark theme), full cycle view", 29),
    L("Figure 7.2  Operator console (light theme), constellation view", 30),
    L("Figure 7.3  Operator console (light theme), evidence panel", 30),
    L("Figure 7.4  Distributed deployment: LAPTOP-B agent node serving Defender and Surgeon", 31),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

module.exports = { titlePage, certificatePage, declarationPage, acknowledgmentPage, abstractPage, tocPage, listOfTablesPage, listOfFiguresPage };
