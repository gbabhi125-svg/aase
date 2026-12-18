const H = require("./build_report.js");
const { Body, H1, H1Title, H2, tabCaption, cell, row, simpleTable } = H;

function chapter3() {
  const out = [];
  out.push(H1(3, "Hardware and Software Requirements"));
  out.push(H1Title("Hardware and Software Requirements"));
  out.push(Body(
    "This chapter covers what is needed to build, run and evaluate AASE. Every LLM call made by the Prosecutor, Defender, Coroner and Surgeon runs on a cloud-hosted inference provider instead of local hardware, so the orchestration layer itself needs very little. The tables below list what the actual development and evaluation machines ran, including the two-node distributed deployment test from Chapter 7."
  ));

  out.push(H2("3.1", "Hardware Requirements"));
  out.push(tabCaption("3.1", "Minimum hardware requirements for development and deployment"));
  let w = [3200, 3100, 2700];
  out.push(simpleTable(w, [
    row([cell("Component", { width: w[0], bold: true, shade: "d9e0f0" }), cell("Minimum Requirement", { width: w[1], bold: true, shade: "d9e0f0" }), cell("Used in this Project", { width: w[2], bold: true, shade: "d9e0f0" })], true),
    row([cell("Processor", { width: w[0] }), cell("Dual-core, 2.0 GHz or higher", { width: w[1] }), cell("Quad-core x86-64, 2.4 GHz+", { width: w[2] })]),
    row([cell("RAM", { width: w[0] }), cell("4 GB", { width: w[1] }), cell("8 GB", { width: w[2] })]),
    row([cell("Storage", { width: w[0] }), cell("2 GB free disk space", { width: w[1] }), cell("10 GB free disk space (trace library + ledger)", { width: w[2] })]),
    row([cell("Network", { width: w[0] }), cell("Stable broadband internet connection", { width: w[1] }), cell("Broadband, required for Groq API calls", { width: w[2] })]),
    row([cell("Deployment nodes", { width: w[0] }), cell("1 machine (single-node mode)", { width: w[1] }), cell("2 machines validated (distributed mode, Chapter 7)", { width: w[2] })]),
    row([cell("GPU", { width: w[0] }), cell("Not required", { width: w[1] }), cell("Not required; inference is delegated to Groq's hosted API", { width: w[2] })]),
  ]));

  out.push(H2("3.2", "Software Requirements (with versions)"));
  out.push(tabCaption("3.2", "Software requirements with version numbers"));
  w = [2600, 2000, 4400];
  out.push(simpleTable(w, [
    row([cell("Software / Library", { width: w[0], bold: true, shade: "d9e0f0" }), cell("Version", { width: w[1], bold: true, shade: "d9e0f0" }), cell("Purpose", { width: w[2], bold: true, shade: "d9e0f0" })], true),
    row([cell("Python", { width: w[0] }), cell("3.11", { width: w[1] }), cell("Core implementation language for agents, validators, and server", { width: w[2] })]),
    row([cell("FastAPI", { width: w[0] }), cell("0.110+", { width: w[1] }), cell("REST and Server-Sent-Events API framework for the Application Layer", { width: w[2] })]),
    row([cell("Uvicorn", { width: w[0] }), cell("0.29+", { width: w[1] }), cell("ASGI server hosting the FastAPI application", { width: w[2] })]),
    row([cell("Groq Python SDK", { width: w[0] }), cell("Latest", { width: w[1] }), cell("Client for the Groq-hosted Qwen3-27B inference API used by all four reasoning agents", { width: w[2] })]),
    row([cell("NumPy", { width: w[0] }), cell("1.26+", { width: w[1] }), cell("Vector operations for embedding-distance computation in the Repair Ledger", { width: w[2] })]),
    row([cell("pytest", { width: w[0] }), cell("8.0+", { width: w[1] }), cell("Automated test harness (70-case backend test suite, Chapter 8)", { width: w[2] })]),
    row([cell("Node.js", { width: w[0] }), cell("20 LTS", { width: w[1] }), cell("Headless execution of the console's client-side JavaScript during UI testing", { width: w[2] })]),
    row([cell("Pydantic", { width: w[0] }), cell("2.x", { width: w[1] }), cell("Request and response model validation for the FastAPI layer", { width: w[2], size: 18 })]),
    row([cell("python-dotenv", { width: w[0] }), cell("1.0+", { width: w[1] }), cell("Loads API keys and remote-node settings from .env configuration files", { width: w[2], size: 18 })]),
    row([cell("Canvas 2D API", { width: w[0] }), cell("--", { width: w[1] }), cell("Constellation view rendering in the operator console", { width: w[2], size: 18 })]),
    row([cell("Git / GitHub", { width: w[0] }), cell("2.4x", { width: w[1] }), cell("Version control and source hosting for the project repository", { width: w[2], size: 18 })]),
    row([cell("HTML5 / CSS3 / JavaScript (ES2020)", { width: w[0] }), cell("--", { width: w[1] }), cell("Operator console front end (single-page interface, Canvas API visualisation)", { width: w[2] })]),
    row([cell("Operating System", { width: w[0] }), cell("Ubuntu 22.04 LTS / Windows 11", { width: w[1] }), cell("Development and deployment hosts (two-node distributed test used one of each)", { width: w[2] })]),
  ]));

  out.push(Body(
    "Everything above is either open source or runs on a standard Groq API subscription, so licensing was never an issue. The version numbers are simply what was actually running during the development and evaluation reported in Chapters 7 and 8."
  ));
  out.push(Body(
    "The modest footprint in Table 3.1 follows directly from the architecture described in Chapter 5. Every expensive reasoning step runs on Groq's hosted API instead of locally, which leaves the local machine handling orchestration, deterministic validation, embedding-distance lookups against the Repair Ledger and serving the console. None of that is demanding compared with running or fine-tuning a model. It also explains why the distributed test in Chapter 7 needed nothing more than two ordinary laptops."
  ));
  out.push(Body(
    "This hardware profile shaped several practical decisions during development. Since neither machine needed a GPU, the project could be built and tested on ordinary development laptops without access to a shared GPU cluster or a cloud compute budget, which matters for a student project with no dedicated infrastructure funding. It also makes the two-node test in Chapter 7 a realistic approximation of how an organisation might deploy AASE in practice: one machine running the console and orchestration logic, another running the Defender and Surgeon, with the two communicating over an ordinary office or home network connection instead of a specialised low-latency interconnect.", { spacingAfter: 0 }
  ));

  return out;
}
module.exports = { chapter3 };
