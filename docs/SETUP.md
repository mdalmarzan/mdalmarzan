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

## 2. Turn on the workflows

Two workflows keep the profile live. Check **Actions** for green runs.

- **Refresh stats** rebuilds `stats.svg`, `langs.svg` and `activity.svg` from your GitHub data every 6 hours and
  commits them. Run it once now: **Actions > Refresh stats > Run workflow**. Until it runs, the cards show the
  numbers shipped in `data/stats.json`.
- **Contribution snake** creates the `output` branch the snake image is read from. The push in step 1 starts it. Check **Actions** for a green run. If it fails with a 403, open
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

## Third-party services

None. The stats, languages and activity cards are generated inside your own repository, so they cannot be rate-limited
or taken down by someone else's server. To refresh them by hand: `GITHUB_TOKEN=<token> python scripts/fetch_stats.py`.

Language shares start out counted by repository (from the shipped data). After the first **Refresh stats** run they
switch to code size, as reported by the GitHub API.
