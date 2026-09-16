# Portable AI HOT Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with verification checkpoints.

**Goal:** Package the working AI HOT 12-hour morning/evening report generator and Windows scheduling workflow as a self-contained, portable Skill repository.

**Architecture:** The repository root is the Skill package. `SKILL.md` defines the trigger, data contract, report rules, and commands. Python in `scripts/generate_daily.py` owns deterministic API retrieval, fixed-window filtering, selection, and Markdown rendering. PowerShell/VBS wrappers own local output, logging, editor launch, and optional Windows Task Scheduler registration. No path points to the original user's `.codex` directory.

**Tech Stack:** Python 3.10+, standard library HTTP/JSON/date handling, PowerShell 5.1+, Windows Task Scheduler, pytest, Pester when available.

## Global Constraints

- Use only the anonymous read-only AI HOT API.
- Morning window is previous day 20:30 (exclusive) through current day 08:30 (inclusive), Beijing time.
- Evening window is current day 08:30 (exclusive) through current day 20:30 (inclusive), Beijing time.
- Reject a run more than 12 hours after the fixed scheduled endpoint.
- Keep selected API order; fill ordinary items by descending score only when selected items are fewer than 20.
- Do not include historical generated reports in the portable package.
- Verify from a clean copied installation before claiming portability.

---

### Task 1: Create the portable package skeleton

**Files:**
- Create: `SKILL.md`
- Create: `README.md`
- Create: `.gitignore`
- Create: `requirements-dev.txt`
- Create: `LICENSE`

- [ ] **Step 1: Add the package metadata and usage contract.**
- [ ] **Step 2: Add installation, manual-run, scheduler, and migration commands.**
- [ ] **Step 3: Add ignore rules for generated reports, logs, caches, and local environments.**
- [ ] **Step 4: Review the documents for hard-coded machine paths.**

### Task 2: Migrate the generator and remove machine-specific defaults

**Files:**
- Create: `scripts/generate_daily.py`
- Test: `tests/test_generate_daily.py`

- [ ] **Step 1: Copy the existing behavioral tests and change imports to resolve the generator relative to the repository root.**
- [ ] **Step 2: Run the copied tests and confirm the baseline import/path failure is visible.**
- [ ] **Step 3: Copy the generator and replace the hard-coded output default with the caller's output directory or a repository-relative default.**
- [ ] **Step 4: Run the focused Python suite and confirm all fixed-window, filtering, pagination, rendering, and retry tests pass.**

### Task 3: Make Windows runners self-contained

**Files:**
- Create: `scripts/run_daily.ps1`
- Create: `scripts/run_daily_hidden.vbs`
- Create: `scripts/register_task.ps1`
- Test: `tests/task_configuration.Tests.ps1`

- [ ] **Step 1: Add a runner test that asserts the generator path is calculated from `$PSScriptRoot`.**
- [ ] **Step 2: Implement the runner using the repository's Python interpreter, with a documented fallback to `py -3`.**
- [ ] **Step 3: Keep generated reports and logs under the caller-selected output directory.**
- [ ] **Step 4: Add WhatIf output and scheduler settings for both 08:30 and 20:30 jobs.**
- [ ] **Step 5: Run Pester when installed and run the WhatIf command on this host.**

### Task 4: Add migration and offline verification

**Files:**
- Create: `scripts/setup.ps1`
- Create: `scripts/verify.ps1`
- Create: `examples/README.md`
- Modify: `README.md`

- [ ] **Step 1: Add setup checks for Python, dependencies, output directory, and optional task registration.**
- [ ] **Step 2: Add a verification command that runs pytest, validates scheduler preview, and checks for forbidden absolute paths.**
- [ ] **Step 3: Document copying the repository to another Windows machine and re-running setup.**
- [ ] **Step 4: Run verification from a temporary copied repository.**

### Task 5: Commit and publish the independent GitHub repository

**Files:**
- Git repository: `D:/project_codex/ai-hot-24h`

- [ ] **Step 1: Initialize Git and inspect the staged file list.**
- [ ] **Step 2: Run all available tests and inspect `git diff --check`.**
- [ ] **Step 3: Create the `heathfris/ai-hot-24h` GitHub repository if it does not exist, preserving the user's selected independent-repository scope.**
- [ ] **Step 4: Commit with a descriptive message and push the default branch.**
- [ ] **Step 5: Confirm the remote URL, commit, and clean worktree.**
