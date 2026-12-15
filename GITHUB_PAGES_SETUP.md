# GitHub Pages & Branch Protection Setup Guide

This guide walks through the one-time GitHub repository configuration required after pushing `catholic-readings-english-api` to GitHub:

1. Publishing the static JSON API via **GitHub Pages**
2. Allowing **GitHub Actions** to open weekly sync pull requests
3. Protecting the **`main`** branch

---

## 1. Enable GitHub Pages

1. Open your repository on GitHub (`https://github.com/AndrewTran03/catholic-readings-english-api`).
2. Go to **Settings → Pages** (left sidebar under *Code and automation*).
3. Under **Build and deployment**:
   - **Source:** `Deploy from a branch`
   - **Branch:** `main` and folder `/ (root)`
4. Click **Save**.
5. Wait 1–2 minutes for the first `pages-build-deployment` run to finish under the **Actions** tab, then verify the live endpoints:
   - `https://andrewtran03.github.io/catholic-readings-english-api/readings/index.json`
   - `https://andrewtran03.github.io/catholic-readings-english-api/mappings/bible_books.json`
   - `https://andrewtran03.github.io/catholic-readings-english-api/readings/2026/01-01.json`

> **Note:** If you host this repo under a different GitHub username or repository name, update `API_BASE` in `src/scraper.py` and re-run the yearly generators so `apiEndpoint` and `readings/index.json` point to your new Pages URL.

---

## 2. Allow GitHub Actions to Open Pull Requests

The weekly workflow (`.github/workflows/update-readings.yml`) pushes updated readings to a `bot/sync-readings` branch and opens (or updates) a pull request against `main` instead of pushing directly to `main`.

1. Go to **Settings → Actions → General**.
2. Scroll to **Workflow permissions**.
3. Enable:
   - **Allow GitHub Actions to create and approve pull requests** (checked)
   - *(The workflow already declares `contents: write`, `pull-requests: write`, and `issues: write` explicitly, so the default token permission level can stay on "Read repository contents" or "Read and write".)*
4. Click **Save**.

---

## 3. Set Up Branch Protection on `main`

You can configure protection using either **Repository Rulesets** (recommended, newer GitHub UI) or classic **Branch protection rules**.

### Option A: Repository Ruleset (Recommended)

1. Go to **Settings → Rules → Rulesets** and click **New ruleset → New branch ruleset**.
2. Configure the ruleset:
   - **Ruleset Name:** `Protect main`
   - **Enforcement status:** `Active`
   - **Target branches:** Click **Add target → Include default branch** (targets `main`).
3. Under **Branch rules**, check:
   - **Restrict deletions**
   - **Require a pull request before merging**
     - Required approvals: `0` (if solo maintainer) or `1` (if collaborating with reviewers)
     - Optionally check **Dismiss stale pull request approvals when new commits are pushed**
   - **Block force pushes**
   - *(Optional)* **Require status checks to pass** → click **Add checks** and search for `check` (the job from `.github/workflows/ci.yml`).
     - *Important note on `GITHUB_TOKEN` PRs — see section 4 below.*
4. Click **Create**.

### Option B: Classic Branch Protection Rule

1. Go to **Settings → Branches** and click **Add classic branch protection rule**.
2. **Branch name pattern:** `main`
3. Check:
   - **Require a pull request before merging** (set required approvals to `0` or `1`)
   - *(Optional)* **Require status checks to pass before merging** → select `check`
   - Keep **Allow force pushes** and **Allow deletions** unchecked.
4. Click **Create** (or **Save changes**).

---

## 4. Important Note: Required Status Checks & Bot PRs

By design, GitHub does **not** trigger `pull_request` workflows (like `.github/workflows/ci.yml`) on PRs created with the default `secrets.GITHUB_TOKEN` (to prevent infinite workflow loops).

Because `.github/workflows/update-readings.yml` already runs `PYTHONPATH=. python src/validate.py` before opening the PR, you have two clean choices:

- **Simplest (recommended for solo/small repos):** Keep **Require a pull request before merging** enabled on `main`, and leave `check` as an informational check (not a hard merge blocker) — `ci.yml` still runs automatically on every human PR and every merge to `main`.
- **Strict required `check` on bot PRs too:** Create a Fine-Grained Personal Access Token (PAT) scoped to this repository with **Contents: Read and write** and **Pull requests: Read and write**, store it as a repository secret named `SYNC_PR_TOKEN` (**Settings → Secrets and variables → Actions**), and replace `secrets.GITHUB_TOKEN` with `secrets.SYNC_PR_TOKEN` in the `Open or update pull request` step of `.github/workflows/update-readings.yml`.

---

## 5. Verify the Setup

1. Go to the **Actions** tab → **Sync Vietnamese Catholic Readings** → **Run workflow** (leave `year` blank) to confirm the workflow runs cleanly.
2. When new or upgraded readings are available, a PR from `bot/sync-readings` → `main` will appear automatically. Merging it publishes the updated JSON files to GitHub Pages within ~1–2 minutes.
