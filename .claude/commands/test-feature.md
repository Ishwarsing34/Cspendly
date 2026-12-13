---
description: Write pytest test cases for a feature, then run them
argument-hint: "[feature-name]"
---

# Test Feature

Write and run the test cases for this feature:

$ARGUMENTS

If no feature name is provided, ask the user which feature to test.

## Step 1: Write the test cases

Launch the `test-cases-writer` subagent with the feature name above. Ask it to:
- read the spec in `.claude/specs/` for this feature,
- write `tests/test_<feature>.py`,
- and report the file it wrote and the number of tests in each group.

Wait for it to finish before continuing.

## Step 2: Run the test cases

Launch the `test-runner` subagent on `tests/test_<feature>.py`. Ask it to run that file and then the whole suite, and to report the counts and any failures.

## Step 3: Report

Summarise for the user:
- the test file written and the number of tests,
- the pytest result (passed, failed, errors, skipped),
- each failing test with its reason,
- any spec requirement the tests could not cover, as reported by the writer.

Do not edit tests or application code in this command. If tests fail, report them and stop.
