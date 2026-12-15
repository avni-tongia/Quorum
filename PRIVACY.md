# Quorum privacy policy

Effective 15 December 2026 · applies to the Quorum plugin for Claude Code, version 0.15.0 and later

Quorum is a plugin that runs on your own computer. Its developer runs no servers, keeps no accounts and receives no data from you. This page says what Quorum stores, what it sends and where.

## What Quorum stores

Everything Quorum makes is saved in a folder on your computer: `~/QuorumResearch`, or the folder set in `QUORUM_DATA_DIR`. That includes:

- your questions, notes and decisions;
- the panel's sessions, plans, experiment code or protocols, and paper drafts;
- the sources you add (links, extracted text and, if you choose, full copies of files);
- the results you bring back;
- the browser app's run logs and question titles.

It stays there until you delete it. When you delete a project, question or source in Quorum, it is moved to `~/QuorumResearch/.trash`, where you can get it back. It is removed for good only when you delete it from that folder yourself. Uninstalling or updating the plugin doesn't touch the folder.

## What Quorum sends, and to whom

Quorum sends data to these services, and only to do its job:

- **Anthropic, through Claude Code.** The panel is Claude. Your questions, notes, the text of your sources and the panel's work are processed by Claude as part of your normal Claude Code use, on your own Claude account and plan. Anthropic's own terms and privacy policy cover this.
- **Paper indexes.** To check that cited papers exist and find the numbers they quote, Quorum sends paper titles, DOIs and arXiv ids to [OpenAlex](https://openalex.org), [arXiv](https://arxiv.org) and [Europe PMC](https://europepmc.org). When OpenAlex lists a free full text of a paper, Quorum downloads that copy from the publisher's site. These requests identify the paper, not you: they carry no name, email or account, only a generic program name.
- **Web search.** The panel uses Claude Code's web search and web fetch to read prior work, so search terms drawn from your question are sent through them.

Each of these services has its own privacy policy, and it covers what they receive.

## What Quorum doesn't do

- It has no analytics, telemetry or tracking, and sends nothing to its developer.
- It doesn't create accounts, use cookies beyond the browser app's private sign-in on your own computer, or build a profile of you.
- It doesn't sell or share your data.
- The browser app is reachable only from your own computer, with a private link.

## Children

Quorum is a research tool for adults and isn't directed at children under 18.

## Changes

If what Quorum stores or sends changes, this page will be updated before the release that changes it, and the effective date above will change. The full history of this page is in the repository.

## Contact

Questions about privacy: open an issue at [github.com/avni-tongia/Quorum-Plugin/issues](https://github.com/avni-tongia/Quorum-Plugin/issues).
