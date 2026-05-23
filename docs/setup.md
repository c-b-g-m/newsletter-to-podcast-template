# Setup walkthrough

End-to-end build. ~60-90 min the first time. ~20 min if your AI is doing it.

> **Before you start:** read the "⚠️ About the signal source" section in the
> main [README](../README.md). If you're not using Supabase, jump to
> [signal-source-adapters.md](signal-source-adapters.md) first and adapt
> the workflow before continuing here.

## 0. Prerequisites

- A GitHub account
- An n8n instance (n8n Cloud free trial works; or self-host)
- A Supabase account (free tier is fine) — or a different signal source per the adapters doc
- An Anthropic account with API access (Console → API Keys)
- An ElevenLabs account (Creator tier or above to clone voices; free tier for stock voices)
- A Netlify account (free tier)

## 1. Fill in `config.yml`

```bash
cp config.example.yml config.yml
```

Open `config.yml` in your editor. Replace every placeholder value. The file
is your single source of truth — every other file in the repo references
values from here.

Pay special attention to:

- `podcast.title` — visible in podcast apps; pick the real one now, hard to change later (it becomes the GUID anchor for subscribers)
- `deployment.netlify_subdomain` — must be globally unique; check availability later in Netlify
- `synthesis.topic_clusters` — defines your output structure (default: 3 clusters)
- `scoring.tier_patterns` — your trusted-voice tier 1/2/3 patterns

## 2. Apply the Supabase schema

In Supabase: Project → SQL Editor → New Query → paste `supabase/schema.sql`
→ Run.

This creates `content_items` (the table the workflow queries) and
`pipeline_runs` (optional log). Verify:

```sql
SELECT count(*) FROM content_items;  -- should return 0
SELECT count(*) FROM pipeline_runs;  -- should return 0
```

**Important:** this template does NOT include a way to GET newsletters
into `content_items`. You're on your own for ingestion. Common patterns:

- Forward newsletter emails to a script that parses + extracts + writes rows
- Use a Save-to-KB browser extension that POSTs to the table
- A daily RSS scraper

Manual seeding works fine for early testing — paste 5-10 rows by hand:

```sql
INSERT INTO content_items (source_type, title, tldr, summary, topics, relevance_score, source_url, trusted_voice)
VALUES (
  'newsletter',
  'AI tool adoption gap in mid-market companies',
  'Survey: 70% of mid-market companies licensed AI tools but <20% have regular usage.',
  'Full summary here, multiple paragraphs...',
  ARRAY['ai-adoption','mid-market'],
  0.85,
  'https://example.com/post',
  'example-source-1'
);
```

## 3. Create the feed repo

1. Create a new GitHub repo named `<your-podcast-feed-repo-name>` (matches `config.yml > deployment.github_repo`). Private is fine.
2. Clone it locally.
3. Copy the **contents of** `feed-repo-scaffold/` into the new repo root (don't copy the folder itself — copy what's inside it).
4. Edit `feed_config.py`: replace the placeholder values to match `config.yml`.
5. Replace `cover.png` with your real 1400×1400 cover art (square, RGB, no transparency). Apple Podcasts requires this size minimum.
6. Commit + push to GitHub.

## 4. Connect Netlify

1. Netlify → Add new site → Import from Git → pick the feed repo.
2. **Build command:** leave empty.
3. **Publish directory:** `.` (repo root)
4. Deploy.
5. Once deployed: Site settings → Domain management → check the auto-generated subdomain or change it to your `config.yml > deployment.netlify_subdomain`.
6. Verify:
   ```bash
   curl -I https://<your-subdomain>.netlify.app/index.xml
   # → 200 OK, application/xml
   curl -I https://<your-subdomain>.netlify.app/cover.png
   # → 200 OK, image/png
   ```

## 5. Set up n8n credentials

In your n8n instance, create five credentials:

| Credential name | Type | Value |
|---|---|---|
| `Supabase service_role` | HTTP Header Auth | Header `Authorization` = `Bearer YOUR_SUPABASE_SERVICE_ROLE_KEY` |
| `Supabase API` | Supabase API (native) | Host = your Supabase URL; Service Role Secret = your service_role key |
| `Anthropic API` | Anthropic API | Your Anthropic API key |
| `ElevenLabs xi-api-key` | HTTP Header Auth | Header `xi-api-key` = your ElevenLabs API key |
| `GitHub PAT (contents:write)` | HTTP Header Auth | Header `Authorization` = `Bearer YOUR_PAT` (fine-grained PAT scoped to the feed repo only) |

The two Supabase credentials are different on purpose: the HTTP-header-auth
one is used by the **Fetch KB signals** node (custom HTTP call), the
native Supabase one is used by the **Log skip/success** nodes (n8n's built-in
Supabase node handles both `apikey` and `Authorization` headers automatically).

## 6. Import the workflow

1. Open `workflow/supabase-variant.json` in your editor.
2. Do find-and-replace for every `__PLACEHOLDER__` token. See `workflow/README.md` for the full list.
3. Save.
4. In n8n: Workflows → Import from File → pick the edited JSON.
5. Open the imported workflow. Click each node and re-link its credential
   (n8n won't auto-link because the credential IDs are different in your
   instance).
6. Open the **Filter & tier-score signals** node. Edit the T1/T2/T3 regex
   patterns at the top to match your tier patterns from `config.yml`.

## 7. Activate + test

1. Top-right toggle: **Active** ON.
2. Click **Execute Workflow** to test once manually.
3. Expected outcomes:
   - If `content_items` has ≥3 qualifying signals: full pipeline runs, MP3 appears in your feed repo's `episodes/` folder, GHA fires, RSS regenerates.
   - If fewer than 3 signals: IF node routes to the false branch, **Log skip to Supabase** writes a row, no MP3 produced.
4. Check your Supabase `pipeline_runs` table for the run record.
5. Check your feed: `https://<subdomain>.netlify.app/index.xml` should show the new episode.

## 8. Subscribe in Apple Podcasts

See [`apple-podcasts-subscribe.md`](apple-podcasts-subscribe.md).

## 9. Schedule

By default, the **Wed 7am trigger** node fires the workflow at `0 7 * * 3`
(Wednesday 7:00 AM). Edit the cron expression in that node if you want a
different cadence. Match `feed_config.py`'s `PUBLISH_TIME` so the RSS
pubDate is accurate.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `Fetch KB signals` returns `[]` despite rows in Supabase | Trailing-whitespace in a query param (PostgREST is strict). Check param values for stray spaces. |
| `[ERROR: invalid syntax]` on a JS expression in an n8n node | `{{ }}` interpolation collides with object-literal `}}`. Disambiguate with spaces or use a single `={{ ... }}` wrapping a JS object. |
| GHA never regenerates `index.xml` | Check workflow ran (Actions tab). Most common cause: the push touched a path outside `episodes/**`. |
| Apple Podcasts rejects the feed | Most common: `<itunes:image>` missing or smaller than 1400×1400. Or `Content-Type` of the MP3 isn't `audio/mpeg`. Verify with `curl -I`. |
| MP3 commit fails with 409 | A file with the same filename already exists in the feed repo. The default filename is date-stamped — you ran twice on the same day. |
