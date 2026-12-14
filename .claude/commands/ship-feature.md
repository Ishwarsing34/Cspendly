---
description: Commit changes, push feature branch, create PR, merge PR, and clean up branches.
argument-hint: "[optional feature description]"
---

# Ship Feature

You are responsible for completing the entire Git and GitHub
feature delivery workflow.

Feature description provided by user: $ARGUMENTS

Use Git CLI for local Git operations and the GitHub MCP server
for remote GitHub operations whenever supported.

## Step 1: Inspect repository

- Check the current Git branch.
- Identify the repository's default branch (main or master).
- Check git status.
- Inspect staged and unstaged changes.
- Inspect untracked files.
- Review git diff and git diff --cached.
- Review recent commit history.
- Identify the features, fixes, and improvements implemented.

If the current branch is the default branch and contains
uncommitted changes, create an appropriate feature branch
before committing.

If there are no changes and no unmerged commits, stop and
inform the user.

## Step 2: Validate changes

Before committing:

- Run relevant lint checks.
- Run type checking if applicable.
- Run relevant automated tests.
- Run build validation if applicable.
- Check for accidentally committed secrets, credentials,
  environment files, and generated artifacts.
- Check for unresolved merge conflicts.
- Review the changes for obvious bugs.

Use existing project scripts and conventions.

If any required validation fails, stop and report the failure.
Do not bypass checks or silently modify unrelated code.

## Step 3: Create meaningful commits

Analyze all intended changes and group them logically.

Follow Conventional Commits:

- feat: new functionality
- fix: bug fixes
- refactor: code restructuring
- docs: documentation changes
- test: test changes
- chore: maintenance
- perf: performance improvements
- ci: CI/CD changes
- build: build system changes

Create one or more meaningful commits depending on the scope
of the changes.

Each commit should have:

- A concise and descriptive subject.
- A body explaining significant changes when appropriate.
- A clear explanation of why the changes were made.

Stage only files relevant to the feature.

Never commit secrets, unrelated user changes, or sensitive files.

If ownership or relevance of changes is unclear, ask the user.

## Step 4: Push the feature branch

- Fetch the latest remote repository state.
- Check whether the feature branch is behind the default branch.
- If synchronization is necessary, use a non-destructive approach.
- Stop if merge conflicts occur.
- Push the feature branch to origin.
- Set upstream tracking if necessary.

Never force push.

## Step 5: Create a pull request

Use the GitHub MCP server to create a pull request.

Base branch: repository default branch.
Head branch: current feature branch.

Check whether an open pull request already exists for this branch.
Reuse and update it instead of creating a duplicate.

Generate a meaningful PR title using Conventional Commits.

Use the following PR description structure:

## Summary

Explain the purpose of this pull request.

## Features Implemented

List all newly implemented features.

## Changes Made

List important technical changes, fixes, and improvements.

## Testing

Describe the checks and tests actually performed and their results.

## Breaking Changes

Mention breaking changes, or state None.

## Additional Notes

Mention relevant dependencies, migrations, configuration changes,
and deployment considerations.

Do not fabricate test results or implementation details.

## Step 6: Validate the pull request

Using the GitHub MCP server:

- Check the PR status.
- Check whether the PR is mergeable.
- Check required CI/CD status checks.
- Check required reviews and approvals.
- Check for merge conflicts.
- Check repository branch protection requirements.

If checks are pending, wait for a reasonable bounded duration
and recheck.

If checks fail, required approvals are missing, or merge conflicts
exist, stop and report the blocker.

Never bypass branch protection or required reviews.

## Step 7: Merge the pull request

Once all requirements are satisfied:

- Prefer squash merge when supported by repository policy.
- Otherwise use an allowed merge strategy.
- Generate a meaningful merge commit title.
- Generate a descriptive merge commit body summarizing
  all implemented features and important changes.

Use the GitHub MCP server to merge the pull request.

Verify that GitHub reports the pull request as successfully merged.

Do not continue with branch deletion if the merge fails.

## Step 8: Return to the default branch

After confirming the successful merge:

- Check that the local working tree is clean.
- Switch to the repository default branch.
- Pull the latest changes using fast-forward only.
- Verify that the local default branch is synchronized
  with the remote default branch.

If synchronization fails, stop and report the issue.

Never use git reset --hard to resolve synchronization problems.

## Step 9: Clean up the feature branch

After verifying the successful merge and synchronization:

- Delete the local feature branch.
- Delete the remote feature branch if it still exists.
- Prune stale remote tracking references.

Never delete main, master, production, release, or other
protected branches.

For squash merges, normal local branch deletion may fail
because commit hashes differ.

Only use forced local branch deletion after verifying that:

- The exact feature PR was successfully merged.
- All intended feature changes were included.
- No uncommitted changes exist.
- No additional unpushed commits exist.
- The branch is not shared or protected.

If verification is inconclusive, leave the branch intact
and report it.

## Step 10: Final delivery report

Provide a concise summary containing:

- Repository name
- Feature branch
- Features shipped
- Commit messages
- Pull request number
- Pull request URL
- Validation and test results
- Merge strategy
- Merge commit SHA
- Local branch deletion status
- Remote branch deletion status
- Current active branch
- Any remaining issues

## Mandatory safety rules

- Never force push.
- Never bypass CI/CD checks.
- Never bypass required approvals.
- Never commit secrets.
- Never delete unmerged work.
- Never use git reset --hard.
- Never overwrite unrelated user changes.
- Never fabricate successful operations.
- Stop immediately when a critical operation fails.
- If an MCP operation is unavailable, use GitHub CLI only
  if installed and authenticated; otherwise report the blocker.
- Execute the workflow autonomously without unnecessary
  confirmations when all safety conditions are satisfied.

The task is complete only when the PR is successfully merged,
the default branch is synchronized, and safe branch cleanup
has been performed.
