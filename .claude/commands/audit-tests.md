---
description: Audit test coverage and add tests for any uncovered surface
---

For the area "$1" (or the whole repo if no area given):

1. INVENTORY:
   - List the production modules / files in scope.
   - List the existing test files that cover them.
   - Run the project's test command and capture the pass/skip/fail counts.
2. GAP ANALYSIS:
   - Identify production surfaces with NO test file (CLI entry points,
     newly-added modules, schema files, etc.).
   - Identify branches/error paths in covered modules that aren't
     exercised (compile errors, timeouts, missing-function cases, etc.).
   - Flag any test that is currently skipped and explain why.
3. ADD TESTS:
   - For each gap, write a focused test that exercises one behavior.
   - Use the project's existing test patterns (test runner, fixtures,
     CliRunner / TestClient conventions).
   - Keep each test small — one assertion-cluster per test.
4. RUN & REPORT:
   - Re-run the test suite and report the new pass/skip/fail counts.
   - List which gaps are still uncovered and why (e.g. missing toolchain
     forces a skip — that's expected).

Do NOT modify production code to make tests pass. If a test fails because
production code is wrong, surface the bug and stop — don't paper over it.
