const H = require("./build_report.js");
const { Body, H1, H1Title, H2, imgPara, figCaption, FIG } = H;

function chapter6() {
  const out = [];
  out.push(H1(6, "Detailed Design"));
  out.push(H1Title("Detailed Design"));
  out.push(Body(
    "This chapter works through AASE's detailed design: the process-flow methodology, the use-case diagram, the sequence diagram and the database design. Every diagram here came from technical diagramming tools, specifically Graphviz and Matplotlib shape primitives driven by hand-authored scripts following UML notation. None came from an AI image-generation pipeline."
  ));

  out.push(H2("6.1", "Process Flow Diagram with Design Methodology"));
  out.push(Body(
    "AASE is not a supervised-learning project in the usual sense of training and comparing model variants. It orchestrates one pre-trained, Groq-hosted Qwen3-27B model across four reasoning roles (Prosecutor, Defender, Coroner and Surgeon) without training or fine-tuning anything itself. The design methodology here is therefore a decision-flow methodology rather than a model-training one, and Figure 5.2 in Chapter 5 already captures it: trace ingestion, deterministic checking, Repair Ledger lookup, adversarial council diagnosis, confidence scoring, strategy selection and repair drafting, regression verification, and ledger persistence, in that order."
  ));
  out.push(Body(
    "Every stage was built to avoid a single point of unverified trust. The deterministic-checking stage never asks the model under diagnosis whether it succeeded. The council stage never lets the diagnosing agents agree without first arguing opposite positions. Confidence scoring never reports a number the Coroner invented. Verification never deploys a repair without re-running the target task and every control task. Chapter 8 evaluates this methodology, measuring diagnostic accuracy, repair effectiveness and software correctness separately."
  ));
  out.push(Body(
    "Alongside that decision flow, the project followed an eight-stage experimental methodology, and it is worth recording because Chapter 8's results map onto it directly. The baseline is frozen first, fixing the agent and its prompts before any repair runs. A failure dataset is then built, with a fifteen-field record per failure trace, over a library of 1,234 indexed traces combining synthetically injected failures with real annotated ones. Failures are classified hierarchically, at a coarse and a fine level. Four environments compare different diagnosis methods on identical traces, and an ablation measures what each council component contributes. Regression-safe repair then fixes a target without breaking the known-good control tasks R1 and R2. A long-run evolution phase runs many cycles while tracking the failure rate, and a final comparison weighs system variants S1 through S4 against each other."
  ));
  out.push(Body(
    "Evaluation under this methodology answers seven research questions, RQ1 to RQ7, covering diagnostic accuracy and its per-type breakdown, the failure rate before and after repair, rollback and regression counts, and generalisation measured on probe tasks against control tasks. Negative and inconclusive outcomes are reported as findings in their own right rather than omitted, which is why Chapter 8 records the unresolved S1 to S4 comparison and the incomplete ablation alongside the results that did resolve."
  ));
  out.push(Body(
    "One property of this design deserves spelling out. A false reject and a false accept do not cost the same. Wrongly rejecting a repair leaves the agent in a failing state everyone already understands, and the Operator pays only with the time spent diagnosing it again later. Wrongly accepting one pushes an unverified behavioural change into a live agent, which is the Air Canada failure mode from Chapter 1. The methodology in Figure 5.2 therefore leans conservative on purpose. When the evidence is ambiguous, every decision point defaults toward reject or roll-back instead of accept."
  ));
  out.push(Body(
    "The same asymmetry explains why the Regression Gate treats an inconclusive result as a failure to accept rather than a pass by default. The 0-of-0 control-task case discussed in Chapter 7 is this situation, and the system reports it as 'no evidence either way' instead of defaulting to 'safe.' A methodology that rounded an unknown up to a pass would undermine the audit trail the rest of this design depends on."
  ));

  out.push(H2("6.2", "Use Case Diagram"));
  out.push(Body(
    "Figure 6.1 is the use-case diagram for AASE. The Operator is the primary actor, submitting traces, watching the live diagnosis stream, checking evidence and repair strategies, reviewing regression-gate outcomes, checking on distributed nodes and exporting reports. The Target Agent System is a secondary actor that supplies the trace consumed by 'Submit Agent Trace for Diagnosis'. That relationship is modelled as an <<include>> dependency, since every diagnostic use case needs a trace to exist first."
  ));
  out.push(imgPara(FIG + "fig3_usecase.png", 6.0, 4.94));
  out.push(figCaption("6.1", "Use case diagram for AASE, showing the Operator (primary actor) and the Target Agent System (secondary actor)."));

  out.push(H2("6.3", "Sequence Diagram / Activity Diagram"));
  out.push(Body(
    "Figure 6.2 is a UML sequence diagram for the core interaction of diagnosing and repairing a failing trace. It traces the message exchange across the Operator Console, the FastAPI server, the diagnostic council (Prosecutor, Defender and Coroner), the Strategy Selector and Surgeon, the Regression Gate, the Repair Ledger and the external LLM provider. Three alt fragments cover the branch points in the process-flow methodology: convening the council after a deterministic-check failure, applying a stored fix directly on a Repair Ledger hit without reconvening anyone, and the Regression Gate rejecting or rolling back a drafted repair."
  ));
  out.push(imgPara(FIG + "fig4_sequence.png", 6.0, 4.89));
  out.push(figCaption("6.2", "Sequence diagram for the diagnose-and-repair interaction, with alternative fragments for the ledger-hit and regression-gate-failure branches."));

  out.push(H2("6.4", "Database Design"));
  out.push(Body(
    "The Repair Ledger and Run History Store, shown as the Data Layer in Figure 5.1, run on an unstructured embedding-indexed JSON document store instead of a relational database. Each record holds a trace signature, its diagnosis, its repair and its verdict, which together form a nested variable-shaped document rather than a fixed row in a table. This section therefore gives a document-structure description of the stored record in place of an entity-relationship diagram."
  ));
  out.push(Body(
    "Figure 6.3 shows what a single Repair Ledger entry looks like on disk: a root document carrying an entry_id and a creation timestamp, holding four embedded sub-documents. The trace sub-document carries the task description, the failure type and the embedding vector used for similarity lookup. The diagnosis sub-document holds the Coroner's hypothesis, confidence, evidence list and root cause. The repair sub-document has the Surgeon's chosen strategy, the patch diff and its rationale. The verdict sub-document records the Regression Gate's accept, rollback or reject result together with the regression pass and fail counts. Keeping all four embedded in one entry instead of spread across relational tables means every piece of evidence behind a diagnosis sits together and comes back in a single read, which is what the embedding-indexed lookup from Chapter 5 needs in order to return a complete prior case at once."
  ));
  out.push(imgPara(FIG + "fig6_docstruct.png", 6.0, 2.21));
  out.push(figCaption("6.3", "Document structure of a Repair Ledger entry: root document with four embedded sub-documents."));

  return out;
}
module.exports = { chapter6 };
