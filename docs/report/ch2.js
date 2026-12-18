const H = require("./build_report.js");
const { Body, H1, H1Title, H2, H3, tabCaption, cell, row, simpleTable } = H;

function chapter2() {
  const out = [];
  out.push(H1(2, "Literature Survey"));
  out.push(H1Title("Literature Survey"));
  out.push(Body(
    "Work related to AASE splits into four areas: hallucination detection and mitigation, multi-agent debate and adversarial verification, prompt-level defense and optimisation, and domain-specific debugging copilots. Ten papers published between 2024 and 2026 are reviewed below, covering all four areas. Read together, they leave a gap that this project's design is built to fill, since none of them combines diagnosis with safe repair in one pipeline."
  ));

  out.push(H2("2.1", "Related Work (Research Paper Summary)"));

  out.push(H3("2.1.1", "Hallucination Detection and Mitigation"));
  out.push(Body(
    "Kolla, Babu and Nair (IEEE INDISCON, 2025) treat hallucination detection as binary classification scored through a confusion matrix, measuring generated text against a reference with ROUGE-L F1 and BERTScore. Retrieval-augmented grounding cuts hallucinated responses by 50% in their test sample, and a threshold analysis using ROC and precision-recall curves settles on a BLEU cutoff of 0.4 as a balanced operating point. Their own limitations are worth noting: the work is demonstrated on very small illustrative samples rather than large-scale validation, the four compared models are labelled A to D without being tied to named real-world systems, and BLEU-based thresholding is a coarse proxy that can miss semantic hallucination. Beyond those, the measurement stops where it starts. Every response is scored in isolation against a fixed reference, which suits a static model and says nothing about an agent that has to be corrected and then re-checked. AASE's Surgeon and Regression Gate exist to close exactly that gap between detection and repair."
  ));
  out.push(Body(
    "Adnan, Ali, Shamim and Sarwar (ICECI, 2026) compare self-verification against cross-model verification on cybersecurity tasks across 736 human-labelled responses from five LLMs, where the hallucination rate ranges from 10.1% to 90% depending on task type. Their result is striking. An independent model catches far more errors than a model checking its own output, 56% against 36.4% with p = 0.034, yet the verifiers are poorly calibrated: flag rates barely shift even as true error rates swing from 10% to 90%. The study is small, covering only five models, three task categories and 150 base queries, it estimates training-cutoff dates rather than obtaining them from vendors, and it tests a single standardised verification prompt. Even so, the calibration finding is a direct argument against letting a model report its own confidence, which is why AASE computes confidence from four independently checkable signals instead (Chapter 1). It also argues for something stronger than a single cross-model checker. AASE gives two agents opposing roles so that each is pushed to find the best evidence for its side, and a third agent weighs both, instead of trusting one verifier's unexplained number."
  ));
  out.push(Body(
    "Ask-EDA (Shi, Kazda, Sears, Shropshire and Puri; IEEE LLM Aided Design Workshop, 2024) is a hybrid dense-plus-sparse retrieval chat agent for chip-design engineers, fusing the two retrieval paths through Reciprocal Rank Fusion. A 249-term Abbreviation De-Hallucination dictionary corrects hallucinated abbreviation expansions. Hybrid retrieval lifts recall by 40-60% over a no-retrieval baseline, and the abbreviation dictionary lifts abbreviation recall by over 70%, evaluated across three curated domain datasets covering general questions, tool commands and abbreviations. The authors note that recall never reaches 1.0 even with correct context injected, that the dictionary is built by hand and specific to IBM chip design, and that chat history and real user feedback were excluded from the evaluation. The pattern matches the papers above: it measures and reduces hallucination inside a single response, with no link to a verified repair of the agent's behaviour. The dictionary itself is worth keeping, because it is an explicit auditable rule instead of something left to the model's judgment. AASE's deterministic validators follow the same instinct, and across this literature that approach keeps proving the more trustworthy foundation for anything safety-critical."
  ));

  out.push(H3("2.1.2", "Adversarial Verification via Multi-Agent Debate"));
  out.push(Body(
    "Lin, Niu, Wang, Xu, Liu and Gao (IEEE ICASSP, 2026) have two multimodal LLM \"players\" with opposing personas debate a claim under a Socratic-questioning moderator, an approach they call Multi-Agent Brainstorming (MAB). The moderator generates a Chain-of-Questions to drive critical and divergent thinking toward the correct answer, and the method also interprets why a hallucination happened and which image region caused it. On GPT-4o it improves the MMHal-Bench score by 15% and cuts the hallucination rate by 43%. The approach carries real costs: it needs a strong proprietary moderator such as GPT-4 or Gemini-2.5, since weaker open models fail at the role, harder cases need four or five discussion rounds against a single pass, and the hallucination-cause taxonomy is the authors' own qualitative judgment rather than an independently validated one. This comes close to a direct precedent for the Prosecutor/Defender split in AASE: let two agents disagree, and errors a single self-checking agent would miss begin to surface. MAB's moderator plays a role similar to AASE's Coroner, although the Coroner has a narrower job. It rules on exactly one of seven failure types and backs that ruling with a specific numbered trace step, instead of producing open-ended dialogue."
  ));
  out.push(Body(
    "Feng, Yang, Liang, Wang and Gao (IEEE Internet of Things Journal, 2025) build OC-HMAS, a heterogeneous multiagent framework that fuses RGB, LiDAR and segmentation maps for perception, with a vision-language model and an LLM jointly planning task decomposition, role allocation and path planning. Its two-layer self-correction pairs global feedback with local per-agent self-evaluation, and in logistics tests it achieves a 5.15% higher success rate and 14.2% faster task completion than the baseline. The system depends on cloud compute and low-latency connections for real-time scheduling, its GPS-based outdoor localisation is incompatible with its current indoor-only design, and it is evaluated in controlled or semi-controlled scenarios rather than open deployment. Like MAB, it shows that structured disagreement catches more errors. Neither paper checks the resulting fix against a regression suite before deploying it, which is the gap AASE's Regression Gate fills. OC-HMAS's local self-evaluation step reads as a cautionary example here, since a self-assessment with no independent deterministic check behind it is precisely what AASE's architecture avoids at every stage."
  ));

  out.push(H3("2.1.3", "Prompt-Level Defense and Optimisation"));
  out.push(Body(
    "Kwon and Pak (ICAIIC, 2026) defend against prompt injection by keeping the model and the global prefix fixed and auto-optimising only a per-cluster suffix appended after the user prompt. Attack prompts are clustered with k-means at K = 6 over the model's internal hidden-state representation, and each cluster's suffix is refined through an iterative Analyzer-Rebuilder loop running up to ten rounds. On WildJailbreak with Llama-2-13B-Chat this cuts the attack success rate from 0.42 to 0.28. The work is tested on a single target model and a single benchmark category, so generalisation is untested, the cluster count is chosen heuristically rather than derived, and the method depends on a third-party model (GPT-5-nano) for both optimisation and judging. The catch for AASE lies in the clustering step, which needs access to internal hidden states and therefore only works on an open-weights model. AASE runs on Qwen3-27B through Groq's hosted API with no access to internal state at all, so the Surgeon works purely at the level of the prompt text. That constraint turns out to make the approach more portable."
  ));
  out.push(Body(
    "Ye, Sun, Wang, Guo, Liang, Li and Liu (IEEE Transactions on Software Engineering, 2025) present Prompt Alchemy, which automatically and iteratively refines prompts for LLM code generation without manual tuning, converging on one optimised prompt that is reused consistently at inference time. On the AVATAR benchmark it lifts code-translation accuracy by 12.9% to 17.1% across models, and it remains effective even on models with built-in chain-of-thought reasoning such as o1-mini. The authors flag possible benchmark data leakage, since LLMs train on large open-source code corpora, note that the refinement loop adds training and evaluation overhead against a single fixed manual prompt, and observe that the optimised suffix is tailored per model and task and does not transfer without re-running the loop. As with Kwon and Pak's defensive suffixes, this shows that an automatically tuned prompt clause can measurably shift behaviour toward one narrow objective, which is the same basic mechanism AASE's Surgeon uses. Neither paper ties that mechanism to a broader failure taxonomy, and neither checks it against regressions on tasks that already worked. AASE's Strategy Selector generalises the idea: instead of one prompt tuned for one objective, it keeps five repair strategies on hand, one for each cluster of related failures, and picks between them according to the Coroner's ruling."
  ));

  out.push(H3("2.1.4", "Debugging Copilots and Domain-Specific Agents"));
  out.push(Body(
    "Three papers in this space follow the same shape: retrieve, summarise, hand off to a human. Yukti's XAI-DCDA (IEEE SoutheastCon, 2026) pairs autonomous agents with explainable AI for real-time pipeline cleaning and debugging, running a nine-stage loop through monitor, detect, root-cause, select action, explain, execute and learn. Its detectors are pluggable (Isolation Forest, Local Outlier Factor, autoencoders) as are its explainers (SHAP, LIME), and it beats two published baselines on every metric: 94.6% accuracy, 18.9 s debug time and 9.3 out of 10 on explainability. Its own caveats are that SHAP attribution cost may not scale to very large or high-throughput pipelines, that it is sensitive to anomalies resembling normal fluctuation such as slow concept drift, and that it was evaluated on artificially injected anomalies rather than naturally occurring production faults."
  ));
  out.push(Body(
    "Rashmi et al.'s Triage Accelerator (IEEE WINTECHCON, 2025) automates defect-signature identification together with exposure, component and summary recommendations, combining a custom Negative Sentiment Tagger with Sentence-BERT and KNN similarity retrieval. Trained on 57,500 historical defects and tested on 2,000, it clears 80% accuracy on every module and cuts triage latency from three to seven days down to seven or eight hours. It depends heavily on the completeness of historical defect data, struggles with genuinely novel defect types unseen in training, and its triage-summary module at 75% is noticeably weaker than the other three at 80-85%. Joshi, Choudhari, Kumar and Bhogade (IEEE WINTECHCON, 2025) automate failure management for silicon post-validation debug, grouping failure records with Spectral Embedding plus K-means or Agglomerative clustering and generating root-cause summaries with a fine-tuned GPT that are emailed to stakeholders. The system processes over 800 records daily at 92% precision and 88% recall, roughly fifteen times faster than manual review, though it has no ground-truth-labelled validation beyond internal clustering metrics, is tied to several proprietary internal systems, and its summaries are never benchmarked against human-written root-cause analyses. All three stop at the summary. None applies a fix itself, and none checks that a fix is safe before it goes out. AASE's Regression Gate and Repair Ledger are built for that last step, performed automatically and without a human in the loop."
  ));

  out.push(Body(
    "The same gap appears across all ten papers. Nothing in the literature combines adversarial multi-perspective diagnosis with a named and evidence-scored failure taxonomy, a formally safety-gated repair step, and persistent memory of what has already been fixed. AASE's five-agent council, seven-type taxonomy, two-condition Regression Gate and embedding-indexed Repair Ledger exist to close that gap. None of the surveyed papers set out to solve all four problems at once, of course. Each picked one or two and went deep, which is reasonable for a focused research contribution, though it does mean none of them produced a system an operator could deploy and trust end to end without still performing the diagnosis or the safety check by hand."
  ));

  out.push(H2("2.2", "Existing Systems"));
  out.push(Body(
    "Table 2.1 lines up AASE against the five systems from Section 2.1 that come closest to it. Each is scored on the four capabilities the literature review found missing (adversarial diagnosis, a named failure taxonomy, a regression safety gate and persistent repair memory) and on whether it offers a live operator console at all."
  ));

  out.push(tabCaption("2.1", "Comparison of AASE against the most closely related existing systems"));
  const w = [2300, 1500, 1200, 1200, 1200, 1100];
  out.push(simpleTable(w, [
    row([
      cell("System", { width: w[0], bold: true, shade: "d9e0f0" }),
      cell("Adversarial Diagnosis", { width: w[1], bold: true, shade: "d9e0f0" }),
      cell("Failure Taxonomy", { width: w[2], bold: true, shade: "d9e0f0" }),
      cell("Regression Gate", { width: w[3], bold: true, shade: "d9e0f0" }),
      cell("Repair Memory", { width: w[4], bold: true, shade: "d9e0f0" }),
      cell("Live Console", { width: w[5], bold: true, shade: "d9e0f0" }),
    ], true),
    row([cell("Self/Cross-Model Verification", { width: w[0] }), cell("Partial", { width: w[1] }), cell("No", { width: w[2] }), cell("No", { width: w[3] }), cell("No", { width: w[4] }), cell("No", { width: w[5] })]),
    row([cell("XAI-DCDA", { width: w[0] }), cell("No", { width: w[1] }), cell("No", { width: w[2] }), cell("Partial", { width: w[3] }), cell("No", { width: w[4] }), cell("No", { width: w[5] })]),
    row([cell("Triage Accelerator", { width: w[0] }), cell("No", { width: w[1] }), cell("Partial", { width: w[2] }), cell("No", { width: w[3] }), cell("Partial", { width: w[4] }), cell("No", { width: w[5] })]),
    row([cell("OC-HMAS", { width: w[0] }), cell("Partial", { width: w[1] }), cell("No", { width: w[2] }), cell("No", { width: w[3] }), cell("No", { width: w[4] }), cell("No", { width: w[5] })]),
    row([cell("Prompt Alchemy", { width: w[0] }), cell("No", { width: w[1] }), cell("No", { width: w[2] }), cell("No", { width: w[3] }), cell("No", { width: w[4] }), cell("No", { width: w[5] })]),
    row([cell("AASE (proposed)", { width: w[0], bold: true, shade: "eaf6ea" }), cell("Yes", { width: w[1], bold: true, shade: "eaf6ea" }), cell("Yes - 7 types", { width: w[2], bold: true, shade: "eaf6ea" }), cell("Yes", { width: w[3], bold: true, shade: "eaf6ea" }), cell("Yes - ledger", { width: w[4], bold: true, shade: "eaf6ea" }), cell("Yes", { width: w[5], bold: true, shade: "eaf6ea" })]),
  ]));

  out.push(Body(
    "No single existing system clears more than one or two columns. OC-HMAS manages adversarial correction, the Triage Accelerator manages a partial taxonomy, XAI-DCDA manages a partial regression check, and none of them streams the diagnosis-and-repair pipeline live to an operator. AASE's contribution lies in having all four capabilities working together in one pipeline that has been built and run rather than only proposed."
  ));
  out.push(Body(
    "The word 'partial' in that table deserves a row-by-row explanation. Adnan et al.'s system gets an independent model to check the output, which gives a second opinion, though nobody argues against that checker. With no real debate taking place, it earns partial credit on adversarial diagnosis. XAI-DCDA's explainable loop includes a 'learn' stage that updates future behaviour, yet it never checks that update against held-out cases that previously passed, hence partial on the regression gate. The Triage Accelerator retrieves and labels similar past defects, which sounds like both a taxonomy and a memory, except that the label is free text instead of a fixed type and the retrieved case goes to a human instead of being reused automatically. That earns partial credit on both counts. OC-HMAS is partial for the reason Section 2.1.2 flagged: its local self-evaluation does seek disagreement, without using the two-sided opposing-advocate setup that AASE's Prosecutor and Defender run."
  ));
  out.push(Body(
    "None of these systems, AASE's closest relatives included, streams the diagnosis pipeline to an operator stage by stage. Each either writes a final report after the fact or hands a summary to an engineer who acts on it separately. That absence supports a design decision made in Chapter 5. A console showing intermediate pipeline state, rather than only a final verdict, is part of what keeps the system's reasoning auditable while it runs instead of afterwards.", { spacingAfter: 0 }
  ));

  return out;
}

module.exports = { chapter2 };
