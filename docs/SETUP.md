# Setup

## 1. Push to GitHub

Create an **empty, public** repository named exactly `mdalmarzan` on GitHub (same as your username; no
README, no .gitignore, no licence). Then, inside the unzipped `mdalmarzan` folder:

```bash
git init -b main
git add .
git commit -m "Add profile README"
git remote add origin https://github.com/mdalmarzan/mdalmarzan.git
git push -u origin main
```

GitHub shows this repository's `README.md` at https://github.com/mdalmarzan.

### Already pushed an earlier copy?

If `github.com/mdalmarzan/mdalmarzan` already exists, replace its contents instead of creating a new repo:

```bash
git clone https://github.com/mdalmarzan/mdalmarzan.git
cd mdalmarzan
# delete the old files, then copy everything from this folder in (keep the hidden .git folder)
git add -A
git commit -m "Rebuild profile"
git push
```

## 2. Turn on the snake

The push in step 1 starts the **Contribution snake** workflow, which creates the `output` branch the
snake image is read from. Check **Actions** for a green run. If it fails with a 403, open
**Settings > Actions > General > Workflow permissions**, choose *Read and write permissions*, then use
**Actions > Contribution snake > Run workflow**. It refreshes every 12 hours after that.

## 3. Check the profile

Open your profile. The animated assets load straight from the repo. The three stat cards load from
public services and can take a moment on first view.

## Editing

```bash
pip install -r requirements.txt
python scripts/build_assets.py
```

All copy, links, stages and stack items live in the data block at the top of the script. Commit the
regenerated `assets/*.svg`.

## If a stat card shows an error

The three stat cards come from hosted services (`github-readme-stats.vercel.app` and
`streak-stats.demolab.com`). Public instances are rate-limited and occasionally down. Both projects
document self-hosting and GitHub Action alternatives; swap the `src` URL in `README.md` for your own.
Nothing else in the README depends on a third party.
