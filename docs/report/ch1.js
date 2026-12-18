const H = require("./build_report.js");
const { P, Body, H1, H1Title, H2, tabCaption, cell, row, simpleTable } = H;

function chapter1() {
  const out = [];
  out.push(H1(1, "Introduction"));
  out.push(H1Title("Introduction"));

  out.push(Body(
    "LLM agents now answer customer questions, assemble enterprise reports and run multi-step workflows with very little human supervision along the way. That autonomy has a cost. Agents state facts nobody's data supports. They follow instructions buried inside a document they were only asked to summarise. They lose the thread partway through a long task, or get stuck in a retry loop that never arrives anywhere. None of this resembles an ordinary software bug. Nothing throws an exception. The agent hands back something confident and wrong, and most deployment pipelines have no step built to catch it."
  ));

  out.push(Body(
    "These risks are no longer hypothetical. In February 2024 a Canadian tribunal held Air Canada liable after its support chatbot invented a bereavement-fare refund policy that had never existed. The airline argued it was not responsible for what its own agent said, and the tribunal rejected that argument (Moffatt v. Air Canada, 2024 BCCRT 149). A year earlier a US district court sanctioned two attorneys who filed a brief containing six court citations ChatGPT had fabricated, none of which anyone had checked (Mata v. Avianca, Inc., No. 22-cv-1461, S.D.N.Y.). The industries differ, the pattern does not. An agent stated something with complete confidence, nothing supported it, and no safety check sat between that output and the person who acted on it."
  ));

  out.push(Body(
    "Work on this problem exists, but it is scattered across several research communities. Hallucination-detection research is mostly content to flag a bad answer and stop there. Debugging copilots surface a similar past issue and sketch a likely fix, then leave the actual repair to an engineer. Prompt-optimisation work chases a single narrow metric instead of building out a taxonomy of failure types. Classic self-healing systems were designed for infrastructure crashes and code faults, which are a poor match for the reasoning failures an LLM agent produces. What no one has put together is the combination: diagnosis that argues both sides, a repair step that is checked for safety, and a memory of what was already fixed. That combination is what this project builds."
  ));

  out.push(H2("1.1", "Project Description"));

  out.push(Body(
    "This project builds AASE, the Agent Autopsy and Self-Evolution Engine. The name is deliberate. AASE treats the whole lifecycle as its job: detecting the failure, diagnosing it adversarially, drafting a targeted repair, checking that the repair is safe, and remembering it for next time. One rule holds across every stage. The model that failed never grades its own work. A deterministic Python checker decides pass or fail, instead of the system asking the model whether it thinks it succeeded. Confidence in a diagnosis comes from independently checkable evidence, never from a number the model reports about itself. A repair ships only once it has been shown empirically to fix the problem without breaking anything that previously worked."
  ));

  out.push(Body(
    "Failures fall into seven types: hallucination, prompt injection, memory overflow, reasoning loops, context collapse, goal drift and tool misuse. When a deterministic check fails and nothing similar sits in memory, three agents go to work. A Prosecutor argues the failure is the agent's own fault. A Defender argues for an external cause, such as a bad tool or missing data. A Coroner reads both arguments alongside the raw trace, rules on exactly one of the seven types and points to the specific evidence behind that call. The reason for making this adversarial is straightforward. A model asked to grade itself has no incentive to surface evidence against its own answer, while two agents arguing opposite sides both have that incentive, each pushing the strongest case it can build. The Coroner then weighs both."
  ));

  out.push(Body(
    "Once a failure type is ruled, a lookup table maps it to a repair strategy and a Surgeon agent drafts one targeted clause to add to the failing prompt. That draft never ships on the Surgeon's say-so. It first has to clear a two-condition Regression Gate. The gate assembles a set of control tasks that already pass under the old prompt, then re-runs the target task and every control task under the proposed fix. The repair is accepted and written into an embedding-indexed Repair Ledger only when the target task is fixed and nothing else broke. A repair that fails to fix the target task is rejected outright. A repair that fixes the target but breaks something else is rolled back. Every repair therefore ends in one of three recorded states, accept, reject or roll back, instead of reaching production unverified. That last outcome is the exact mistake that put Air Canada in front of a tribunal."
  ));

  out.push(Body(
    "Table 1.1 sets out what each of the five agents does, how it does it and what it produces. The agent under test stays separate from the council throughout, and the council never changes anything about it except its prompt.", { spacingAfter: 160 }
  ));
  out.push(tabCaption("1.1", "The five agents of the AASE council: role, method and output"));
  const w1 = [1500, 2600, 3100, 2000];
  out.push(simpleTable(w1, [
    row([cell("Agent", { width: w1[0], bold: true, shade: "d9e0f0" }), cell("What it does", { width: w1[1], bold: true, shade: "d9e0f0" }), cell("How it does it", { width: w1[2], bold: true, shade: "d9e0f0" }), cell("Output", { width: w1[3], bold: true, shade: "d9e0f0" })], true),
    row([cell("Prosecutor", { width: w1[0] }), cell("Argues the failure was the agent's own fault", { width: w1[1], size: 18 }), cell("Reads the step-numbered trace and builds the case against the agent", { width: w1[2], size: 18 }), cell("Argument and verdict \"agent\"", { width: w1[3], size: 18 })]),
    row([cell("Defender", { width: w1[0] }), cell("Argues an outside cause, such as a failed tool or missing data", { width: w1[1], size: 18 }), cell("Same trace, opposite brief: looks for environmental causes", { width: w1[2], size: 18 }), cell("Argument and verdict \"external\"", { width: w1[3], size: 18 })]),
    row([cell("Coroner", { width: w1[0] }), cell("Weighs both cases and rules on the failure type", { width: w1[1], size: 18 }), cell("Picks one of seven types and cites the trace step that supports it", { width: w1[2], size: 18 }), cell("Type, alternative type and itemised confidence", { width: w1[3], size: 18 })]),
    row([cell("Strategy Selector", { width: w1[0] }), cell("Chooses the repair playbook", { width: w1[1], size: 18 }), cell("Deterministic lookup from failure type to strategy", { width: w1[2], size: 18 }), cell("Strategy name and intent", { width: w1[3], size: 18 })]),
    row([cell("Surgeon", { width: w1[0] }), cell("Writes the repair", { width: w1[1], size: 18 }), cell("Given the prompt and the ruled failure type, drafts one targeted clause", { width: w1[2], size: 18 }), cell("Clause and new prompt version", { width: w1[3], size: 18 })]),
  ]));

  out.push(H2("1.2", "Problem Definition"));
  out.push(Body(
    "The trouble with production LLM agents is that their failures do not look like failures to ordinary monitoring. Nothing crashes. The mistake is semantic, and no dashboard catches it as an exception. In practice someone works out why an agent went wrong by reading logs by hand, and the fix that follows is usually a quick prompt edit with no check that it has not broken something that used to work. No widely used tool diagnoses a failure from evidence instead of the model's own account of itself, drafts a repair for it, and verifies that repair before it goes out. This project therefore stacks three problems on top of each other: working out why an agent failed without trusting its own explanation, building a repair aimed at that specific failure, and proving before deployment that the repair has not broken something else."
  ));
  out.push(Body(
    "Two of these three are harder than they look. An engineer reading logs can usually spot that something went wrong, but deciding which of several plausible causes is responsible is a different task entirely. Asking the same model that produced the failure to explain itself does not help either, since it has every incentive to describe its own behaviour charitably. The second difficulty is scale. A prompt edit that fixes one failing task is cheap to write and expensive to get wrong, because there is usually no record of the other tasks the same prompt was handling correctly until someone checks by hand. Any solution has to make diagnosis and verification repeatable and auditable, rather than something only a careful engineer manages on a good day."
  ));

  out.push(H2("1.3", "Proposed Solution"));
  out.push(Body(
    "AASE answers this with a five-agent pipeline (Prosecutor, Defender, Coroner, Strategy Selector, Surgeon) built on three rules that do not get bent. First, a deterministic Python validator written for that specific failure makes every pass/fail call, and the LLM is never asked whether its own answer held up. Second, the Coroner's confidence score is a weighted sum of four separately checkable signals: whether the ruling parsed into a known failure type, whether it cited a specific trace step, whether an independent keyword scan of the trace agreed, and whether the Prosecutor or Defender independently landed on the same type. The score can be pulled apart and audited line by line, so nothing in it is taken on faith. Third, a repair deploys only once it clears the Regression Gate described above, and an accepted repair goes into an embedding-indexed Repair Ledger so the next occurrence of the same failure is fixed immediately, without convening the council again."
  ));

  out.push(H2("1.4", "Purpose"));
  out.push(Body(
    "Most production systems handle this manually, inconsistently, and with no guarantee against regression. AASE exists to close that gap by giving operators a way to find out why an agent failed, build a repair aimed at that specific failure, and ship it only once it has been shown empirically to be safe. The underlying intent is to make the fix as disciplined as the original deployment process was supposed to be. No repair should reach an agent's prompt on less evidence than the organisation would expect before shipping any other change to a production system."
  ));

  out.push(H2("1.5", "Scope"));
  out.push(Body(
    "AASE is built specifically for LLM-agent failure traces. An Operator supplies a trace in one of three ways, by selecting one from the indexed library, by pasting a raw log, or by triggering a live compose run, and any other input format is rejected rather than silently mis-diagnosed. Phase 1 covers the full five-agent council running on a single LLM provider, Groq serving Qwen3-27B. It also covers the seven-type failure taxonomy and its auditable confidence score, the two-condition Regression Gate with its accept, roll-back and reject outcomes, an embedding-indexed Repair Ledger, a FastAPI server exposing REST and Server-Sent-Events endpoints, and an operator console for watching the pipeline live. Four things sit outside that scope: training or fine-tuning the base model, fixing failures that are not prompt-addressable such as a genuinely broken external tool, testing across multiple LLM providers, and multi-user authentication, since this is a single-operator diagnostic console rather than a production product. Chapter 10 records the provider question as future work."
  ));

  return out;
}


module.exports = { chapter1 };
