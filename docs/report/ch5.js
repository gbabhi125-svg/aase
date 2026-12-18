const H = require("./build_report.js");
const { Body, H1, H1Title, H2, imgPara, figCaption, FIG } = H;

function chapter5() {
  const out = [];
  out.push(H1(5, "System Design"));
  out.push(H1Title("System Design"));
  out.push(Body(
    "This chapter presents AASE's high-level, architectural design: the whole-system architecture diagram and the block/context flow diagram. Both diagrams describe the complete proposed system design, not any single deployment configuration or test; the two-machine distributed deployment discussed in Chapter 7 is a deployment-flexibility validation of this architecture, not the architecture itself."
  ));

  out.push(H2("5.1", "Architecture Diagram"));
  out.push(Body(
    "AASE is organised into four layers. The Presentation Layer is the Operator Console, a web interface providing a live agent-trace viewer, a Repair Ledger panel, a Server-Sent-Events stream of pipeline stages, and evidence cards showing the decomposition of every confidence score. The Application Layer is the FastAPI application server, which hosts the Prosecutor, Defender, and Coroner agents (the diagnostic council), the Strategy Selector and Surgeon (the repair-drafting stage), and the Regression Gate (the safety-verification stage); it exposes a combined REST and Server-Sent-Events API whose principal endpoints are /api/run, /api/stream and /api/history, and it also carries the input normaliser that converts a submitted trace into the standard step format before any validator runs. The Data Layer comprises the Repair Ledger and the Run History Store, an embedding-indexed JSON document store that persists every accepted repair and every completed run. The External/Provider Layer is the Groq-hosted Qwen3-27B inference API, which is the sole LLM provider called by every reasoning agent in the Application Layer. Figure 5.1 shows these four layers and the control- and data-flow paths between them, including the trace-ingestion path by which a target agent-under-diagnosis supplies execution traces into the Application Layer."
  ));
  out.push(imgPara(FIG + "fig1_architecture.png", 6.0, 4.81));
  out.push(figCaption("5.1", "AASE whole-system architecture: Presentation, Application, Data, and External/Provider layers."));

  out.push(Body(
    "Two design decisions in this architecture directly address the problem definition from Chapter 1. First, placing the Regression Gate inside the Application Layer, between the Surgeon's output and the Data Layer, means no repair reaches persistent storage or deployment without passing through a safety check, closing the gap illustrated by the Air Canada incident discussed in Chapter 1. Second, routing every new failure through the Repair Ledger query before the diagnostic council is convened means the system's effective diagnostic cost falls over time as the same class of failure recurs, since a sufficiently close embedding match allows a stored fix to be reused directly."
  ));
  out.push(Body(
    "Testability also argued for this four-layer separation over a simpler monolithic design. The Data Layer and Application Layer communicate through a well-defined JSON document interface, detailed in Chapter 6, so the deterministic validators and the Regression Gate can be exercised directly by the automated test suite in Chapter 8 without a live LLM call or a live console session. That is how 61 of the 70 automated test cases run as fast, fully deterministic unit and integration tests. One boundary remains inherently non-deterministic, the one between the Application Layer and the External/Provider Layer, since it depends on a live language model's response. Isolating that behind a single narrow interface, the shared LLMClient through which every agent reaches the provider, allows the rest of the system's correctness to be verified independently of model variance."
  ));

  out.push(H2("5.2", "Block Diagram / Context Flow Diagram"));
  out.push(Body(
    "Figure 5.2 presents the same system as a context/process-flow diagram, emphasising the decision points a submitted trace passes through rather than the static layer structure shown in Figure 5.1. A submitted trace is first executed against the deterministic validators (the Checker); if the trace passes every applicable check, it is logged as a non-failure and the flow terminates. If a check fails, the Repair Ledger is queried for a sufficiently close prior signature; a ledger hit applies the stored fix directly, bypassing the diagnostic council entirely, while a ledger miss proceeds to the full Prosecutor-Defender-Coroner council, followed by strategy selection, repair drafting by the Surgeon, and verification by the Regression Gate, which yields one of the three accept, roll-back, or reject outcomes described in Chapter 1."
  ));
  out.push(Body(
    "The two figures answer different questions. Figure 5.1 shows where each component lives and what it depends on, while Figure 5.2 shows the order in which a single trace moves through those components at runtime. A trace can take the short path, from Checker to ledger hit and straight out, without touching the council, the Strategy Selector or the Surgeon. That is the cost-amortisation property described in Chapter 2's discussion of the Repair Ledger. The architecture in Figure 5.1 makes the shortcut possible, and the flow in Figure 5.2 takes it."
  ));
  out.push(imgPara(FIG + "fig2_processflow.png", 4.3, 5.82));
  out.push(figCaption("5.2", "AASE context/process flow: decision points from trace submission to a logged diagnosis-and-repair outcome."));

  return out;
}
module.exports = { chapter5 };
