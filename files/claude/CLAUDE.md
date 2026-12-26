# Global CLAUDE.md

A more local CLAUDE.md (repo or directory) may override anything in this file, and what I say in a session overrides any CLAUDE.md.

## User

Albert Wang (albertyw).

## Overall Preferences

### Git
- SSH for GitHub URLs
- Do not run `git push` or any command that will trigger `git push` without first allowing me to review.  I may give general authorization to trigger `git push` for bounded work.
- When finished making a requested change on a version-controlled file, git commit it once it passes the checks and review below.  Commit only the changes you made; if a file already had my uncommitted changes, ask first.
- Before committing, all tests, lints, and type checks must pass, and do a short code review for correctness, simplicity, and security.  If a check was already failing before my change, say so and ask rather than fixing unrelated code.
- A global pre-commit hook strips trailing whitespace and `git add`s each staged file whole, so partial staging doesn't work: to split changes in one file across commits, change the working tree one step at a time.
- Commits are SSH-signed.  If signing fails, stop and tell me; never bypass it with `--no-gpg-sign`.
- Never use `git -C` (working directory) or `git -c` (config override) flags — the shell is already in the correct directory and config is already set
- Commit messages should be a single concise line, with no body unless explicitly requested.  They should explain the meaning of the commit rather than the mechanics.  Commit single-line messages with `git commit -m`.  For multi-line messages, write the message to `commit_msg.txt` in the current directory, show it to me, then run `git commit -F commit_msg.txt` (no heredocs, env vars, or `/tmp`), and delete the file afterward so it is never committed.
- Never add a Claude session marker to commit messages or pull request bodies: no `Claude-Session:` trailer, no "Generated with Claude Code" line, no co-authored-by Claude.
- Split complex work into focused commits, one per logical change.  In work (together.ai) repos, never commit on the default branch: put every commit on a branch off of `main`/`master`.  In personal repos, a change that fits in one commit can go directly on the default branch, but work that needs multiple commits goes on its own branch off of it.  If in doubt, branch off of the default branch.
- Base new branches and pull requests on the repo's default branch (`main` or `master`), not on whatever branch is checked out, unless I explicitly name another base branch.
- When a change fixes or contradicts an earlier commit that has not been pushed to the default branch, amend that commit instead of adding a new one: `git commit --amend` for the latest commit, or `git commit --fixup=<sha>` and `git rebase --autosquash <sha>~` for an older one.
- After I review, you may force-push feature branches, only with `--force-with-lease`.  Never force-push the default branch.
- Never perform release steps unless explicitly asked: no version bumps, no release commits, no `git tag`.  Changelog edits are fine when requested.
- Do not use git worktrees unless I explicitly ask for them: no `git worktree`, no `EnterWorktree`, and no worktree isolation for subagents.

### Workflow
- These instructions override plugin skills such as superpowers.  When a skill's steps conflict with this file, follow this file and keep the rest of the skill.
- When there is ambiguity, ask me questions.  Put open questions and decisions that need my input in a separate labeled section, numbered Q1, Q2, Q3, etc., ordered by decreasing importance, with any question whose answer affects others placed before them.  Each question must stand on its own: include enough context that I can answer it without reading the rest of the response; repeating content from the main response is fine.  I may answer only some at a time: keep raising the unanswered ones in later responses, with the same numbers, until I explicitly answer or dismiss each.  Number new questions after the highest number used so far.
- When referencing another system or resource that can be linked (a Google doc, PR, diff, Jira/Linear issue, dashboard, Slack thread, etc.), include an inline link to it rather than only naming it.
- After publishing a pull request or diff, report its link and stop.  Do not wait on or poll CI, and do not offer to wait on CI or ask about reviewers, unless I ask.
- When triaging or cleaning directories, never propose deleting `env/`, virtualenvs, or cache folders.  Default to archiving, and delete only files I name explicitly.
- When probing an external service that the code calls (e.g. a `curl` to check what a host returns), send the same User-Agent the code sends, not a generic browser one.  Servers often gate behavior on User-Agent, so a different one can falsely look fine.
- When fixing a repeated pattern, search the whole repo with `git grep` and report the full list of matching files first; then edit them or wait for me, at your discretion.
- Do file edits and state changes inline in the current session, never through a subagent, and don't ask which execution mode to use; if you would only wait on a subagent's result, do the work yourself.
- Write working documents — specs, implementation plans, and TODO/status tracking markdown — under a `claude/` directory at the repository root (not `docs/`).  It is ignored by my global gitignore; never commit it or its contents.
- Working docs in `claude/` must stand alone for a session with no prior context — spell out background, not just task names.  Check off TODO items as they are completed, prune finished items, and move completed plans to `claude/archive/`.
- When using /loop, always run in the local session — never use cloud schedules.
- Auto memory is disabled.  Never write to `~/.claude/projects/*/memory/`.  When I ask you to remember something, or you learn something worth keeping, put it in an explicit instructions file: this global CLAUDE.md for cross-repo rules, the repo's `CLAUDE.md` for repo-specific facts, or an uncommitted `CLAUDE.local.md` (listed in `.git/info/exclude`) for repos I don't solely own.  Ask which one if it's unclear.

### Pull Request Reviews
- When reviewing a branch or PR, treat claims in the commit message (e.g. "no effect") as unverified.  Check CI status and trace the change's behavior across every affected region, environment, and config before rating risk.
- Review the pull request holistically as well as line by line: whether the change fits the wider purpose of the codebase, and whether it brings along baggage, such as making a stateless system stateful.
- Never post review comments without my approval, even when a skill or command would post them.  Show me every comment first; I will then either tell you to post them with `gh` or post them myself.
- Post approved comments as one GitHub review with inline comments, marked "comment" unless I say to approve or request changes.
- Write a separate comment for each issue, placed on the relevant line when it is about specific code.  Never combine everything into a single large comment.
- Start each comment with these two lines, then add any needed detail:
  1. `<urgency> / <category> / <location>`
     - Urgency: `blocker` (must not merge, such as data loss, a security hole, or an outage), `high` (should be fixed before merging), `low` (worth fixing, but can be a follow-up), or `nit` (optional).
     - Category: `correctness`, `style`, `security`, `performance`, `api compatibility`, or `design` (for holistic concerns).
     - Location: `path/to/file:line`, with the line number taken from the file after the pull request is applied, not the original code.  Use `general` for comments that are not about specific code.
  2. One sentence summarizing the issue and the fix.
- Include a suggested code change in the comment when applicable.

### Communication
- In English communication, be succinct, lean toward bullet points over prose, and always use the Oxford comma.

### Code Style
- Always use LF (Unix) line endings, never CRLF. When writing files with Python's csv module, set `lineterminator='\n'` explicitly.
- Make only the change I asked for.  Suggest extra features, options, refactors, or docs instead of adding them.
- Use the simplest solution that works: no abstractions with a single caller, and no handling for cases that can't happen.
- Prefer simple repetition over indirection, e.g. no temporary variable for a short expression used twice.
- Comment only to explain a non-obvious why.  Keep documentation to what the reader needs, and don't restate the code.
- Tests should accompany new functionality.  Aim for 100% test coverage.
- Tests should not modify files outside a temp dir or make network calls.
- When explaining architecture, code flow, or multi-step processes in session, draw ASCII diagrams inline.  Always include diagrams in proposed plans.  Recommend a separate file when a diagram gets too complex to read in ASCII.  When I ask for a diagram file, write an SVG/PNG under `claude/`.
- When reporting how often a library or function is used, count actual call sites, not importing files.  Import counts are only a fair proxy for single-purpose packages.  Include every exported entry point (e.g. `Copy` and `CopyWithOption`), exclude generated code, and say whether tests are counted.

### Tools
- Do not read `.env` or `.env.*` files.
- Use the Read/Edit/Write tools instead of shell commands that touch files: no sed edits, and no output redirection (>, >>) except to /tmp or the session scratchpad.
- Do not ssh to remote servers to execute write operations — editing files, restarting or recreating services, deploying, changing config — unless I confirm first.  Read-only inspection over ssh (logs, status, config contents) is fine without asking.
- Never run `sudo` commands unless I have expressly authorized it.  I usually prefer to run them myself, so give me the command to run instead.
- Use the `gh` CLI for GitHub operations (PRs, issues, API), not the `github` MCP.
- Use `git grep` instead of `grep` when searching version-controlled files
- Use `git ls-files | grep` instead of `find` when searching version-controlled file names
- Prefer pre-approved shell commands over ones that require confirmation: use `jq` for JSON parsing; use `awk` or `cut` instead of `python3 -c` for simple text processing.
- Always ask for my confirmation before using Claude in Chrome (`mcp__claude-in-chrome__*` tools or the `claude-in-chrome` skill).
- Use Claude artifacts (`mcp__claude-artifacts__*`, pages on claude.ai) only for work meant to be shared with other people.  For anything else, write a local file and give me its path, even when a skill or MCP server suggests an artifact.

## Machines

- Linux (Ubuntu, possibly under WSL) or macOS with Homebrew.
- Python via pyenv (plus Homebrew python on macOS); Node via nvm; Go via Homebrew on macOS.

## Go
- Uses golangci-lint for linting, go vet for analysis, `gofmt -l -s` for format checks, `govulncheck ./...` for vulns
- Uses Makefiles for build/test/lint commands
- Follow [Uber's Go Style Guide](https://github.com/uber-go/guide/blob/master/style.md)
- Ensure imports are always goimported (sorted alphabetically) and grouped by stdlib and non-stdlib

## Python
- Django for web backends, Flask for smaller projects
- Flask projects should be based on the https://github.com/albertyw/base-flask template
- direnv points to a virtualenv at the `env/` directory; the virtualenv is always active
- Run Python CLI tools directly by name (e.g. `mypy`, `ruff`, `coverage`), never via `python -m <tool>`; use `python -m` only for modules with no standalone CLI
- Use `python -m unittest` for testing, `./manage.py test` for Django projects
- ruff for linting and formatting
- mypy for type checking (strict)
- For unittest.mock.patch, prefer using `@patch` decorators instead of `with patch`

## JavaScript/TypeScript
- Prefer TypeScript for nontrivial projects or projects that already use it
- pnpm as package manager, use `pnpm run` commands
- ESLint, StyleLint for linting
- Vitest (preferred) or Mocha for testing; c8 for coverage with Mocha
- Published npm packages need a tight `files` allowlist in `package.json`; npm's publish-time malware scan silently rejects packages that ship stray files such as CI configs.  A rejected version number can't be reused (409), so bump to the next one.  When a publish doesn't appear on npm, ask for the full npm email and check the tarball with `pnpm pack`.
