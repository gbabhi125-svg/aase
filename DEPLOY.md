# Deploying the AASE Operator Console

The deployable app is `live.py` — the FastAPI console with SSE streaming.
(`server.py` is the older Flask version; `main.py` is the CLI experiment runner.
Neither is the deployment target.)

## What was verified

- `live.py` imports and serves with only `requirements-deploy.txt` installed, in a
  clean virtualenv — no torch, no langchain.
- Resident memory at idle: **~126 MB**. Fits a 512 MB free tier.
- Endpoints respond: `GET /` serves the console, `/api/system` reports provider
  and topology, `/api/library` reports 1,234 traces across the seven failure types.
- The Docker image was **not** built end-to-end — the build sandbox had no Docker
  daemon. The dependency set and import path are proven; the image build is not.

## Deploy to Render (easiest, GitHub-connected)

1. render.com → **New → Blueprint** → connect `gbabhi125-svg/aase`.
   Render reads `render.yaml` and configures the service itself.
2. In the service's **Environment** tab, add `GROQ_API_KEY` with your key.
   It is marked `sync: false` in the blueprint precisely so it is never committed.
3. Deploy. Health check is `/api/system`.

Free tier sleeps after 15 minutes idle and takes roughly 50 seconds to wake.

## Deploy to Hugging Face Spaces (better for a demo link in a paper)

Free Spaces have far more RAM and only sleep after ~48 hours idle, so a link in a
submission is more likely to be awake when a reviewer clicks it.

1. huggingface.co → **New Space** → SDK **Docker**, blank template.
2. Push this repo to the Space remote. The `Dockerfile` already defaults to port
   7860, which is what Spaces expects.
3. Space **Settings → Variables and secrets** → add `GROQ_API_KEY` as a *secret*.

## Required configuration

| Variable | Required | Notes |
|---|---|---|
| `GROQ_API_KEY` | **yes** | Set as a platform secret. Never commit it. |
| `LLM_PROVIDER` | no | Defaults to `groq`. |
| `GROQ_MODEL` | no | Defaults to `qwen/qwen3.8-27b`. |
| `LLM_TIMEOUT` | no | Seconds per model call; defaults to 30. |
| `AASE_REMOTE_NODE` | no | Leave unset. With no remote configured every agent runs locally and the console says so. |

## Two honest limitations of the deployed build

**The ledger runs on the hash embedder, not MiniLM.** `src/ledger/ledger.py` tries
`sentence_transformers` and falls back to `_HashEmbedder` when the import fails.
Excluding torch keeps the image inside a free tier, but the hash embedder is
near-orthogonal on distinct strings: it matches only near-identical signatures and
never semantic neighbours. So the deployed Repair Ledger will find exact repeats
and miss paraphrased ones. The ledger-hit path still demonstrates, but its recall
is not the recall reported in the capstone report.

To deploy with the real embedder, add `sentence-transformers` to
`requirements-deploy.txt` and use a paid tier with the RAM and disk for torch.

**The ledger starts empty.** `data/memory_store/` is gitignored, so a fresh deploy
has zero stored repairs. This is intentional — an empty Chroma collection carries no
embedder stamp, so the hash embedder is accepted rather than refused by the
compatibility check in `RepairLedger.__init__`. Seeding a store written by MiniLM
into a hash-embedder deployment would disable the ledger outright.

## A full cycle takes about 84 seconds

Per the capstone report: 21 events and 7 model calls. Serverless platforms with
short function timeouts (Vercel Hobby caps at 60 s) will cut a run off mid-cycle
and break the SSE stream. Use a container platform — Render, Spaces, Fly, Railway —
not serverless functions.
