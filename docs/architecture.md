# Architecture

The pipeline in one page.

## The stages

```
┌──────────────────────────────────────────────────────────────────────┐
│  WEEKLY CRON (n8n)                                                   │
└──────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌──────────────────────────────────────────────────────────────────────┐
│  STAGE 1 — FETCH SIGNALS                                             │
│  Source-specific. Default: Supabase content_items query.             │
│  Output: array of signal objects with tldr/summary/relevance_score.  │
└──────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌──────────────────────────────────────────────────────────────────────┐
│  STAGE 2 — FILTER + TIER-SCORE                                       │
│  Drop unsynthesized rows; apply tier boost (T1/T2/T3); dedupe by     │
│  source_url; sort by adjusted_score; quality-gate at min_signals.    │
│  Output: {skip: bool, signal_count: n, items: [...], week_label}     │
└──────────────────────────────────────────────────────────────────────┘
              │
              ▼
       ┌──────┴──────┐
       │ Quality     │
       │ gate (IF)   │
       └─────┬───────┘
             │
       false ┘   └── true ────────┐
             │                    │
             ▼                    ▼
   ┌────────────────┐   ┌──────────────────────┐
   │ Log skip       │   │ STAGE 3 — SYNTHESIZE │
   │ (Supabase row, │   │ Anthropic Opus 4.7   │
   │ status=skipped)│   │ produces markdown    │
   └────────────────┘   │ podcast script.      │
                        └──────────┬───────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │ STAGE 4 — TTS        │
                        │ ElevenLabs renders   │
                        │ MP3 from script.     │
                        └──────────┬───────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │ STAGE 5 — ENCODE     │
                        │ base64 + filename    │
                        │ derived from date.   │
                        └──────────┬───────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │ STAGE 6 — COMMIT     │
                        │ GitHub Contents API  │
                        │ PUT to feed-repo     │
                        │ episodes/*.mp3       │
                        └──────────┬───────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │ Log success          │
                        │ (Supabase row,       │
                        │ status=succeeded)    │
                        └──────────────────────┘

   ──────────────────────────────────────────────────────
   (the next stage runs in the FEED REPO, not in n8n)
   ──────────────────────────────────────────────────────

┌──────────────────────────────────────────────────────────────────────┐
│  STAGE 7 — REGENERATE RSS (GitHub Actions)                           │
│  Triggered by push to episodes/**. build_feed.py scans episodes/,    │
│  parses date + duration, writes a fresh index.xml. Commits with      │
│  [skip ci] to avoid loop.                                            │
└──────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌──────────────────────────────────────────────────────────────────────┐
│  STAGE 8 — SERVE (Netlify)                                           │
│  Auto-deploys on push to main. Serves index.xml + episodes/*.mp3 +   │
│  cover.png at <subdomain>.netlify.app.                               │
└──────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌──────────────────────────────────────────────────────────────────────┐
│  STAGE 9 — DELIVER (podcast apps)                                    │
│  Apple Podcasts / Pocket Casts / Overcast / etc. poll the feed and   │
│  pull new episodes. Listeners see them within a few hours.           │
└──────────────────────────────────────────────────────────────────────┘
```

## Why this shape

**Two repos, not one.** The pipeline repo (this template) doesn't host
the MP3s — those go in a separate feed repo that's Netlify-linked. This
keeps the public-facing podcast infrastructure (the feed repo) isolated
from the orchestration layer (n8n + secrets + private logic).

**GHA regenerates the RSS, not n8n.** n8n only commits the MP3. The feed
repo owns its own format. If you ever manually edit or delete an episode,
the next GHA run self-heals: the filesystem is the source of truth for
the feed, and `lastBuildDate` is derived from the newest episode's pubDate
so reruns are idempotent.

**Quality gate as silent skip + audit row.** A week with fewer than 3
qualifying signals just produces a `pipeline_runs` row with `status=skipped`
and ends quietly. No half-baked episode, no notification spam. You can
spot missed weeks by querying `pipeline_runs` or building a dashboard tile.

**Static placeholders, not runtime templating.** n8n doesn't have a config
file mechanism — you can't reference `config.yml` from inside a workflow
JSON at runtime. So the template uses `__PLACEHOLDER__` tokens that you
find-and-replace BEFORE importing. After import, the workflow is fully
static. Trade-off: if you later change your podcast title, you have to
edit the prompt in n8n directly (small cost) rather than just changing a
config file (smaller cost).

## What this architecture is NOT good at

- **Real-time / on-demand publishing.** Cron-driven only. If you want "publish when ready," add a manual trigger node and forget the schedule.
- **Long-form / interview podcasts.** This is for synthesized digests, not edited audio. Don't try to retrofit it for show production.
- **Heavy listener counts.** Free Netlify bandwidth is 100GB/month. ~1000 listeners × 4 episodes/mo × 15MB = 60GB. Fine for now. Past ~1500 listeners, move MP3 hosting to S3/R2/Backblaze with a Cloudflare CDN.
- **Per-listener authentication.** Anyone with the feed URL can subscribe. For paid/private podcasts, use a service like Supercast.
