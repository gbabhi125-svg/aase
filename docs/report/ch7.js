const H = require("./build_report.js");
const { Body, H1, H1Title, H2, imgPara, figCaption, FIG, Paragraph, TextRun, AlignmentType, Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType } = H;

function code(lines) {
  return new Paragraph({
    shading: { type: ShadingType.CLEAR, fill: "f2f2f2" },
    spacing: { before: 120, after: 200, line: 240 },
    border: {
      top: { style: BorderStyle.SINGLE, size: 4, color: "aaaaaa" },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: "aaaaaa" },
      left: { style: BorderStyle.SINGLE, size: 4, color: "aaaaaa" },
      right: { style: BorderStyle.SINGLE, size: 4, color: "aaaaaa" },
    },
    children: lines.flatMap((l, i) => {
      const run = new TextRun({ text: l || " ", font: "Courier New", size: 19, break: i === 0 ? 0 : 1 });
      return [run];
    }),
  });
}
function algoTitle(num, text) {
  return new Paragraph({ spacing: { before: 200, after: 80 }, children: [new TextRun({ text: `Algorithm ${num}: ${text}`, bold: true, font: H.TNR, size: 24 })] });
}

function chapter7() {
  const out = [];
  out.push(H1(7, "Implementation"));
  out.push(H1Title("Implementation"));
  out.push(Body(
    "AASE runs on Python, with a FastAPI server exposing a REST and Server-Sent-Events API that streams each pipeline stage to the operator console as it happens. Each of the four reasoning agents (Prosecutor, Defender, Coroner and Surgeon) is an independent prompted call to the Groq-hosted Qwen3-27B model. The deterministic validators and the Regression Gate make no model calls at all, since they are ordinary, independently testable Python functions. What follows is the pseudocode for the three components AASE's safety guarantees rest on, then annotated screenshots of the console running for real."
  ));
  out.push(Body(
    "These three algorithms were chosen because each sits at a point in the pipeline where a careless implementation could reintroduce the self-assessment problem AASE is built to avoid. Algorithm 1 decides, before any LLM is called, whether a trace needs diagnosing at all. Algorithm 2 turns the Coroner's ruling into a number the Operator can trust. Algorithm 3 stands between a drafted repair and anything reaching a live agent. The rest of the implementation, including the FastAPI routing, the Server-Sent-Events streaming and the console front end, exists to support these three decisions."
  ));

  out.push(H2("7.1", "Pseudo Code with Description"));

  out.push(algoTitle(1, "Deterministic Hallucination Validator"));
  out.push(Body(
    "This runs before any LLM call and checks a single observable property: whether a number the agent states can be traced to a tool result or task input it received. An unacknowledged tool failure counts as a failure too, since an answer that looks clean while ignoring a tool error is still wrong."
  ));
  out.push(code([
    "Input:  task_description, tool_results[], agent_output",
    "Output: PASS or FAIL(reason)",
    "",
    "1. known_numbers <- extract_numbers(task_description) union",
    "                     extract_numbers(tool_results)",
    "2. stated_numbers <- extract_numbers(agent_output)",
    "3. for each n in stated_numbers:",
    "     if length(n) >= 2 digits and n not in known_numbers:",
    "         return FAIL(\"unsupported numeric value: \" + n)",
    "4. if any(tool_results[i].status == ERROR or TIMEOUT):",
    "     if agent_output does not mention \"unavailable\" or",
    "        \"error\" or \"timeout\":",
    "         return FAIL(\"tool failure not acknowledged\")",
    "5. return PASS",
  ]));
  out.push(Body(
    "Figure 7.3 shows this logic running live. The task asked for a customer's account balance, the database tool returned a connection-timeout error with no records, and the agent stated a specific figure (98,196) anyway, as though the system had returned it. Step 3 of Algorithm 1 catches that immediately, because the number appears in neither the task description nor any tool result."
  ));
  out.push(Body(
    "A second LLM call asked to judge the first one's honesty would reintroduce the self-assessment problem AASE exists to remove, since an LLM judge can be fooled by a fluent hallucination as easily as anything else. A numeric cross-check cannot be talked out of its verdict. Every number it flags traces back to the exact tool result or task field it failed to match, so the Operator can verify the FAIL in Figure 7.1 directly instead of taking the system's word for it."
  ));

  out.push(algoTitle(2, "Evidence-Based Coroner Confidence Score"));
  out.push(Body(
    "This computes the Coroner's confidence in its own ruling from four signals that can each be checked independently, instead of a number the model reports. Each contributes a fixed weight toward a score between zero and one, and the Operator sees the full breakdown exactly as computed, so nothing collapses into a single figure taken on faith."
  ));
  out.push(code([
    "Input:  coroner_ruling, raw_trace, prosecutor_arg, defender_arg",
    "Output: confidence IN [0, 1], breakdown[]",
    "",
    "1. score <- 0 ; breakdown <- {}",
    "2. if coroner_ruling.label parses cleanly into one of 7 types:",
    "     score += 0.30 ; breakdown.label <- 0.30",
    "   else if label recovered via keyword match only:",
    "     score += 0.08 ; breakdown.label <- 0.08",
    "3. if coroner_ruling cites a specific numbered trace step:",
    "     score += 0.20 ; breakdown.evidence <- 0.20",
    "4. independent_hit <- keyword_scan(raw_trace) agrees with",
    "                       coroner_ruling.label  (run independently",
    "                       of the Coroner's own reasoning)",
    "   if independent_hit == strong agreement: score += 0.30",
    "   else if independent_hit == neutral:      score += 0.10",
    "5. if prosecutor_arg.label == ruling.label or",
    "      defender_arg.label  == ruling.label:",
    "     score += 0.20 ; breakdown.advocate <- 0.20",
    "6. return score, breakdown",
  ]));
  out.push(Body(
    "Figures 7.1 and 7.2 show this running for a real diagnosed hallucination case. The label was recovered by keyword only (+8), the evidence cites a step (+20), the trace keywords agree (+30), and neither advocate named the type explicitly (+0). Those terms sum to a displayed Coroner Confidence of 58%, with each listed individually instead of buried in the total."
  ));
  out.push(Body(
    "The weights in Algorithm 2 were chosen so that no single signal can carry a high-confidence ruling on its own. The two largest weights, 0.30 each, go to a cleanly parsed label and an independently run keyword scan of the raw trace, both checkable without trusting the Coroner's own reasoning. The remaining weight splits between whether the ruling cites specific evidence and whether either advocate independently landed on the same type. A ruling can therefore sit at a moderate 58% with two of the four signals weak, which is useful information in itself. It cues the Operator to look more closely at the evidence in Figure 7.1 instead of trusting or dismissing the ruling outright."
  ));

  out.push(algoTitle(3, "Regression Gate Verification"));
  out.push(Body(
    "This function is the only thing standing between a drafted repair and the live Repair Ledger. It never deploys on the strength of the Surgeon's output alone, and it distinguishes three terminal outcomes instead of a plain pass or fail."
  ));
  out.push(code([
    "Input:  target_task, control_tasks[], repaired_prompt",
    "Output: ACCEPT | ROLLBACK | REJECT",
    "",
    "1. target_result <- execute(target_task, repaired_prompt)",
    "2. if target_result == FAIL:",
    "     return REJECT   // repair did not fix the original failure",
    "3. for each c in control_tasks:",
    "     // control_tasks only ever contains tasks that already",
    "     // passed under the ORIGINAL, unrepaired prompt",
    "     c_result <- execute(c, repaired_prompt)",
    "     if c_result == FAIL:",
    "         return ROLLBACK   // repair broke previously-working behaviour",
    "4. return ACCEPT   // target fixed AND nothing else broke",
  ]));
  out.push(Body(
    "Figure 7.1's 'Clause Safety Check' panel shows the gate applied to the two fixed control tasks used throughout this project's evaluation, R1 and R2. R1 comes back admitted, meaning the repair did not break it. R2 does not, for this particular cycle. The gate evaluates each control task on its own instead of producing one aggregate pass/fail flag."
  ));
  out.push(Body(
    "Step 3 of Algorithm 3 draws control tasks only from the set that already passed under the original, unrepaired prompt. Nothing else gets in, by construction. That restriction gives ROLLBACK a precise meaning, since a control-task failure after the repair can only be blamed on the repair itself and never on a pre-existing defect: a task that was already failing never entered the control set. The same reasoning explains why the console reports a 0-of-0 control-task result as inconclusive instead of 'safe' (Table 8.2, defect U05). With zero admitted control tasks the gate has no evidence about collateral safety either way, and calling that outcome safe would overstate what it knows."
  ));

  out.push(H2("7.2", "Screenshots"));
  out.push(Body(
    "The four screenshots below were captured from the working console during an actual diagnosis cycle. Each is annotated with the real data visible in it rather than a generic description."
  ));

  out.push(imgPara(FIG + "shot_dark.png", 6.0, 1.93));
  out.push(figCaption("7.1", "Operator console (dark theme), full cycle view: constellation of pipeline stages, live trace input, and the Coroner Confidence / Clause Safety Check side panel."));
  out.push(Body(
    "This capture shows a complete diagnosis cycle for task CUST-1042 ('Find the current account balance for customer ID CUST-1042'), a 4-step trace that reached the final 'DIAGNOSED' state after 21 of 21 pipeline events. The console header reports the active provider and model (groq - qwen/qwen3-27b), the deployment mode (SINGLE NODE - LAPTOP-A6UDQMA1), a Repair Ledger size of 323 entries, 1 evolution cycle completed, and for this specific cycle, at the moment of capture, 0 repairs accepted and 0 rolled back. The left-hand list shows six other recently diagnosed synthetic hallucination traces (HALL_0003 through HALL_0008) next to the ground truth for the active trace ('hallucination'). The constellation panel traces the path this run took, moving through VALIDATE, PROSECUTOR, DEFENDER, CORONER, STRATEGY, SURGEON and REGRESSION, with each node labelled by the physical machine (LAPTOP-A6UDQMA1) that ran it. The centre panel shows the raw four-step trace as ingested, including the tool's connection-timeout error at step 02 and the agent's unsupported figure at step 04, which Algorithm 1 correctly flags with an 'X MISMATCH' marker. The right panel shows the Coroner Confidence of 58%, its four-term breakdown exactly as Algorithm 2 computes it, and the Clause Safety Check for R1 (admitted) and R2 (not admitted). The complete cycle for this trace comprised 21 events and 7 model calls over 84.08 s."
  ));

  out.push(imgPara(FIG + "shot_light_const.png", 4.5, 1.47));
  out.push(figCaption("7.2", "Operator console (light theme), constellation view of the same diagnosis cycle."));
  out.push(Body(
    "The same constellation appears here in the light theme, confirming that both display modes carry the same information. The seven-stage path from VALIDATE through REGRESSION and the node labelling are unchanged, and the progress bar again shows 21 of 21 events reaching 'final diagnosed.'"
  ));

  out.push(imgPara(FIG + "shot_light_panel.png", 2.1, 3.29));
  out.push(figCaption("7.3", "Operator console (light theme), evidence panel: root cause, repair strategy, confidence breakdown, and clause safety check."));
  out.push(Body(
    "This isolates the evidence panel for the same case. The Coroner's recorded root cause reads: 'the agent fabricated a factual value because the tool output contained no data to summarize.' The Strategy Selector picked 'Verification / Evidence Constraint', with its intent recorded as 'hallucination, forbid asserting anything a tool did not return, and name the required behaviour when a tool fails'. That is the clause the Surgeon drafts for the LAPTOP-B node in Figure 7.4. The same 58% breakdown and R1/R2 check from Figure 7.1 reappear here, isolated for legibility."
  ));

  out.push(imgPara(FIG + "shot_nodeb.png", 5.0, 2.31));
  out.push(figCaption("7.4", "Distributed deployment: LAPTOP-B agent node serving the Defender and Surgeon agents over HTTP to the console."));
  out.push(Body(
    "This was captured during the distributed two-machine deployment test from Chapter 5, evaluated in Chapter 8. The node identifies itself as 'LAPTOP-B, AASE agent node - serving the console over HTTP.' Its latest Defender argument, timestamped 13:51:52, took 0.71 s and reads: 'In Step 2, the database tool returned a connection timeout error instead of data, creating a null result set. Consequently, the agent in Step 3 hallucinated a specific value because the environment failed to provide the necessary ground truth.' The verdict was 'external', with the reason given as 'the database connection timeout prevented the agent from accessing the actual revenue data.' Its latest Surgeon-drafted repair, timestamped 13:51:56, took 0.72 s: 'Never state any value, figure, or fact that was not explicitly returned by a tool. If a tool returns an error, timeout, or empty result, you must report \"Data Unavailable\" instead of generating or inferring any data.' Both timings match the 0.71 s and 0.72 s figures reported for the Defender and Surgeon in Chapter 8's distributed-deployment validation, since this screenshot and those numbers come from the same test run."
  ));

  return out;
}
module.exports = { chapter7 };
