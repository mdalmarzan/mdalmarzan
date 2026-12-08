# Setup

1. Create a **public** repository named exactly `mdalmarzan` (same as the username). GitHub shows its
   `README.md` on the profile.
2. Copy everything in this folder into it and push to `main`.
3. Repository **Settings > Actions > General > Workflow permissions**: choose *Read and write permissions*.
4. **Actions > Contribution snake > Run workflow**. The first run creates the `output` branch the snake
   image is read from. After that it refreshes every 12 hours.
5. Open your profile. The stat cards load from public services and can take a moment.

## Editing

```bash
pip install fonttools brotli
python scripts/build_assets.py
```

All copy, links, stages and stack items live in the data block at the top of the script. Commit the
regenerated `assets/*.svg`.

## If a stat card shows an error

The three stat cards come from hosted services (`github-readme-stats.vercel.app` and
`streak-stats.demolab.com`). Public instances are rate-limited and occasionally down. Both projects
document self-hosting and GitHub Action alternatives; swap the `src` URL in `README.md` for your own.
Nothing else in the README depends on a third party.
