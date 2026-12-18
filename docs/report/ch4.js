const H = require("./build_report.js");
const { Body, H1, H1Title, H2, tabCaption, cell, row, simpleTable, Paragraph, TextRun, R, AlignmentType, TNR } = H;

function ReqItem(label, text) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 360, lineRule: "auto", after: 160 },
    indent: { left: 360, hanging: 360 },
    children: [
      new TextRun({ text: `${label}  `, bold: true, font: TNR, size: 24 }),
      R(text),
    ],
  });
}

function chapter4() {
  const out = [];
  out.push(H1(4, "Software Requirements Specification"));
  out.push(H1Title("Software Requirements Specification"));
  out.push(Body(
    "This chapter lays out who AASE is built for and what it has to do, functionally and otherwise. Every requirement below traces back to the problem definition in Chapter 1, and every one of them gets checked against the actual implementation and evaluation in Chapters 6 through 8."
  ));

  out.push(H2("4.1", "Target Audience"));
  out.push(Body(
    "The system has one human user role, the Operator. This is an engineer responsible for one or more deployed LLM agents, who reviews whatever AASE diagnoses and repairs on their behalf. Everything the Operator does goes through the console: submitting traces for diagnosis, watching the diagnosis-and-repair pipeline stream stage by stage over Server-Sent Events, inspecting the evidence behind a ruling, and checking the contents of the Repair Ledger. The only other actor is non-human. The Target Agent System, the agent being diagnosed, supplies traces and never touches the console itself."
  ));

  out.push(H2("4.2", "Functional Requirements"));
  out.push(Body(
    "Eleven requirements cover AASE's Operator-facing behaviour, numbered FR-1 through FR-11 below. They fall into three rough groups: how a trace enters the pipeline and gets triaged (FR-1 to FR-4), how a repair gets drafted, verified, and remembered (FR-5 to FR-7), and how the Operator actually sees and controls all of it (FR-8 to FR-11)."
  ));
  out.push(ReqItem("FR-1.", "A submitted execution trace, comprising the task description, the intermediate steps and the final output, is queued for diagnosis. It is routed through either the fast Repair Ledger path or the full council, depending on whether a close-enough prior signature already exists."));
  out.push(ReqItem("FR-2.", "Before any LLM is called, deterministic task-specific validators run against the trace. A trace that already passes every check is logged as a non-failure with no diagnostic cost incurred."));
  out.push(ReqItem("FR-3.", "On a failed check with nothing matching in the ledger, the Prosecutor, Defender, and Coroner are convened; the two advocates argue independently, and the Coroner rules on exactly one of the seven failure types, citing the specific evidence line behind the ruling."));
  out.push(ReqItem("FR-4.", "Confidence in a ruling is computed from four testable signals: clean label parsing, evidence citation, independent trace-keyword agreement and advocate agreement. The system never uses a number the model simply reports, and it shows the Operator the full breakdown instead of a single score."));
  out.push(ReqItem("FR-5.", "Each ruled failure type maps to a repair strategy by deterministic lookup, handed to the Surgeon, which drafts one targeted prompt clause aimed at the diagnosed failure."));
  out.push(ReqItem("FR-6.", "Every drafted repair clears the two-condition Regression Gate before deployment: rejected if it doesn't fix the target task, rolled back if it fixes the target but breaks a control task, accepted only if it fixes the target and every control task still passes."));
  out.push(ReqItem("FR-7.", "Accepted repairs are written to an embedding-indexed Repair Ledger keyed on the failing check type plus the task description; new failures query this ledger by embedding distance first, so the council only convenes when nothing close enough already exists."));
  out.push(ReqItem("FR-8.", "The console streams every pipeline stage to the Operator in real time over Server-Sent Events, and the Operator can replay any stored run stage by stage afterward."));
  out.push(ReqItem("FR-9.", "The Defender and Surgeon can run on a physically separate machine from the console and the rest of the agents, communicating over HTTP, with no change to the diagnosis-or-repair outcome."));
  out.push(ReqItem("FR-10.", "A negative or inconclusive result is reported as an explicit finding rather than dropped. This covers the real-trace diagnostic accuracy, the one failing automated test and any comparison that does not resolve cleanly."));
  out.push(ReqItem("FR-11.", "The Operator can export a complete diagnostic report as a single file (failure type, confidence breakdown, repair proposed or applied, Regression Gate outcome), and the run history always makes clear whether a given diagnosis actually changed the agent's behaviour or only flagged it."));
  out.push(Body(
    "Together these eleven leave the Operator nothing to guess at. Every trace ends in a logged outcome, every diagnosis carries checkable evidence, and every repair traces back to the gate decision that let it through. None of them depend on the Operator trusting the system's internal reasoning on faith. Chapters 6 and 8 needed something concrete to implement and test against, and this list is it."
  ));
  out.push(Body(
    "What the list omits matters too. No requirement asks the system to explain its confidence in natural language or to justify a ruling in a way the Operator has to take on trust. Everything above routes through something checkable instead: a cited trace step, a logged signal breakdown, a control-task pass or fail. The omission is deliberate. A requirement telling the Coroner to 'explain its reasoning convincingly' would have been trivial to write and just as trivial to satisfy with fluent, unverifiable prose, which is the failure mode this project exists to move away from.", { spacingAfter: 240 }
  ));

  out.push(H2("4.3", "Requirements Other Than Functional Requirements"));
  out.push(Body(
    "Eight non-functional requirements round out the specification. Reliability and safety carry most of the weight. The remaining six shape how the system is built, used and scaled, and none of them is allowed to compromise the first two."
  ));
  out.push(Body(
    "Reliability and safety sit at the centre of the design. A deterministic validator makes every pass/fail call about an agent's output, never the model that might itself be failing, so the diagnostic layer's correctness never rides on the correctness of the thing it is diagnosing. Nothing reaches a live prompt without first clearing the Regression Gate from Section 4.2, which means an accepted repair cannot break something that used to work without the system recording it."
  ));
  out.push(Body(
    "Auditability follows from those two. Every confidence score, diagnostic ruling and repair decision has to be fully decomposable into the independent signals or gate outcomes that produced it, so an Operator can trace the reasoning behind any conclusion the system reached."
  ));
  out.push(ReqItem("Performance --", "a representative diagnostic or repair call to a remote agent node completes within roughly one second under the distributed configuration validated in Chapter 7 (0.71 s and 0.72 s observed for the Defender and Surgeon respectively)."));
  out.push(ReqItem("Scalability --", "the Repair Ledger's embedding-index lookup lets diagnostic cost fall as the same failure class recurs across a fleet of agents, since a matched signature bypasses the full council entirely."));
  out.push(ReqItem("Usability --", "the console presents live pipeline state, the evidence behind a diagnosis, and the Repair Ledger's contents through a single-page interface that needs no training beyond familiarity with the seven-type taxonomy."));
  out.push(ReqItem("Maintainability --", "the validators, the confidence-scoring function, and the Regression Gate are ordinary, independently testable Python functions with no embedded model calls, so their correctness can be checked by the automated suite in Chapter 8 without depending on a live LLM response."));
  out.push(Body(
    "Portability closes the list. The diagnostic and repair agents deploy either on one machine or across independent compute nodes communicating over HTTP, with no change to the diagnosis-and-repair outcome. The Defender and Surgeon agents demonstrated this in Chapter 7's distributed test.", { spacingAfter: 0 }
  ));

  return out;
}
module.exports = { chapter4 };
