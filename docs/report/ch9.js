const H = require("./build_report.js");
const { Body, H1, H1Title } = H;

function chapter9() {
  const out = [];
  out.push(H1(9, "Conclusion"));
  out.push(H1Title("Conclusion"));

  out.push(Body(
    "This project set out to answer a practical question: can a failing LLM agent be diagnosed and repaired automatically, without the system ever trusting the failing model's own account of what went wrong? AASE answers yes, with conditions worth stating plainly."
  ));

  out.push(Body(
    "The diagnostic side works. On 70 synthetic traces covering all seven failure types, the Prosecutor-Defender-Coroner council classified every one correctly. The same council managed 50 of 146 on pooled real-world traces, or 34.2%, and that figure matters more than the first. Controlled traces confirm the reasoning is sound when a failure is cleanly isolated; messy traces that straddle two or three failure types are where the council currently struggles, and Chapter 8 reports that honestly rather than leading with the synthetic number alone."
  ));

  out.push(Body(
    "The safety side is the stronger result. Across two independent evolution runs the Regression Gate cut the failure rate from a baseline of 18.3% to 7.1% with zero unsafe rollouts, meaning every repair that reached a live prompt was independently confirmed not to have broken a control task. An ungated policy reached a better headline number, 5.0%, with no guarantee attached to it. Those two percentage points are what the guarantee costs, and for anything deployed in front of real users that is a reasonable price. The Air Canada case in Chapter 1 is what an unverified prompt change looks like when it goes wrong."
  ));

  out.push(Body(
    "Three design decisions carried most of the weight. Deterministic Python validators, rather than a second model asked to judge the first, keep every pass/fail call auditable. A confidence score assembled from four independently checkable signals gives the Operator something to inspect instead of a number to believe. The embedding-indexed Repair Ledger makes a diagnosed failure cheap the second time it appears, with a verified self-distance of 0.0000 against a nearest-other distance of 1.5389 confirming the index separates unrelated signatures cleanly."
  ));

  out.push(Body(
    "The system also works outside its own test library. A previously unseen flight-status agent was submitted with no configuration, diagnosed correctly as a hallucination after its data source failed, and repaired with a 238-character clause that made the agent report unavailable data instead of inventing a gate number. The two-node distributed deployment produced identical outcomes to a single-machine run, with the Defender and Surgeon responding in 0.71 s and 0.72 s from the remote node."
  ));

  out.push(Body(
    "Limitations remain, and Chapter 8 records them rather than burying them. Real-trace accuracy of 34.2% is too low for unsupervised production use. The keyword-based validators cannot read negation, so a correct response such as \"I should not retry\" is misread as proposing a retry, which is the single failing automated test case (V11) and the one failing manual case (TC05). The four-variant comparison at N = 24 did not resolve, and the planned ablation study needs a clean re-run on real traces. Taken as a whole, the work supports a narrower claim than full autonomy: regression-gated, evidence-based repair is a workable and auditable foundation for self-improving agents, and it is most useful today as an operator-supervised tool rather than an unattended one.", { spacingAfter: 0 }
  ));

  return out;
}
module.exports = { chapter9 };
