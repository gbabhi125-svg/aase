const H = require("./build_report.js");
const { Body, Paragraph, TextRun, HeadingLevel, AlignmentType, R, TNR } = H;

function appendixHeading() {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    pageBreakBefore: true,
    spacing: { before: 0, after: 120 },
    children: [new TextRun({ text: "Appendix B", bold: true, font: TNR, size: 28 })],
  });
}

function stepHeading(text) {
  return new Paragraph({
    spacing: { before: 240, after: 120 },
    keepNext: true,
    children: [new TextRun({ text, bold: true, font: TNR, size: 24 })],
  });
}

function bullet(text) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 360, lineRule: "auto", after: 100 },
    indent: { left: 520, hanging: 260 },
    children: [R("•   " + text)],
  });
}

function appendixB() {
  const out = [];
  out.push(appendixHeading());
  out.push(new Paragraph({
    spacing: { before: 0, after: 400 }, keepNext: true,
    children: [new TextRun({ text: "USER MANUAL", bold: true, font: TNR, size: 32 })],
  }));

  out.push(Body(
    "This manual describes how an Operator runs AASE end to end, from starting the server to exporting a diagnostic report. It assumes the software requirements listed in Table 3.2 are already installed."
  ));

  out.push(stepHeading("Step 1: Start the server"));
  out.push(bullet("Set the Groq API key in the environment before launching, since all four reasoning agents call the hosted model through it."));
  out.push(bullet("Start the FastAPI application with Uvicorn. The server hosts both the REST endpoints and the Server-Sent-Events stream the console reads from."));
  out.push(bullet("Open the console in a browser once the server reports that it is listening. The header should show the active provider and model, the deployment mode, and the current Repair Ledger size."));

  out.push(stepHeading("Step 2: Submit a trace for diagnosis"));
  out.push(bullet("Choose a trace from the built-in library using the left-hand list, or switch to the paste tab and supply your own."));
  out.push(bullet("A pasted trace needs three parts: the task description, the numbered intermediate steps including tool results, and the agent's final output."));
  out.push(bullet("Click diagnose. An empty paste box or an unknown library trace ID is rejected with an explanatory message rather than starting a run (test cases TC07 and TC08 in Chapter 8)."));

  out.push(stepHeading("Step 3: Watch the pipeline run"));
  out.push(bullet("The constellation panel lights up each stage as it executes: VALIDATE, PROSECUTOR, DEFENDER, CORONER, STRATEGY, SURGEON and REGRESSION."));
  out.push(bullet("Each stage node is labelled with the machine that ran it, so in a distributed deployment it is clear which agents executed remotely."));
  out.push(bullet("A trace that passes every deterministic validator stops at VALIDATE and is logged as a non-failure. No diagnostic cost is incurred and no council is convened."));

  out.push(stepHeading("Step 4: Read the diagnosis"));
  out.push(bullet("The centre panel shows the ingested trace with any mismatch markers the validators raised, such as a figure the agent stated that no tool returned."));
  out.push(bullet("The right panel shows the Coroner's ruling, one of seven failure types, together with the specific trace step cited as evidence."));
  out.push(bullet("Expand the Coroner Confidence figure to see its four-term breakdown. A moderate score means some signals were weak, which is a cue to read the evidence rather than to accept or dismiss the ruling outright."));

  out.push(stepHeading("Step 5: Review the repair and gate outcome"));
  out.push(bullet("The evidence panel names the repair strategy chosen for the ruled failure type and shows the clause the Surgeon drafted."));
  out.push(bullet("The Clause Safety Check lists each control task separately, with its own admitted or not-admitted result, instead of one aggregate flag."));
  out.push(bullet("The final status is one of three outcomes. Accepted means the target task was fixed and every control task still passed. Rolled back means the target was fixed but a control task broke. Rejected means the target was not fixed."));
  out.push(bullet("A 0-of-0 control-task result is reported as inconclusive, not safe. With no admitted control tasks the gate has no evidence about collateral safety either way."));

  out.push(stepHeading("Step 6: Export and replay"));
  out.push(bullet("Use the export action to download a single-file diagnostic report containing the failure type, the confidence breakdown, the repair that was proposed or applied, and the gate's decision."));
  out.push(bullet("Open History to replay any stored run stage by stage. The history view distinguishes runs where a repair went live from runs that were only diagnosed, so it is always clear whether a diagnosis changed the agent's behaviour."));

  out.push(stepHeading("Step 7: Running in distributed mode"));
  out.push(bullet("Start an agent node on the second machine. It serves the Defender and Surgeon to the console over HTTP."));
  out.push(bullet("Point the console at that node's address. The header switches from single-node to distributed mode and the constellation labels show which stages ran remotely."));
  out.push(bullet("The diagnosis-and-repair outcome is identical to a single-machine run. Chapter 7 records remote response times of 0.71 s for the Defender and 0.72 s for the Surgeon.", { spacingAfter: 0 }));

  return out;
}
module.exports = { appendixB };
