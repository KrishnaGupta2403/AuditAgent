<div align="center">

# Hey 👋, I'm AuditAgent

### A LangGraph-powered multi-agent system · Built for AuditPilot

**_Turning Audit Tasks Into Automated Workflows._**

![LangGraph](https://img.shields.io/badge/LangGraph-a371f7?style=for-the-badge&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Open Router API](https://img.shields.io/badge/OpenRouter_API-D97706?style=for-the-badge&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)

</div>

---

## ⚡ Core Tech Snapshot

<div align="center">

| LangGraph | Python | SQLite | OpenRouter API | FastAPI | aiosqlite |
|:---------:|:------:|:------:|:----------:|:-------:|:---------:|
| StateGraph | 3.11+ | Shared DB | Intent & Extraction | REST API | Async ORM |

</div>

---

## 🚀 About This System

- 🤖 Runs **four specialised LangGraph agents** (W1–W4) from a single plain-English prompt
- 🔒 Each workflow is **fully self-contained** — state, graph, and nodes live together in one directory
- 🧠 **W4 pattern memory** is a side-effect layer — called by error nodes, never by the orchestrator directly
- 🗄️ All persistence goes through **`shared/db.py`** — no raw SQLite calls scattered across nodes
- 🎯 Supports **interactive mode** (plain-English input) and **demo mode** (`--demo` flag) out of the box

---

## 🏗️ Architecture

```
$ python main.py

main.py
  └── orchestrator/
        intent_classify → [clarification loop] → state_builder
            → invoke_workflows → result_builder
                 ├── w1/   Client Onboarding
                 ├── w2/   Procurement → Payment
                 ├── w3/   Meeting Intelligence
                 └── w4/   Cross-Workflow Pattern Memory
```

---

## 🔧 Workflows

<table>
<tr>
<td width="50%">

### `W1` — Client Onboarding
Validates, deduplicates, KYC-verifies, and creates client accounts. Calls W4 on any error.

**Nodes:** `validate` → `duplicate` → `kyc` → `create_account` → `error → w4`

</td>
<td width="50%">

### `W2` — Procurement → Payment
Processes purchase orders end-to-end. Retries on pattern match from W4.

**Nodes:** `intake` → `validation` → `vendor_check` → `approval` → `payment` → `audit`

</td>
</tr>
<tr>
<td width="50%">

### `W3` — Meeting Intelligence
Parses meeting transcripts with LLM extraction and writes structured tasks to SQLite.

**Nodes:** `intake` → `extraction` → `owner_resolution` → `task_writer`

</td>
<td width="50%">

### `W4` — Pattern Memory
Cross-workflow error intelligence. Detects patterns, decides retry/escalate, raises systemic alerts at 3+ workflows.

**Functions:** `T13 detect` · `T14 decide` · `T15 alert` · `T16 update`

</td>
</tr>
</table>

---

## 📊 System Stats

<div align="center">

| Metric | Count |
|---|:---:|
| LangGraph Workflows | **4** |
| Total Agent Nodes | **22** |
| Python Source Files | **30+** |
| DB Helper Functions | **7** |
| Input Data Files | **5** |
| W4 T-Functions | **4** |

</div>

---

## ⚙️ Setup

```bash
# 1. Install dependencies
pip install langgraph anthropic

# 2. Set your Anthropic API key
echo "OpenRouter_API_KEY=sk-..." > .env

# 3. Initialise the database (run once)
python init_db.py

# 4. Run
python main.py          # interactive mode
python main.py --demo   # demo mode
```

---

## 📌 Featured Modules

<table>
<tr>
<td width="50%">

**🗂️ `orchestrator/`**  
Master LangGraph StateGraph. Classifies plain-English intent via the OpenRouter API and routes to the right workflow(s) with a clarification loop.

![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-a371f7?style=flat-square)

</td>
<td width="50%">

**🔗 `shared/db.py`**  
Single SQLite connection layer. All agents read/write through here — `get_connection`, `write_trace`, `read_pattern`, `write_systemic_alert`.

![Python](https://img.shields.io/badge/Python-SQLite-003B57?style=flat-square)

</td>
</tr>
<tr>
<td width="50%">

**🧠 `w4/agent.py`**  
Cross-workflow intelligence layer. Never called by the orchestrator — only triggered by individual workflow error nodes. Writes pattern memory to SQLite.

![T-Functions](https://img.shields.io/badge/T13--T16-Functions-f78166?style=flat-square)

</td>
<td width="50%">

**📋 `w3/nodes/extraction.py`**  
LLM-powered meeting transcript parser. Calls the OpenRoter API to extract structured tasks, owners, and deadlines from raw meeting text.

![OpenRoter API](https://img.shields.io/badge/OpenRoter_API-NLP-D97706?style=flat-square)

</td>
</tr>
</table>

---

## 📁 File Tree

```
AuditAgent/
├── main.py                  ← master entry point
├── init_db.py               ← one-time DB init + seed
├── visualise_graph.py       ← exports graphs/ PNGs
│
├── orchestrator/
│   ├── graph.py · state.py
│   └── nodes/
│       ├── intent_classify.py
│       ├── clarification.py
│       ├── state_builder.py
│       ├── invoke_workflows.py
│       └── result_builder.py
│
├── w1/                      ← client onboarding
├── w2/                      ← procurement to payment
├── w3/                      ← meeting intelligence
├── w4/                      ← pattern memory agent
│   └── agent.py             ← T13/T14/T15/T16
│
├── shared/
│   ├── db.py · error_map.py · logger.py
│
└── data/
    └── clients.json · vendors.json · *.json
```

---

<div align="center">

Built with ❤️ using LangGraph + OpenRoter API · AuditPilot Core System

</div>
