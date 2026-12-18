const H = require("./build_report.js");
const { Body, refEntry, Paragraph, TextRun, HeadingLevel } = H;

function appendixHeading() {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    pageBreakBefore: true,
    spacing: { before: 0, after: 480 },
    children: [new TextRun({ text: "Appendix A", bold: true, font: H.TNR, size: 28 })],
  });
}

function appendixA() {
  const out = [];
  out.push(appendixHeading());
  out.push(new Paragraph({
    spacing: { before: 0, after: 400 }, keepNext: true,
    children: [new TextRun({ text: "BIBLIOGRAPHY (REFERENCES)", bold: true, font: H.TNR, size: 32 })],
  }));
  out.push(Body(
    "The following references were cited throughout this report, in the order first cited, following IEEE reference style. The first ten entries are the peer-reviewed research papers surveyed in Chapter 2's literature review, spanning IEEE conferences and transactions from 2024 through 2026. Entries 11 to 14 are the project repository and the online documentation for the frameworks and services the implementation depends on. The last two are the court and tribunal records cited in Chapter 1 as evidence that regression-gated, evidence-based repair matters in practice rather than only in the literature.", { spacingAfter: 240 }
  ));

  const refs = [
    "H. Kwon and W. Pak, \"Defending against prompt injection attacks using automatic system prompt engineering,\" in Proc. Int. Conf. Artif. Intell. Inf. Commun. (ICAIIC), 2026.",
    "Yukti, \"Explainable AI agents for data cleaning and pipeline debugging in real time,\" in Proc. IEEE SoutheastCon, 2026.",
    "Z. Lin, Z. Niu, Z. Wang, X. Xu, H. Liu, and H. Gao, \"Multi-agent brainstorming for interpreting and mitigating hallucination in multimodal-LLM,\" in Proc. IEEE ICASSP, 2026.",
    "M. Adnan, K. Ali, M. Shamim, and N. Sarwar, \"Empirical evaluation of self and cross-model verification for LLM hallucination detection in cybersecurity,\" in Proc. Int. Conf. Emerg. Comput. Intell. (ICECI), 2026.",
    "G. Rashmi et al., \"Enhancing debugging efficiency in bug resolution -- the role of AI-based triage accelerator,\" in Proc. IEEE Int. Women Technol. Conf. (WINTECHCON), 2025.",
    "T. Joshi, N. Choudhari, A. Kumar, and V. B. Bhogade, \"AI agent debug: Transforming silicon hardware debug with machine learning and GenAI,\" in Proc. IEEE WINTECHCON, 2025.",
    "T. Kolla, T. Babu, and R. R. Nair, \"Evaluating hallucinations in large language models (LLM): Metrics and mitigation,\" in Proc. IEEE INDISCON, 2025.",
    "P. Feng, T. Yang, M. Liang, L. Wang, and Y. Gao, \"OC-HMAS: Dynamic self-organization and self-correction in heterogeneous multiagent systems using multimodal large models,\" IEEE Internet Things J., vol. 12, no. 10, 2025.",
    "S. Ye, Z. Sun, G. Wang, L. Guo, Q. Liang, Z. Li, and Y. Liu, \"Prompt alchemy: Automatic prompt refinement for enhancing code generation,\" IEEE Trans. Softw. Eng., vol. 51, no. 9, 2025.",
    "L. Shi, M. Kazda, B. Sears, N. Shropshire, and R. Puri, \"Ask-EDA: A design assistant empowered by LLM, hybrid RAG and abbreviation de-hallucination,\" in Proc. IEEE LLM Aided Design Workshop (LAD), 2024.",
    "AASE project repository, GitHub. [Online]. Available: https://github.com/gbabhi125-svg/aase",
    "FastAPI documentation. [Online]. Available: https://fastapi.tiangolo.com (accessed Nov. 1, 2026).",
    "Groq documentation. [Online]. Available: https://console.groq.com/docs (accessed Nov. 1, 2026).",
    "MDN Web Docs, \"Server-sent events.\" [Online]. Available: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events (accessed Nov. 1, 2026).",
    "Moffatt v. Air Canada, 2024 BCCRT 149, Civil Resolution Tribunal of British Columbia, Feb. 14, 2024.",
    "Mata v. Avianca, Inc., No. 22-cv-1461, U.S. District Court, S.D.N.Y., 2023.",
  ];
  refs.forEach((t, i) => out.push(refEntry(i + 1, t)));

  return out;
}
module.exports = { appendixA };
