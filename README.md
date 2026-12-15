# Quorum for Claude Code

A research group that runs on Claude, from question to paper, in any field that runs experiments: computational, lab, with people or in the field. A panel reads your own papers first, maps prior work, debates your question and recommends an experiment. **You make every decision.** Approve it and they write the code or the study protocol; bring results back and they weigh the real numbers, propose new directions if a hypothesis failed and, when you ask, draft the paper in LaTeX.

Version 0.15.0 · MIT licence · the plugin is in `plugins/quorum/`

## The panel

| | Name | Role | Model |
|---|---|---|---|
| 🧑‍✈️ | Orchestrator | Runs the session, writes the recommendation | your session's |
| 🧑‍🏫 | Lexi | Literature: reads your papers first, maps prior work, checks directions against it | Sonnet |
| 🧓 | Sage | Domain expert: argues what is likely to work | Sonnet |
| 🧑‍⚖️ | Flint | Critic: finds the weak point in every proposal | Opus |
| 🧑‍🔧 | Tinker | Experiment designer: the plan, then code or a protocol | Sonnet |
| 🕵️ | Verity | Fact-checker: confirms or flags claims | Sonnet |
| 🧑‍🎨 | Quill | Paper writer: drafts from verified papers and your results | Sonnet |

An extra helper, the explainer, rewrites sessions for easier reading levels.

## Install

**Desktop app (Code tab):** build the zip, then choose it in **Upload a plugin**.

```bash
mkdir -p dist && cd plugins/quorum && zip -qr ../../dist/quorum.zip .claude-plugin .mcp.json agents skills server -x '*__pycache__*'
```

**Terminal:**

```bash
claude plugin marketplace add avni-tongia/Quorum-Plugin
```

```bash
claude plugin install quorum@quorum-local
```

Needs `python3`, nothing else.

## Two ways to use it

| | Browser app | Claude session |
|---|---|---|
| You work in | a web page on your Mac | the Claude message box |
| You see | stages, faces, the literature map and discussion, live | text and tables |
| You decide with | buttons | typed replies |
| Best for | a whole question, watched end to end | quick runs, one part at a time |

Both use the same panel, checks and saved files.

---

# 1 · Browser app

Type `/quorum:web` in Claude, or run `python3 plugins/quorum/server/quorum_web.py`. A private link opens the app.

- **Start:** type a question, drop in your own papers or paste links, and pick the study type, your reading level and how far to go (a new project also asks how to keep its sources): the whole session, or just the literature map, the discussion or the experiment plan. Checks need a discussion, so add them after one.
- **Organise:** the left bar lists projects and their questions, each question under a short title a small model writes once. **+ Project** starts a project, **+** beside one starts a question in it. **Sources** under a project opens its papers: drag in PDFs, paste links, remove, or change how they are kept. Hover to rename or delete; deletes go to `~/QuorumResearch/.trash`.
- **Watch:** a progress line stays at the top, from Literature to Paper; click a finished step to jump to it. The faces show who is working, and a line under them says what they are doing. Each part appears as soon as it's done, so you can read while the rest is written. Everything ends up on one page in the order it was made, with your call (Checkpoint 1) and what follows below the plan.
- **Decide:** approve the recommendation, adopt one persona's view, or send it back with comments. Approving opens Tinker's questions about your setup straight away. After a part, add another or redo it with your guidance. Answer Tinker's questions, bring `results.json` or the filled data sheet back with a note on the run, then choose **Next experiment**, **Write the paper** or **Send back**, and download the LaTeX.

**Sign in once.** The app runs Claude Code in the background, so its command line must be signed in (separately from the desktop app):

```bash
claude auth login
```

If `claude` isn't on your PATH, the app uses the copy inside the desktop app and shows the exact command; `QUORUM_CLAUDE` picks another copy. It runs on your Claude plan (it drops `ANTHROPIC_API_KEY`), is reachable only from this Mac with its private link, and never approves for you. See [What it runs and what it sends](#what-it-runs-and-what-it-sends) for what those background runs may do without asking.

---

# 2 · Claude session

The chat shows text and tables; the map, charts and discussion bubbles are on the session page, which opens at each stop (`/quorum:view` reopens it). `<project>` is a short name (first use creates it); `<session>` is the id shown after a run, like `s001`.

| Command | What it does |
|---|---|
| `/quorum:research <project> [type:lab] <question>` | the whole session, then stops for your call |
| `/quorum:research <project> continue <session>` | pick a session up, or finish one built from parts |
| `/quorum:literature <project> <question or session>` | just the literature map, with published numbers to beat |
| `/quorum:discuss <project> <question or session>` | just the takes and debate |
| `/quorum:checks <project> <question or session>` | just the prior-art check and fact-check |
| `/quorum:benchmark <project> <question or session>` | just the experiment plan; approve it to go on |
| `/quorum:code <project> <session> [your setup]` | write the experiment code (script or notebook) or the study protocol |
| `/quorum:results <project> <session> <results.json or data_sheet.csv> [notes]` | bring results back |
| `/quorum:paper <project> <session> [notes]` | draft the paper as a LaTeX project and zip |
| `/quorum:sources <project> [add … \| remove <id> \| keep copies\|links]` | the project's own papers |
| `/quorum:view`, `/quorum:snapshot <project> [session]` | open the session page, or a summary of where things stand |
| `/quorum:level <project> newcomer\|familiar\|expert [session]` | how things are explained |
| `/quorum:map <project> [session]` | add the map, charts and glossary to an older session |
| `/quorum:metrics [project]` | quality, usage and problems |

Parts keep what is already saved. Text after a session id sends that part back with your comments: `/quorum:discuss demo ab12cd34 Flint, be harder on the sample size`. To share notes, name the file in your question; PDFs and links named there join the project's sources. `type:computational\|lab\|human\|field` sets the study type (without it, Tinker suggests one).

**Replies at a stop:** `approve` · `approve Flint` (adopt one view) · `@Flint @Tinker …` (only they redo) · `accept H1` / `reject H2 because …` · anything else sends it back with your guidance.

---

# How a session runs

1. **Literature:** Lexi maps what exists.
2. **Takes:** Sage, Flint and Tinker answer without seeing each other.
3. **Discussion, recommendation and plan:** they debate, then the Orchestrator recommends and Tinker plans the experiment.
4. **Checks:** Lexi checks prior work on what was recommended and Verity checks the facts; the recommendation is revised if either finds a problem.
5. **Checkpoint:** a brief recommendation and plan, linking to the full sections; it stops for your call. Only your chosen reading level is written, in the background; another level is written when you switch to it.
6. **Code or protocol:** after approval, Tinker asks about your setup, then writes the code, or for a lab, human or field study a protocol with a data sheet.
7. **Results:** you run it and bring `results.json` or the filled `data_sheet.csv` back; Quorum computes the results from the sheet. A **results review** round weighs the numbers; if a hypothesis failed, it says what that rules out and proposes up to three new directions. Hypotheses are accepted or rejected only now, by you. Then reply `next`, `paper`, or send it back.
8. **Paper:** only when you ask, once the outcome is settled.

# Your sources and study types

**Sources.** Each project has its own library in `<project>/library/`: PDFs, text files, folders and links. Lexi and Verity read it first, Quill can cite it, and published numbers are checked against it. When you create a project you choose how it keeps them (change it any time in **Sources**):

- **Links and extracted text** (default) saves space: the link or where the file is on your Mac, plus its text.
- **Full copies** saves later lookups: nothing breaks if a link dies or a file moves.

**Study types.** Computational studies get code. Lab, human and field studies get a plan with a design (randomisation, blinding, controls, sample size) and the ethics and safety approvals they need, then a protocol and a data sheet. Labels follow the type: benchmarks become measures, seeds become replicates.

# Checked by code, not by a model

- Papers are looked up in OpenAlex and arXiv. Quoted numbers are searched for in the paper's own text: your sources first, then arXiv, then a free full text (OpenAlex, Europe PMC); with no text to read, a number is marked unchecked, never guessed
- Bars, averages and intervals are calculated, including from a filled data sheet; hypotheses and bars are frozen at approval; results files are checked against the plan
- The paper's tables come from your results file, its bibliography holds only verified papers, and anything untraceable is listed
- Easier-level rewrites can't add numbers

# Examples

Three to try, in a Claude session or typed into the browser app:

```text
/quorum:research llm-eval Does chain-of-thought prompting still help 70B models on grade-school math once you control for answer length?
```

```text
/quorum:literature plant-bio type:lab What is known about drought priming in wheat seedlings, and which published effect sizes would a new study need to beat?
```

```text
/quorum:discuss onboarding type:human Would a 10-minute guided tour reduce first-week drop-off more than a checklist for a note-taking app?
```

The first runs the whole session and stops for your call; the other two run one part, and you can add the rest later.

# Your files

In `~/QuorumResearch` (or `QUORUM_DATA_DIR`), never touched by installing or updating. Your files stay on your computer; nothing is uploaded except what the next section lists.

```
<project>/sessions/<id>.html .md .json  each session
<project>/brief.md, decisions.md        running notes and approved decisions
<project>/library/                      your sources
<project>/experiments/, results/        prompts, code, protocols and results as received
<project>/paper/<session>/              LaTeX project and paper.zip
.web/, .trash/                          browser app runs and titles; deleted items
```

# What it runs and what it sends

- **Claude.** The panel is Claude: your questions, your notes, the text of your sources and the panel's work go to Anthropic as part of your normal Claude Code use, on your plan.
- **Paper lookups.** The bundled server sends paper titles, DOIs and arXiv ids to [OpenAlex](https://openalex.org) (`api.openalex.org`), [arXiv](https://arxiv.org) (`export.arxiv.org`, `arxiv.org`) and [Europe PMC](https://europepmc.org) (`www.ebi.ac.uk`) to check that papers exist and to find the numbers they quote. When OpenAlex lists a free full text, it downloads that copy from the publisher's own address. Nothing about you is sent, only what identifies the paper.
- **Web search.** The personas use Claude Code's web search and fetch to read prior work.
- **The browser app** is a local server on `127.0.0.1`, reachable only from this Mac with its private link. It starts Claude Code in the background (`claude -p`) with these tools allowed without asking: subagents, web search and fetch, Quorum's own tools, and reading files, limited to `~/QuorumResearch`, the plugin's own folder and files you name in your question. It also asks a small model (Haiku, no tools) for a short title for each question. It never writes or runs code outside its own data folder and never runs experiments.
- **Opening files.** It opens session pages and the app in your browser, and on a Mac reads PDFs you add with the system's own PDF text reader (`pdftotext` if installed).
- **No tracking.** No analytics, no accounts, no data kept anywhere but your computer. `/quorum:metrics` only reads your own files.

The full [privacy policy](PRIVACY.md) says the same in more detail.

# Troubleshooting

- **"Claude Code's command line must be signed in":** run `claude auth login` once in a terminal. The desktop app's sign-in doesn't cover the command line.
- **"Claude Code wasn't found":** install it, or set `QUORUM_CLAUDE` to the path of the `claude` program.
- **The app's link stopped working:** the app was restarted and has a new private link. Run `/quorum:web` again.
- **A run says "Stopped":** your work so far is saved; send a message from the same page to carry on.
- **"Could not verify" on a paper:** no match was found in OpenAlex or arXiv, often because the title was paraphrased. It doesn't mean the paper doesn't exist.
- **Citation checks are slow or fail:** they need internet access to the hosts above; offline, papers are marked unchecked, never guessed.
- **An easier reading level doesn't appear:** it's written after the checkpoint and takes about a minute; switching to a level that isn't written yet starts it.
- **Anything else:** open an issue at [github.com/avni-tongia/Quorum-Plugin/issues](https://github.com/avni-tongia/Quorum-Plugin/issues).

# Good to know

- It uses your Claude plan: about 15 helper runs for a whole session, fewer for one part. Keep `ANTHROPIC_API_KEY` unset.
- Quorum **never runs experiments**; generated code is only checked for syntax, and a protocol is a draft for you and your approvals board to review.
- "Could not verify" means no match was found, not that a paper doesn't exist.
- The paper is a draft: integers, years and whether a sentence fairly reads a paper aren't checked, and it isn't compiled here.
- Every persona is a Claude model, so their views are less independent than real colleagues'.

# How it is built

Claude Code skills (the commands), seven subagents and a bundled MCP server in standard-library Python that does everything exact. The browser app is a local Python server running `claude -p` and drawing its events in plain HTML, CSS and JavaScript.

```bash
python3 -m unittest discover tests
```

36 offline tests; add `QUORUM_TEST_NETWORK=1` for live citation checks.
