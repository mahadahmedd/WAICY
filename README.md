# Veritas AI

**Evidence-grounded fact verification with Selective Adversarial Review**  
*WAICY 2026 · AI Showcase research prototype*

Veritas AI is a Python and Streamlit prototype that evaluates factual claims against retrieved Wikipedia evidence. Rather than only asking an AI model whether a claim is true, it makes evidence available for inspection and investigates whether an additional critical review improves—or sometimes harms—the final verdict.

## Features

- **Three possible verdicts:** `SUPPORTED`, `REFUTED`, and `NOT ENOUGH EVIDENCE`.
- **Evidence retrieval:** an LLM produces a focused search query; the system retrieves introductory Wikipedia passages and source links.
- **Standard adversarial review:** an initial verifier is challenged by a reviewer before a final adjudicator decides.
- **Selective Adversarial Review (SAR):** an evidence-quality gate chooses `KEEP` (retain the initial verdict) or `REVIEW` (run further adversarial review). The gate can itself make mistakes.
- **Streamlit interface:** Demo / Live API modes, a verification-strategy selector, a report with retrieved sources, and a research dashboard.

## Research question

**Can evidence retrieval and selective adversarial review improve the reliability of AI-generated factual classifications?**

### Original evaluation

Three configurations were compared on **59 completed, FEVER-labeled claims**, using an OpenAI model and *live* Wikipedia retrieval:

| Configuration | Accuracy | Macro F1 |
|---|---:|---:|
| A — Standard LLM | 69.49% (41/59) | 0.603 |
| B — LLM + retrieved evidence | 69.49% (41/59) | **0.692** |
| C — Evidence + mandatory adversarial review | 66.10% (39/59) | 0.670 |

Mandatory review **corrected two** mistakes made by B but **introduced four** new mistakes. This motivated the SAR extension. **These are custom experimental results, not official FEVER benchmark scores.** Live Wikipedia differs from the historical evidence associated with FEVER labels; the sample is small, and one planned claim did not complete. Results should not be interpreted as general performance guarantees.

**SAR is implemented, but no independent performance improvement is claimed without a separate evaluation.**

## Implementation

- **Python** for orchestration and analysis
- **Streamlit** for the web interface
- **Wikipedia MediaWiki API** for evidence passages
- **GroqCloud (`openai/gpt-oss-20b`)** for the current live demonstration
- **OpenAI API** for the original research runs (the historical scripts remain separate)

The **live** path is implemented in `app.py`, `groq_provider.py`, `live_retrieval.py`, and `selective_review.py`. The **historical evaluation** uses `main.py`, `retrieval.py`, and `evaluate.py`. Switching model providers changes the experimental setup: do not treat original OpenAI results as measured Groq or SAR performance.

## Run locally

Requirements: Python 3.11+ and internet access for the live API and Wikipedia. The project was developed on macOS; other systems may need different virtual-environment commands.

```bash
# Clone the public repository
 git clone https://github.com/mahadahmedd/WAICY.git
 cd WAICY

# Create and activate a virtual environment (macOS/Linux)
 python3 -m venv .venv
 source .venv/bin/activate

# Install dependencies
 python -m pip install -r requirements.txt
```

Create a `.env` file **locally** in the project root:

```dotenv
GROQ_API_KEY=your_groq_key_here
```

Only if intentionally reproducing the **historical OpenAI scripts**, also configure `OPENAI_API_KEY` and the required OpenAI API access. Do not upload `.env` or any API key to GitHub.

Launch the site:

```bash
python -m streamlit run app.py
```

Open the local address printed by Streamlit (normally `http://localhost:8501`). Choose **Demo** for the prewritten example without API usage, or **Live API** to run real retrieval and verification. The demo result must not be confused with a live model output.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Streamlit user interface and dashboard |
| `groq_provider.py` | Groq model calls for live verification |
| `live_retrieval.py` | Groq-assisted query generation and Wikipedia retrieval for live mode |
| `selective_review.py` | Evidence-quality gate and optional adversarial review |
| `main.py` | Original OpenAI verification prototype |
| `retrieval.py` | Original OpenAI-assisted retrieval |
| `evaluate.py` | Original three-system evaluation |
| `evaluate_sar.py` | Experimental SAR comparison script; confirm provider configuration before running |
| `analyze_results.py` | Analysis of the original evaluation CSV |
| `prepare_fever.py` | Prepares balanced samples of FEVER-labeled claims |
| `data/` | Local datasets and evaluation outputs (availability depends on what has been included in the repository) |

The research dashboard expects `data/heldout_results.csv`. If that file is absent, the dashboard cannot display the original evaluation results. To reproduce the analysis, provide the necessary dataset and results files in the documented paths; API calls may incur usage limits or charges.

## Limitations

- Retrieved evidence may be incomplete, outdated, or irrelevant.
- Language models and the SAR gate can misjudge source support.
- The original evaluation was small; new samples are needed for strong claims about generalization.
- SAR's effectiveness and any estimated API savings require independent measurement.
- This system is a research prototype, **not** a guaranteed source of truth. Verify consequential claims against authoritative sources.

## Security

Keep `.env`, private keys, credentials, and `.venv/` out of version control. If a key was ever committed, revoke or rotate it; adding it to `.gitignore` does not remove it from Git history.

## Project status

Created for **WAICY 2026**. The live demonstration and original experiment use different LLM backends; their findings are intentionally reported separately.
