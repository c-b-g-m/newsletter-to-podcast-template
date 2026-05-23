# feed-repo-scaffold

Copy the **contents of this directory** into a **separate repository** —
the one you create to host the MP3s and serve the RSS feed.

> Don't copy this folder verbatim into your feed repo. Copy what's inside it
> (the `scripts/`, `.github/`, `index.xml`, `feed_config.py`, etc.) into the
> root of your new repo.

## What this gives you

A self-rebuilding RSS feed:

1. n8n commits a new MP3 to `episodes/digest-YYYY-MM-DD.mp3` each week.
2. The GitHub Actions workflow (`.github/workflows/build-feed.yml`) detects
   the push, runs `scripts/build_feed.py`, regenerates `index.xml` from the
   filesystem, and commits the updated feed.
3. Netlify auto-deploys on push and serves both the MP3s and `index.xml`
   at `<your-subdomain>.netlify.app`.

`index.xml` is derived state — never hand-edit it. Edit `feed_config.py`
and the GHA will regenerate.

## Setup checklist (in your new feed repo)

1. Create a new GitHub repo. Private is fine — Netlify still serves it publicly.
2. Copy these files into the repo root:
   ```
   .github/workflows/build-feed.yml
   scripts/build_feed.py
   feed_config.py
   index.xml
   cover.png            ← supply your own 1400x1400 PNG (Apple requires 1400–3000px square)
   episodes/            ← empty folder; n8n will populate it weekly
   README.md            ← (this file is fine to keep, edit if you want)
   ```
3. Edit `feed_config.py`: replace every value with your actual podcast metadata.
4. Provide your own `cover.png`. 1400×1400 minimum, square, RGB (not RGBA-with-transparency).
5. Push to GitHub.
6. Connect Netlify to the repo: New Site → Import from Git → pick the repo →
   build command empty → publish directory `.` (repo root) → deploy.
7. Once deployed, verify:
   ```
   curl -I https://<subdomain>.netlify.app/index.xml      # 200, application/xml
   curl -I https://<subdomain>.netlify.app/cover.png      # 200, image/png
   ```
8. Manually trigger the GHA once to confirm it works:
   ```
   gh workflow run "Build RSS feed" --repo <your-username>/<your-feed-repo>
   ```

## How the GHA works

- Triggers on push to `main` when files under `episodes/` change, plus manual
  `workflow_dispatch`.
- Runs `python scripts/build_feed.py`, which scans `episodes/*.mp3`, reads
  metadata via `mutagen`, and writes a fresh `index.xml`.
- Commits the new `index.xml` with `[skip ci]` so the bot's commit doesn't
  retrigger the workflow.
- Idempotent: re-running with no episode changes produces zero diff and zero
  commit churn (the script derives `lastBuildDate` from the newest episode,
  not `now()`).

## Local testing

```
pip install mutagen
python scripts/build_feed.py
diff index.xml <(git show HEAD:index.xml)
```

If the diff is non-empty, something about the episodes or config changed.
