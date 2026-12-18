const { Document, Packer, Paragraph, TextRun, AlignmentType, ImageRun, convertInchesToTwip } = require("docx");
const fs = require("fs");

const TNR = "Times New Roman";
const R = (t, o = {}) => new TextRun({ text: t, font: TNR, size: o.size || 22, bold: o.bold, italics: o.italics });

const P = (children, o = {}) => new Paragraph({
  alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { line: o.line || 276, lineRule: "auto", after: o.after === undefined ? 160 : o.after },
  indent: o.indent,
  children: Array.isArray(children) ? children : [R(children, o)],
});

const H = (t) => new Paragraph({
  spacing: { before: 240, after: 120 },
  keepNext: true,
  children: [R(t, { bold: true, size: 24 })],
});

const item = (n, t) => new Paragraph({
  alignment: AlignmentType.JUSTIFIED,
  spacing: { line: 276, lineRule: "auto", after: 110 },
  indent: { left: 420, hanging: 420 },
  children: [R(n + "  ", { bold: true }), R(t)],
});

const doc = new Document({
  styles: { default: { document: { run: { font: TNR, size: 22 } } } },
  sections: [{
    properties: {
      page: {
        size: { width: convertInchesToTwip(8.27), height: convertInchesToTwip(11.69) },
        margin: {
          top: convertInchesToTwip(0.85), bottom: convertInchesToTwip(0.85),
          left: convertInchesToTwip(0.85), right: convertInchesToTwip(0.85),
        },
      },
    },
    children: [
      P([R("AASE: Agent Autopsy and Self-Evolution Engine", { bold: true, size: 32 })],
        { align: AlignmentType.CENTER, after: 80 }),
      P([R("A Multi-Agent Framework for Diagnosing and Regression-Safe Repair of Failing LLM Agents", { size: 24 })],
        { align: AlignmentType.CENTER, after: 200 }),
      P([R("G B Abhilash (PES1PG25CA064)", { size: 22 })], { align: AlignmentType.CENTER, after: 40 }),
      P([R("Department of Computer Applications, PES University, Bengaluru 560085", { size: 20, italics: true })],
        { align: AlignmentType.CENTER, after: 40 }),
      P([R("Guide: Ms. Pooja T S, Assistant Professor", { size: 20, italics: true })],
        { align: AlignmentType.CENTER, after: 280 }),

      H("Abstract"),
      P("LLM agents now run customer support queues, enterprise reporting and multi-step automation, and their failures have followed them into all three. They state facts nobody's data supports, run commands nobody authorized, lose context partway through a task, loop on retries, or drift from what the user asked. The usual response is manual: someone reads the logs and patches the prompt, with no way of knowing whether that patch broke something else. Two cases show the cost. Air Canada was held liable in 2024 for a chatbot that invented a refund policy, and in 2023 a US court sanctioned two lawyers over a brief full of citations ChatGPT had fabricated. This paper presents AASE, the Agent Autopsy and Self-Evolution Engine, which diagnoses a failing agent and repairs it without ever trusting the model's own account of what happened. Five agents do the work: a Prosecutor and a Defender argue opposite sides of an observed failure, a Coroner rules on one of seven failure types using evidence signals rather than anything the model reports about itself, a Strategy Selector picks a repair approach, and a Surgeon drafts the prompt-level fix. No fix ships on the Surgeon's say-so. It first has to clear a two-condition regression gate: fix the target failure, and leave every previously passing control task untouched. Accepted repairs are stored in an embedding-indexed Repair Ledger, so the same failure signature never goes through the council twice. On 70 controlled synthetic traces the council classified all 70 correctly, against 50 of 146 (34.2%) on pooled real-world traces, and that gap is reported here as an open finding. Across two evolution runs, regression-gated repair cut the failure rate from 18.3% to 7.1% with zero unsafe rollouts, against 5.0% for an ungated policy carrying no guarantee. A held-out generalisation probe went from 2-of-6 to 6-of-6 after repair while fixed control tasks stayed at 6-of-6. Of 70 automated tests, 69 passed, and the one failure is documented as a known limitation. The results suggest that regression-gated, evidence-based repair is a workable and auditable way to make self-improving LLM agents safer to run."),

      P([R("Keywords: ", { bold: true, size: 20 }),
         R("LLM agents, hallucination, multi-agent debate, failure taxonomy, regression testing, prompt repair, auditability", { size: 20 })],
        { after: 200 }),

      H("Functionalities"),
      item("1.", "Trace ingestion and normalisation. A submitted execution trace, comprising the task description, the numbered intermediate steps and the final output, is queued for diagnosis and routed either through the fast Repair Ledger path or the full council, depending on whether a close-enough prior signature exists."),
      item("2.", "Deterministic pre-validation. Task-specific validators written in ordinary Python run before any LLM call. A trace that passes every check is logged as a non-failure with no diagnostic cost incurred, and the model that failed is never asked whether it succeeded."),
      item("3.", "Adversarial diagnosis. On a failed check with no ledger match, the Prosecutor and Defender argue opposing explanations independently, and the Coroner rules on exactly one of seven failure types: hallucination, prompt injection, memory overflow, reasoning loops, context collapse, goal drift and tool misuse, citing the specific trace step behind the ruling."),
      item("4.", "Evidence-based confidence scoring. Confidence is a weighted sum of four independently checkable signals: clean label parsing, evidence citation, independent trace-keyword agreement and advocate agreement. The full breakdown is shown to the operator instead of a single number the model reports about itself."),
      item("5.", "Strategy selection and repair drafting. A deterministic lookup maps each ruled failure type to one of five repair strategies, and the Surgeon drafts a single targeted prompt clause aimed at the diagnosed failure."),
      item("6.", "Two-condition regression gate. Every drafted repair is re-run against the target task and against control tasks that already passed under the original prompt. The repair is rejected if it does not fix the target, rolled back if it fixes the target but breaks a control task, and accepted only if the target is fixed and every control task still passes."),
      item("7.", "Embedding-indexed repair memory. Accepted repairs are written to a Repair Ledger keyed on the failing check type and task description. New failures query it by embedding distance first, so the council convenes only when nothing close enough exists. A stored entry's self-distance of 0.0000 against a nearest-other distance of 1.5389 confirms the index separates unrelated signatures cleanly."),
      item("8.", "Live operator console. Every pipeline stage streams to a single-page console in real time over Server-Sent Events, and any stored run can be replayed stage by stage. The console distinguishes runs where a repair went live from runs that were only diagnosed."),
      item("9.", "Distributed deployment. The Defender and Surgeon can run on a physically separate machine communicating over HTTP, with no change to the diagnosis-and-repair outcome. Remote response times of 0.71 s and 0.72 s were measured in a validated two-node test."),
      item("10.", "Honest reporting and export. Negative and inconclusive results are reported as explicit findings rather than dropped, and the operator can export a complete diagnostic report containing the failure type, the confidence breakdown, the repair proposed or applied, and the gate's decision."),

      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { before: 260, after: 100 },
        children: [new ImageRun({
          type: "png",
          data: fs.readFileSync("/home/claude/report/figs/fig1_architecture.png"),
          transformation: { width: 460, height: 347 },
        })],
      }),
      P([R("Fig. 1.  ", { bold: true, size: 20 }),
         R("AASE system architecture. The Presentation Layer hosts the operator console; the Application Layer hosts the diagnostic council, the Strategy Selector and Surgeon, and the Regression Gate; the Data Layer holds the Repair Ledger and Run History Store; and the External Provider Layer is the Groq-hosted Qwen3-27B inference API used by all four reasoning agents.", { size: 20 })],
        { align: AlignmentType.CENTER, after: 0 }),
    ],
  }],
});

Packer.toBuffer(doc).then(b => {
  fs.writeFileSync("/home/claude/report/AASE_Paper.docx", b);
  console.log("wrote AASE_Paper.docx", b.length, "bytes");
});
