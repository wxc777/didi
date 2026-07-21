---
name: merge-master
description: Use when a user asks to merge the latest master or origin/master into another branch, such as merging master into domain-agent, while preserving merge history and preventing current work loss. First ensure current branch changes are committed, prompt before pushing unpushed local commits to the user's branch, then fetch master, merge without auto-commit, resolve conflicts, and stop before the merge commit. Trigger for git merge master, merge origin/master, sync current branch with master, resolve merge conflicts from master, or draft commit messages before merging.
---

# Merge Master

## Purpose

Protect current branch work before merging `master`: inspect the repo, stop if there are uncommitted changes, draft a commit message for saving those changes, and prompt before any push. Only after current work is committed and the branch is safe should you fetch `master`, merge with commit disabled, resolve conflicts, stage the resolved files, draft the merge commit message, then stop.

Do not commit, push, force, reset, clean, abort, or continue a merge unless the user explicitly asks for that exact action after seeing the proposed command or commit message.

## Defaults

- Repo: use the current repository unless the user gives a path.
- Remote: use `origin` unless the repo has no `origin` or the user names another remote.
- Source: prefer `origin/master` after `git fetch origin master`; do not rely on stale local `master`.
- Target: use the branch named by the user. If not named, use the current branch after confirming it is not `master`.
- Pre-merge safety: current branch changes must be committed before fetching or merging `master`.
- Push safety: if the current branch has local commits ahead of its upstream, recommend pushing the current branch first, but do not push without explicit user confirmation.
- Merge command: use `git merge --no-commit --no-ff origin/master` so Git cannot auto-create the merge commit or fast-forward past the user's review point.

## Ask Before Continuing

Ask the user before taking any action when:

- The repo path, target branch, source branch, or remote is unclear.
- The working tree or index has existing changes. Stop before fetch/merge, summarize the changed files, and suggest a commit message to save current work.
- The current branch has local commits ahead of upstream. Suggest `git push origin <current-branch>` and wait for confirmation before pushing.
- The current branch is `master`, detached, missing, or different from the branch the user requested.
- Fetch fails, authentication is required, or the remote branch `origin/master` is missing.
- The merge would overwrite, delete, rename, or regenerate files and the intent is not obvious.
- A conflict requires product or domain judgment, especially binary files, lockfiles, generated files, deleted-vs-modified files, submodules, large data files, or "ours/theirs" choices.
- Tests fail after conflict resolution and the failure is not clearly caused by the merge.
- Any next step would need `git commit`, `git merge --continue`, `git push`, `git reset`, `git checkout --`, `git clean`, force options, or deleting files.

## Workflow

1. Inspect the repository.
   - Run `git rev-parse --show-toplevel`, `git status --short --branch`, and `git branch --show-current`.
   - Run `git diff --stat`, `git diff --cached --stat`, `git diff --name-status`, `git diff --cached --name-status`, and `git ls-files --others --exclude-standard`.
   - If the target branch is not current, run `git switch <target-branch>` only when the working tree is clean or the user confirms how to handle existing changes.

2. Stop on uncommitted current work.
   - If there are unstaged, staged, or untracked changes that are not part of an already-started merge, do not fetch and do not merge.
   - Explain that current changes should be committed before merging `master` to reduce conflict risk and prevent work loss.
   - Summarize changed files from the name-status and untracked-file commands.
   - Draft a save-current-work commit message. Prefer a specific area when the files make it obvious:

```text
feat: update <area> before merging master
```

   - If the area or intent is unclear, use this conservative message:

```text
chore: save current branch changes before merging master

- Preserve in-progress work before syncing with origin/master
```

   - Stop and ask the user to commit the current changes, or to explicitly authorize you to commit with the proposed message.

3. Check whether the current branch needs to be pushed.
   - If an upstream exists, run `git rev-list --left-right --count @{upstream}...HEAD`.
   - If the current branch is ahead of upstream, recommend pushing the current branch before merging: `git push origin <current-branch>`.
   - Do not push unless the user explicitly confirms. If the user chooses not to push, continue only after they explicitly confirm merging without pushing first.
   - If there is no upstream, ask whether the branch should be pushed with `git push -u origin <current-branch>` before merging.

4. Fetch the latest master.
   - Run `git fetch origin master`.
   - Verify the source exists with `git rev-parse --verify origin/master`.
   - Optionally show `git log --oneline --decorate --graph --left-right --cherry-pick <target>...origin/master --max-count=40` to understand what will merge.

5. Start the merge without committing.
   - Run `git merge --no-commit --no-ff origin/master`.
   - If Git reports "Already up to date", report that no merge commit is needed and stop.
   - If conflicts occur, keep the merge in progress and resolve only files where the intended result is clear.

6. Resolve conflicts.
   - Use `git status --short`, `git diff --name-only --diff-filter=U`, and targeted file reads.
   - Prefer minimal edits that preserve both sides' intended behavior.
   - After resolving each file, run `git add <file>`.
   - Do not use blanket `git checkout --ours`, `git checkout --theirs`, or delete files unless the user confirms that choice.

7. Verify the staged merge.
   - Run `git status --short --branch`.
   - Run `git diff --check`.
   - Run the smallest real tests or checks that exercise touched code when they are discoverable and reasonably bounded; ask before long-running, networked, or environment-mutating checks.

8. Draft the merge commit message and stop.
   - Confirm all conflicts are resolved and relevant files are staged.
   - Use `git diff --cached --stat` and, when useful, `git diff --cached --name-status` to summarize the merge.
   - Draft a merge commit message such as:

```text
Merge origin/master into <target-branch>

- Resolve <area/file> conflict by <brief reason>
- Keep <important behavior> from <side> while preserving <other side>
```

   - Tell the user the merge is ready for their review and manual commit.
   - Do not run `git commit`, `git merge --continue`, or `git push`.

## Output

End with:

- Current branch and source branch merged, or the pre-merge safety reason that stopped the merge.
- Whether current work needed a commit or the branch needed a push before merging.
- Whether conflicts occurred and how they were resolved.
- Verification commands run and their results.
- Remaining risks or unverified checks.
- The suggested save-current-work commit message when pre-merge changes exist, or the suggested merge commit message after merge resolution.
- A clear note that no commit or push was performed unless the user explicitly authorized it.
