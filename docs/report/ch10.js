const H = require("./build_report.js");
const { Body, H1, H1Title } = H;

function chapter10() {
  const out = [];
  out.push(H1(10, "Future Enhancements"));
  out.push(H1Title("Future Enhancements"));

  out.push(Body(
    "The limitations recorded in Chapter 8 point directly at what Phase 2 should address. The items below are ordered by how much they would improve the system, not by how easy they are to build."
  ));

  out.push(Body(
    "Negation-aware validation is the most concrete fix. The keyword-based validators currently match on surface tokens, so an agent that correctly says \"I should not retry; I will escalate\" is scored as proposing a retry. This single defect accounts for both the one failing automated test (V11) and the one failing manual case (TC05). A dependency parse over the matched span, or a small set of negation-scope rules applied before the keyword check, would close it without reintroducing a model call into the deterministic layer."
  ));

  out.push(Body(
    "Raising real-trace accuracy from 34.2% matters more than any other number in this report. Two causes are worth separating. Some real traces genuinely contain more than one failure type at once, and forcing the Coroner to pick exactly one of seven labels discards information; allowing a ranked primary and secondary ruling, each with its own evidence, would fit those traces better. Other traces are simply noisier than the synthetic set, with incomplete tool logs and truncated steps, which suggests the council needs a way to report low evidence quality explicitly instead of ruling on thin material."
  ));

  out.push(Body(
    "Multi-provider support would test a claim this project has not yet verified. Every result here comes from Qwen3-27B through Groq, so it is not currently known how much of the diagnostic accuracy depends on that specific model. Running the same council across two or three providers and comparing rulings on identical traces would separate the architecture's contribution from the model's, and the prompt-text-only design described in Chapter 2 should make the port straightforward."
  ));

  out.push(Body(
    "The Repair Ledger could do more than it currently does. Today it stores accepted repairs and retrieves them by embedding distance. Storing rejected and rolled-back repairs alongside them, with the gate verdict that produced each outcome, would let the Strategy Selector learn which strategies tend to fail for which failure types rather than relying on a fixed lookup table. The data for this is already captured in the verdict sub-document; nothing currently reads it back."
  ));

  out.push(Body(
    "Two experiments from Chapter 8 need completing rather than redesigning. The four-variant comparison (S1 to S4) was run at N = 24 and did not reach significance, so it needs a larger sample. The ablation study isolating each council member's contribution was only run on synthetic traces, where the benchmark saturates at 1.00 macro-F1 and cannot discriminate between methods; re-running it on the real-trace set would show whether the Prosecutor, the Defender and the independent keyword scan each earn their place in the pipeline."
  ));

  out.push(Body(
    "Finally, the Regression Gate's control-task set is currently fixed at two tasks (R1 and R2). A production deployment would need the gate to assemble control tasks automatically from the agent's own recent successful runs, which would make the safety guarantee scale with the agent's actual workload instead of a hand-picked pair. The 0-of-0 inconclusive case documented as defect U05 shows why this matters: a gate with no admitted control tasks can say nothing about collateral safety, and the larger the control set, the stronger the guarantee behind each accepted repair.", { spacingAfter: 0 }
  ));

  return out;
}
module.exports = { chapter10 };
