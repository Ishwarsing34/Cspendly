---
description: Review a feature for security and code quality using the security and code quality reviewer subagents
argument-hint: "[feature-name or file path]"
---

# Code Review Feature

Review the code for this feature or scope:

$ARGUMENTS

If no scope is provided, review the pending changes on the current branch.

## Step 1: Security review

Launch the `security-reviewer` subagent with the scope above. Ask it to check the code for security issues and report findings grouped by severity (High, Medium, Low), each with its location and a suggested fix.

Wait for it to finish before continuing.

## Step 2: Code quality review

Launch the `code-quality-reviewer` subagent with the same scope. Ask it to check code quality and report findings grouped as Must fix, Should fix and Nit, each with its location and a suggested fix.

Both reviewers can run in parallel if they are independent, but wait for both before reporting.

## Step 3: Final verdict

Combine both reports into one review for the user:
- the scope reviewed,
- security findings by severity,
- code quality findings by rating,
- a **Final verdict** section that says where improvement is needed. List each file and the changes it needs, in priority order: High security findings first, then Must fix, then Should fix. Say whether the feature is ready to merge, or what must change first. Include Nits only as an optional list.

Then ask the user whether to apply the changes. Do not edit any code yet.

## Step 4: Apply the changes (only with permission)

Only when the user gives permission (for example "yes", "apply them", or "fix the High and Must fix items"):
- Make the changes listed in the verdict. If the user names a subset, apply only that subset.
- Keep each change to what the review asked for. Do not add unrelated refactors.
- Follow the project conventions in `CLAUDE.md`, and use `py` or `python` to run commands.
- After the edits, run `py -m pytest -q` and report the result. If a test fails because of an edit, fix the edit or tell the user; do not weaken the test.
- Summarise what changed, file by file, and which review findings were addressed or skipped, with reasons.

If the user declines or asks for changes to the plan, make no edits and take their instructions.
