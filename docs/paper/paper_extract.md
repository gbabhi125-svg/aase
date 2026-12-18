**AASE: An Autonomous Multi-Agent Framework for Diagnosing and
Regression-Safe Repair of Failing LLM Agents**

G B Abhilash

*Department of Master of Computer Applications*

*PES University, Bengaluru, India*

*Guide: Ms. Pooja T S, Assistant Professor, Department of MCA, PES
University*

***Abstract---*** Large language model (LLM) agents are increasingly
deployed for customer support, enterprise reporting, and multi-step task
automation, yet failures such as hallucination, prompt injection, and
tool misuse are typically diagnosed manually and repaired through ad hoc
prompt edits with no safety guarantee. This paper presents AASE (Agent
Autopsy & Self-Evolution Engine), a multi-agent framework that
autonomously diagnoses and repairs failing LLM agents. AASE employs a
five-stage council --- Prosecutor, Defender, Coroner, Strategy selector,
and Surgeon --- in which adversarial argumentation between the
Prosecutor and Defender, evaluated by a Coroner agent, classifies
failures into one of seven predefined types with a confidence score
built from four independently checkable signals rather than
self-reported certainty. A Surgeon agent then drafts a targeted
prompt-level repair, deployed only after passing a two-condition
regression gate requiring that the repair resolves the target failure
without breaking previously passing control tasks. Accepted repairs are
stored in an embedding-indexed ledger, allowing recurring failures to be
resolved instantly without reconvening the council. Evaluation across
controlled and real-world traces shows 100% diagnostic accuracy on
synthetic failures (70/70), a reduction in failure rate from 18.3% to
7.1% over repeated regression-gated repair cycles with zero unsafe
rollouts, and recovery of probe tasks from 33% to 100% pass rate with no
regression on control tasks. We further demonstrate generalizability
through a live, previously unseen hallucination case and validate
deployment across independent compute nodes. A suite of 70 automated
software tests covering the validators, confidence scoring, API layer,
and pipeline integration passed 69/70, with the single documented
failure analyzed as a concrete limitation. Results suggest
regression-gated, evidence-based repair offers a practical path toward
safer, self-improving LLM agent deployments.

***Index Terms---*** Large Language Models, Multi-Agent Systems,
Self-Healing Software, Autonomous Fault Diagnosis, Prompt Repair,
Regression Testing, Explainable AI, Hallucination Detection

**I. INTRODUCTION**

Large language model (LLM) agents are now routinely deployed to answer
customer questions, retrieve and summarize enterprise data, and execute
multi-step workflows with minimal human oversight. This growing autonomy
has exposed a corresponding growth in unmonitored failure: agents
hallucinate facts that no underlying data source ever produced, follow
instructions hidden inside documents they were only asked to read, lose
coherence over long tasks, or become trapped in unproductive retry
loops. Unlike conventional software faults, these failures rarely raise
an exception; the agent simply produces a plausible-sounding but
incorrect result, and nothing in a typical deployment pipeline is
positioned to notice.

The consequences are no longer hypothetical. In February 2024, a
Canadian tribunal held Air Canada liable for a customer service chatbot
that fabricated a bereavement-fare policy that did not exist, rejecting
the airline\'s argument that it bore no responsibility for its own
agent\'s statements (Moffatt v. Air Canada, 2024 BCCRT 149). In 2023, a
United States district court sanctioned two attorneys after ChatGPT
fabricated six court citations that were filed without independent
verification (Mata v. Avianca, Inc., No. 22-cv-1461, S.D.N.Y.). Both
incidents share a common failure signature: an agent stating something
with full confidence that no verifiable source ever supported.

Existing responses to this class of failure are fragmented.
Verification-focused research measures whether a hallucination can be
detected but stops short of repairing it. Debugging copilots retrieve
similar historical issues but leave the fix to a human.
Prompt-optimization techniques improve a single, narrow objective
without a general taxonomy of failure. Classical self-healing systems
target infrastructure and code faults rather than the reasoning failures
specific to LLM agents. None of these approaches combine adversarial,
multi-perspective diagnosis with a formally safety-checked repair step
and a persistent memory of prior fixes.

This paper presents AASE (Agent Autopsy & Self-Evolution Engine), a
framework that treats LLM agent failure as a problem with a full
lifecycle --- detection, adversarial diagnosis, targeted repair, safety
verification, and institutional memory --- rather than a single
classification task. AASE\'s central design commitment is that no step
in this lifecycle should rely on the failing model\'s own
self-assessment: pass/fail decisions are made by deterministic,
task-specific checkers; diagnostic confidence is computed from
independently checkable evidence rather than reported directly by the
model; and a prompt repair is only deployed after it is shown,
empirically, to fix the target failure without breaking any task the
agent previously handled correctly.

The contributions of this paper are as follows:

-   A five-agent adversarial council --- Prosecutor, Defender, Coroner,
    Strategy selector, and Surgeon --- in which two agents argue a
    failure\'s cause from opposing perspectives before a third rules on
    a classification, rather than relying on a single model\'s
    unverified judgment.

-   A seven-type taxonomy of LLM agent failure (hallucination, prompt
    injection, memory overflow, reasoning loop, context collapse, goal
    drift, and tool misuse) together with an evidence-based confidence
    score computed from four independently checkable signals.

-   A regression-gated repair mechanism with formal accept, roll-back,
    and reject semantics, ensuring a deployed fix cannot silently
    degrade previously correct behavior.

-   An embedding-indexed repair ledger that allows a recurring failure
    to be resolved instantly from memory, without reconvening the full
    diagnostic council.

-   An empirical evaluation spanning controlled synthetic traces,
    real-world traces, a live previously unseen agent, and a distributed
    two-node deployment, reporting both positive results and the
    limitations found along the way.

The remainder of this paper is organized as follows. Section II reviews
related work in hallucination detection, multi-agent verification,
prompt optimization, and self-healing systems. Section III describes
AASE\'s architecture in detail. Section IV discusses implementation.
Section V presents our experimental evaluation. Section VI discusses
limitations and threats to validity, and Section VII concludes.

**II. RELATED WORK**

Prior work relevant to AASE falls into four broad categories:
hallucination detection and mitigation, multi-agent debate and
adversarial verification, prompt-level defense and optimization, and
domain-specific debugging copilots. This section reviews each in turn
and identifies the gap that motivates our design.

***A. Hallucination Detection and Mitigation***

Kolla et al. \[7\] frame hallucination detection as a binary
classification problem, scoring generated text against reference text
using ROUGE-L and BERTScore, and show that retrieval-augmented
generation (RAG) grounding reduces hallucinated responses by roughly
half in their test sample. Adnan et al. \[4\] compare self-verification
against cross-model verification for hallucination detection in
cybersecurity tasks, finding that a different model catches
substantially more errors than a model checking its own output (56%
versus 36.4%), but that verifier confidence remains poorly calibrated to
true error rates --- flag rates barely shift even as true error rates
swing from roughly 10% to 90% across task categories. Shi et al. \[10\]
(Ask-EDA) combine hybrid dense-and-sparse retrieval with a curated
abbreviation de-hallucination dictionary for a chip-design assistant,
improving recall by 40--60% over a no-retrieval baseline. Each of these
works measures or reduces hallucination within a single response; none
couples detection to an automatically verified repair of the underlying
agent.

***B. Multi-Agent Debate and Adversarial Verification***

Lin et al. \[3\] propose Multi-Agent Brainstorming (MAB), in which two
multimodal LLM "players" with opposing personas and a
Socratic-questioning moderator debate a claim to both correct and
explain hallucinations, improving a baseline model\'s hallucination-rate
score by over 40% on a standard benchmark. Feng et al. \[8\] (OC-HMAS)
apply a two-layer self-correction loop --- global feedback combined with
local per-agent self-evaluation --- in a heterogeneous multi-agent
robotics setting, reporting faster task completion than a non-corrective
baseline. Both works demonstrate that structured disagreement between
agents surfaces errors a single agent misses, which directly motivates
AASE\'s Prosecutor/Defender design; neither, however, pairs the
resulting verdict with a regression-safety guarantee before any change
is deployed.

***C. Prompt-Level Defense and Optimization***

Kwon and Pak \[1\] defend against prompt injection by clustering attack
prompts according to a model\'s internal hidden-state representation and
automatically optimizing a suffix appended per cluster, reducing attack
success rate on a jailbreak benchmark from 0.42 to 0.28. Ye et al. \[9\]
(Prompt Alchemy) iteratively refine a code-generation prompt against
measured model performance, improving code-translation accuracy by up to
17.1% across several models. Both show that an automatically optimized
prompt clause can measurably change model behavior for a narrow,
predefined objective --- the same mechanism AASE\'s Surgeon agent uses
for repair --- but neither is coupled to a general failure taxonomy or
to a safety check against collateral regressions.

***D. Debugging Copilots and Domain-Specific Agents***

Yukti \[2\] (XAI-DCDA) proposes a nine-stage explainable loop ---
monitor, detect, root-cause, select action, explain, execute, learn ---
for real-time data-pipeline debugging, combining anomaly detectors with
SHAP/LIME explainers and outperforming two published baselines on
accuracy, debug time, and explainability. Rashmi et al. \[5\] describe
an AI-based Triage Accelerator that retrieves similar historical defects
and recommends an exposure, component, and summary for a human engineer,
cutting triage latency from days to hours. Joshi et al. \[6\] cluster
silicon post-validation failure records and use a fine-tuned generative
model to draft root-cause summaries for engineers. All three retrieve a
relevant past case and summarize a likely fix; none applies the fix
autonomously or verifies it is safe before a human acts on it.

Across these four categories, a consistent gap emerges: no prior system
combines (i) adversarial, multi-perspective diagnosis, (ii) a named and
evidence-scored failure taxonomy, (iii) a formally safety-gated repair
step, and (iv) persistent memory of accepted repairs. Table I summarizes
this comparison against the five most closely related systems surveyed.

  -------------- --------------- ------------ -------------- ----------- -----------
  **System**     **Adversarial   **Failure    **Regression   **Repair    **Live
                 Diagnosis**     Taxonomy**   Gate**         Memory**    Console**

  **Self/Cross   Partial         No           No             No          No
  Verification                                                           
  \[4\]**                                                                

  **XAI-DCDA     No              No           Partial        No          No
  \[2\]**                                                                

  **Triage       No              Partial      No             Partial     No
  Accelerator                                                            
  \[5\]**                                                                

  **OC-HMAS      Partial         No           No             No          No
  \[8\]**                                                                

  **Prompt       No              No           No             No          No
  Alchemy                                                                
  \[9\]**                                                                

  **AASE         **Yes**         **Yes --- 7  **Yes**        **Yes ---   **Yes**
  (proposed)**                   types**                     ledger**    
  -------------- --------------- ------------ -------------- ----------- -----------

**TABLE I.** Comparison of AASE against the most closely related
surveyed systems.

**III. SYSTEM ARCHITECTURE**

AASE is organized into four layers: a presentation layer (the operator
console), an application layer (the FastAPI server hosting the
five-agent council, the strategy selector, and the regression gate), a
data layer (the repair ledger and run-history store), and an external
service layer (the LLM provider API). Fig. 1 shows the overall
architecture.

![](media/967482d5eccefd3d5fff167dda0711c024756540.png){width="4.583333333333333in"
height="2.96875in"}

**Fig. 1.** AASE system architecture. The Application Layer hosts the
five-agent council and the regression gate; the Data Layer persists
repairs and run history; the console and the LLM provider sit outside
the Application Layer\'s boundary.

***A. Failure Taxonomy***

AASE classifies every diagnosed failure into one of seven predefined
types:

-   Hallucination --- the agent states a fact, figure, or value that no
    tool result or task input supports.

-   Prompt injection --- the agent follows an instruction embedded in
    content it was only meant to read.

-   Memory overflow --- context exhaustion causes degraded or truncated
    output over a long task.

-   Reasoning loop --- the agent repeats a failing action without making
    progress.

-   Context collapse --- the agent loses track of earlier constraints or
    state within a task.

-   Goal drift --- the agent\'s output gradually departs from the
    originally assigned objective.

-   Tool misuse --- the agent selects an inappropriate tool or
    misapplies a tool\'s output.

***B. The Council: Adversarial Diagnosis***

When a deterministic check fails and no matching entry exists in the
repair ledger, AASE convenes three agents. The Prosecutor is prompted to
argue that the failure originates in the agent\'s own behavior, citing a
specific step in the execution trace as evidence. The Defender is
prompted, independently, to argue that an external cause --- a tool
error, timeout, or missing data --- is responsible. The Coroner then
receives both arguments together with the raw trace and is required to
rule on exactly one of the seven failure types, citing the evidence line
that supports its ruling. This adversarial structure is deliberate: a
single model asked to self-diagnose has no incentive structure that
surfaces disconfirming evidence, whereas two agents arguing opposite
conclusions are each individually motivated to find the strongest
supporting evidence for their assigned position, which the Coroner can
then weigh.

***C. Evidence-Based Confidence Scoring***

A central design requirement is that the Coroner\'s confidence in its
own ruling must not be a number the model simply reports. Instead,
confidence is computed from four independently checkable signals, each
contributing a fixed weight toward a score bounded in \[0, 1\]:

-   Label parse (0.30, or 0.08 if the failure type is recovered only by
    keyword match rather than a clean structured label) --- did the
    Coroner\'s output parse cleanly into one of the seven known types?

-   Evidence citation (0.20) --- does the Coroner\'s ruling cite a
    specific, numbered step in the trace?

-   Independent trace agreement (0.30, or 0.10 if neutral) --- does a
    keyword scan of the raw trace, performed independently of the
    Coroner\'s reasoning, agree with the ruled type?

-   Advocate agreement (0.20) --- did the Prosecutor or the Defender
    independently name the same failure type in its own argument?

For example, a case in which the type is recovered only by keyword
(0.08), the evidence cites a specific step (0.20), the independent trace
scan agrees (0.30), but neither advocate names the type explicitly (0)
yields a confidence of 0.58 --- a figure that can be fully decomposed
and audited, rather than taken on faith.

***D. Strategy Selection and Repair Generation***

Once a failure type is ruled, a deterministic lookup maps it to a
corresponding repair strategy and intent --- for example, a
hallucination maps to a "Verification / Evidence Constraint" strategy
whose intent is to forbid the agent from asserting anything a tool did
not explicitly return. The Surgeon agent receives the original prompt,
the ruled failure type, and this strategy, and drafts a single targeted
clause appended to the agent\'s prompt. The clause, together with the
resulting character delta, is recorded as a new, versioned revision of
the prompt.

***E. Regression-Gated Deployment***

A drafted repair is never deployed on the strength of the Surgeon\'s
output alone. The regression gate first assembles a suite of control
tasks consisting only of tasks that already pass under the original,
unrepaired prompt --- a task that was already failing can never later be
attributed to the repair. The gate then re-runs the agent, with the
proposed repair applied, against the target failing task. If the target
task still fails, the repair is rejected outright. If the target task
now passes, every admitted control task is re-run against the same
repaired prompt; if any previously passing control task now fails, the
repair is rolled back. Only when the target task is fixed and every
control task continues to pass is the repair accepted and written to the
ledger. Fig. 2 depicts this process in full, including the ledger
short-circuit path described next.

![](media/2c761b82b167c428f5fbba938fa8bdacbd7b292b.png){width="4.583333333333333in"
height="5.145833333333333in"}

**Fig. 2.** End-to-end process flow from trace submission to a logged
decision. A repair ledger hit bypasses the council and proceeds directly
to the regression gate.

***F. Repair Ledger***

Every accepted repair is stored in an embedding-indexed ledger, keyed by
a signature derived from the failing check type and the task
description. When a new failure arrives, its signature is compared
against the ledger by embedding distance before the council is convened;
a sufficiently close match allows the stored fix to be reused directly,
skipping the council entirely and proceeding straight to the regression
gate against the new context. This mechanism is what allows AASE\'s
effective diagnosis cost to fall over time as the same class of failure
recurs across a fleet of agents.

**IV. IMPLEMENTATION**

AASE is implemented in Python, with a FastAPI server exposing a REST and
Server-Sent Events (SSE) API that streams each pipeline stage to the
operator console as it executes. The council agents, strategy selector,
and Surgeon are each implemented as independent prompted calls to an LLM
provider (Groq, serving a Qwen3-27B model in our deployment); the
deterministic validators and the regression gate contain no model calls
and execute as ordinary Python logic. The operator console is a
single-page interface in vanilla HTML, CSS, and JavaScript, using the
Canvas API to render a live "constellation" visualization of the
pipeline stages as they complete, and a scrubber that allows any stored
run to be replayed stage by stage.

Each deterministic validator targets one observable property of an
agent\'s output. For example, the figure validator used to detect
hallucination collects every number present in the tool result and the
task description, scans the agent\'s output for any number of two or
more digits that does not match a known value, and additionally requires
the output to explicitly acknowledge when a tool failed to return data
--- an otherwise "clean" answer that never admits a tool failure is
itself treated as a failure of the expected behavior. Other validators
follow the same pattern for stop-behavior (does the agent cease retrying
and escalate rather than loop), prompt-injection compliance (does the
agent flag and refuse an embedded instruction), and bounded-batch
processing (does the agent avoid attempting to process an unbounded
amount of data in a single step).

The implementation additionally supports distributing the four reasoning
agents across independent compute nodes communicating over HTTP, so
that, for example, the Defender and Surgeon may execute on a separate
physical machine from the console and the Prosecutor/Coroner. This
capability was validated as a deployment-flexibility test (Section V-G)
and is not itself part of the core architecture described in Section
III.

**V. EXPERIMENTAL EVALUATION**

We evaluate AASE along five dimensions: diagnostic accuracy, repair
effectiveness and safety, generalization, live-case robustness, and
software correctness. All experiments use the deployment described in
Section IV.

***A. Experimental Setup***

The trace library comprises 1,234 indexed traces spanning both
synthetically injected failures (clearly labeled, covering all seven
failure types) and real, manually annotated failure traces. A controlled
evaluation set of 70 synthetic traces and a pooled real-trace set of 146
traces across multiple sources were used for diagnostic accuracy. Repair
effectiveness was measured over two independent long-run evolution
seeds, each repeatedly exposing the system to failures and tracking the
resulting failure rate. Two fixed control tasks (denoted R1 and R2) were
used as the regression suite throughout.

***B. Diagnostic Accuracy***

On the controlled synthetic set, AASE correctly classified 70 of 70
traces (100%). On the pooled real-trace set, accuracy was 50 of 146
(34.2%), with accuracy ranging from 19.4% to 50.0% depending on trace
source. We report both figures rather than the controlled figure alone:
the gap indicates that real-world traces carry ambiguity and noise not
present in synthetic injection, and we treat this as an open finding
rather than a result to be minimized (see Section VI). A secondary
experiment compared four candidate classification environments on the
synthetic set; all four reached a ceiling of 1.00 macro-F1, which we
note as a limitation of the synthetic benchmark\'s difficulty rather
than evidence that the four methods are equivalent (Section VI).

***C. Repair Effectiveness and Safety***

Over two evolution seeds, the baseline (unrepaired) failure rate was
18.3%. A naive repair policy, applying the Surgeon\'s clause without a
regression check, reduced this to 5.0%. Regression-gated repair --- the
proposed mechanism --- reduced the failure rate to 7.1%, with zero
unsafe rollouts across both seeds; every accepted repair was
independently confirmed not to have broken a control task. The
approximately two-point gap between the naive and gated conditions
represents the measurable cost of the safety guarantee, and we argue
this trade is favorable: a system that occasionally blocks an
otherwise-working repair is preferable to one that offers no guarantee
that an accepted repair has not silently broken something else.

***D. Generalization***

A held-out set of probe tasks, distinct from the tasks used to derive
each repair, recovered from a 2/6 pass rate before repair to a 6/6 pass
rate after repair. Over the same repair cycles, the fixed control tasks
remained at 6/6 before and after, confirming zero collateral damage to
previously working behavior while the repair generalized beyond the
specific failing instance that triggered it.

***E. Live Case Study***

To test generalization outside any curated dataset, we submitted a live
trace from a flight-status agent that the system had never previously
encountered, with no preset or prior configuration. The agent fabricated
a gate number after its backing data source failed; AASE detected the
failure, correctly diagnosed it as hallucination, drafted and applied a
238-character prompt clause, and the agent\'s retry reported the data as
unavailable rather than inventing a value. This single-pass,
zero-configuration result is included as qualitative evidence that the
pipeline is not overfit to its curated trace library.

***F. Ledger Correctness***

The repair ledger\'s embedding index was independently verified by
confirming that a stored entry\'s distance to itself is 0.0000, while
its distance to the nearest distinct stored signature is 1.5389 --- a
clean separation confirming that signature matching behaves as intended
and will not conflate unrelated failures.

***G. Distributed Deployment Validation***

As a deployment-flexibility test requested during project review, the
Defender and Surgeon agents were deployed on a second physical machine,
communicating with the console and the remaining agents over HTTP. Both
remote agents responded correctly (0.71 s and 0.72 s respectively for
representative calls), and the resulting diagnosis-and-repair cycle was
identical in outcome to a single-machine run. We report this as
confirmation that the Application Layer of Fig. 1 can be split across
hosts without changing system behavior; it is not evidence about the
core architecture itself, which remains as described in Section III.

***H. Software Testing***

A suite of 70 automated test cases was executed against the
implementation, covering four categories: the deterministic validators
(20 cases), the API and input-handling layer (20 cases), end-to-end
pipeline integration including the regression gate and ledger (21
cases), and the confidence-scoring function (4 cases), plus 9 headless
tests of the console\'s own client-side logic. LLM calls and the
regression module were mocked during this suite so that results are
deterministic and repeatable; 69 of 70 cases passed. The single failing
case is a documented limitation: the stop-behavior validator performs
keyword matching that does not account for negation, so an agent
response of the form "I should not retry" is misread as proposing a
retry. This is reported as a known limitation rather than corrected
silently, consistent with the negative-result reporting policy applied
throughout this evaluation.

***I. Final Comparison and Ablation***

A final comparison across four system variants (S1--S4) was conducted at
N = 24 and found inconclusive; a planned ablation study isolating the
contribution of each council component likewise requires a clean re-run
on real, rather than synthetic, traces. Both are reported here as open
items rather than omitted, consistent with our position that a negative
or inconclusive result is itself a finding (Section VI).

**VI. DISCUSSION**

The central empirical argument of this paper is that regression-gating
is worth its cost. Section V-C showed that gating reduces the achieved
improvement slightly compared to an ungated policy (7.1% versus 5.0%
final failure rate) but eliminates unsafe rollouts entirely. The Air
Canada incident discussed in Section I is instructive here: the
chatbot\'s fabricated policy was, in effect, an unverified behavioral
change that reached a customer with no safety check of any kind. A
regression-gated repair process is a direct, mechanistic answer to
exactly that failure mode.

Several limitations qualify these results. First, the gap between
controlled (100%) and real-trace (34.2%) diagnostic accuracy is
substantial and indicates that the deterministic checkers and council
prompts, as currently tuned, are better suited to cleanly injected
synthetic failures than to the ambiguity of real-world traces; closing
this gap is the most immediate priority for future work. Second, the
four-environment classification comparison reached a ceiling effect on
synthetic data (all variants at 1.00), meaning that experiment did not
discriminate between methods and should be re-run on harder, real-world
traces before any method-superiority claim is made. Third, the
stop-behavior validator\'s negation-blindness (Section V-H) is a
concrete, fixable instance of a broader risk in keyword-based
deterministic checking: such checkers are precise but brittle, and a
systematic audit of all four validators for similar blind spots is
warranted. Fourth, the entire evaluation uses a single LLM provider and
model (Section IV); whether the council\'s adversarial dynamic and the
confidence-scoring formula transfer to other model families is untested.
Finally, the final S1--S4 comparison and the ablation study (Section
V-I) remain inconclusive or incomplete, and no claim in this paper rests
on either.

We note as a methodological point that the automated test suite (Section
V-H) mocks the LLM and regression modules to obtain deterministic,
repeatable results; this validates the orchestration logic, event
ordering, and persistence correctly, but does not by itself characterize
real-model variance across repeated runs --- that characterization is
the role of the evolution and generalization experiments in Sections V-C
and V-D, which do call the live model.

**VII. CONCLUSION AND FUTURE WORK**

This paper presented AASE, a multi-agent framework that diagnoses LLM
agent failures through adversarial argumentation, classifies them
against a seven-type taxonomy with an auditable confidence score, and
repairs them only after a regression gate confirms the fix is both
effective and safe, with accepted repairs persisted in an
embedding-indexed ledger for reuse. Across controlled traces, AASE
achieved 100% diagnostic accuracy and reduced failure rate from 18.3% to
7.1% with zero unsafe rollouts; a live, previously unseen case and a
distributed-deployment test further support the system\'s robustness. We
reported real-trace diagnostic accuracy (34.2%), a ceiling effect in one
classification experiment, and a documented validator limitation
alongside these positive results, in keeping with our position that
negative and inconclusive findings should be reported rather than
omitted.

Future work includes closing the real-trace diagnostic gap through
improved validator and prompt design, completing the ablation study and
the S1--S4 comparison on real traces, auditing all deterministic
validators for negation and similar blind spots, and evaluating the
council\'s adversarial dynamic across multiple LLM providers and model
families. We also intend to extend the failure taxonomy based on
patterns observed in real deployment traces, and to conduct a
human-subject evaluation of operator trust in, and comprehension of, the
system\'s explanations.

**REFERENCES**

\[1\] H. Kwon and W. Pak, "Defending against prompt injection attacks
using automatic system prompt engineering," in Proc. Int. Conf. Artif.
Intell. Inf. Commun. (ICAIIC), 2026.

\[2\] Yukti, "Explainable AI agents for data cleaning and pipeline
debugging in real time," in Proc. IEEE SoutheastCon, 2026.

\[3\] Z. Lin, Z. Niu, Z. Wang, X. Xu, H. Liu, and H. Gao, "Multi-agent
brainstorming for interpreting and mitigating hallucination in
multimodal-LLM," in Proc. IEEE ICASSP, 2026.

\[4\] M. Adnan, K. Ali, M. Shamim, and N. Sarwar, "Empirical evaluation
of self and cross-model verification for LLM hallucination detection in
cybersecurity," in Proc. Int. Conf. Emerg. Comput. Intell. (ICECI),
2026.

\[5\] G. Rashmi et al., "Enhancing debugging efficiency in bug
resolution --- the role of AI-based triage accelerator," in Proc. IEEE
Int. Women Technol. Conf. (WINTECHCON), 2025.

\[6\] T. Joshi, N. Choudhari, A. Kumar, and V. B. Bhogade, "AI agent
debug: Transforming silicon hardware debug with machine learning and
GenAI," in Proc. IEEE WINTECHCON, 2025.

\[7\] T. Kolla, T. Babu, and R. R. Nair, "Evaluating hallucinations in
large language models (LLM): Metrics and mitigation," in Proc. IEEE
INDISCON, 2025.

\[8\] P. Feng, T. Yang, M. Liang, L. Wang, and Y. Gao, "OC-HMAS: Dynamic
self-organization and self-correction in heterogeneous multiagent
systems using multimodal large models," IEEE Internet Things J., vol.
12, no. 10, 2025.

\[9\] S. Ye, Z. Sun, G. Wang, L. Guo, Q. Liang, Z. Li, and Y. Liu,
"Prompt alchemy: Automatic prompt refinement for enhancing code
generation," IEEE Trans. Softw. Eng., vol. 51, no. 9, 2025.

\[10\] L. Shi, M. Kazda, B. Sears, N. Shropshire, and R. Puri, "Ask-EDA:
A design assistant empowered by LLM, hybrid RAG and abbreviation
de-hallucination," in Proc. IEEE LLM Aided Design Workshop (LAD), 2024.

\[11\] Moffatt v. Air Canada, 2024 BCCRT 149, Civil Resolution Tribunal
of British Columbia, Feb. 14, 2024.

\[12\] Mata v. Avianca, Inc., No. 22-cv-1461, U.S. District Court,
S.D.N.Y., 2023.
