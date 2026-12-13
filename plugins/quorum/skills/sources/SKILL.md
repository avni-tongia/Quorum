---
name: sources
description: Add, list or remove a project's own sources (PDFs, text files, folders, links), or change whether it keeps full copies or only links and extracted text.
argument-hint: <project> [add <files, folders or links> | list | remove <id> | keep copies|links]
disable-model-invocation: true
allowed-tools: mcp__plugin_quorum_research__list_projects mcp__plugin_quorum_research__add_sources mcp__plugin_quorum_research__list_sources mcp__plugin_quorum_research__remove_source mcp__plugin_quorum_research__set_sources_mode
---

Arguments: `$ARGUMENTS`: a project name, then what to do.

- No arguments: call `list_projects`, show them, ask which one.
- `<project>` or `<project> list`: call `list_sources` and show a table `Id | Source | Status | Kept as`, and say how the project keeps sources.
- `<project> add …`: call `add_sources` with every file, folder and link given. Show the same table for what was added and list any problems. Say which sources have no readable text: the panel can still open them, but code can't check numbers in them.
- `<project> remove <id>`: call `remove_source`. Say it moved to the trash folder.
- `<project> keep copies` or `<project> keep links`: call `set_sources_mode`. Explain the result in one line: **copies** keeps every file, so nothing depends on a link staying up, at the cost of disk space; **links** keeps only the link (or where the file is on this computer) and the extracted text, which saves space, but opening the original needs the link to still work.

Never add, remove or change anything the human didn't ask for.
