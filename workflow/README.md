# workflow/

The n8n workflow JSON that drives the weekly digest pipeline.

## What ships here

- **`supabase-variant.json`** — Fully working pipeline. 10 nodes:
  Schedule → fetch from Supabase → filter & tier-score → IF (quality gate) →
  Anthropic synthesis → ElevenLabs TTS → base64-encode → GitHub PUT →
  (optionally) Supabase logging on both branches.

That's it — one variant. If your knowledge base is in Obsidian, RSS feeds,
Notion, or a plain markdown folder, see [`docs/signal-source-adapters.md`](../docs/signal-source-adapters.md)
for the patterns to swap in. You'll be modifying the `Fetch KB signals`
and `Filter & tier-score signals` nodes — the rest of the pipeline is
source-agnostic.

## Before importing into n8n

The JSON contains `__PLACEHOLDER__` tokens that must be filled in. Use
find-and-replace in your editor before importing, OR do it in n8n's UI
after import (slower but more visual).

Required replacements:

| Token | Where it comes from | Example |
|---|---|---|
| `__YOUR_SUPABASE_PROJECT_REF__` | Supabase project URL | `abcd1234efgh` (the subdomain) |
| `__YOUR_ELEVENLABS_VOICE_ID__` | ElevenLabs voice library | `21m00Tcm4TlvDq8ikWAM` (this is "Rachel", a public demo voice — pick your own from the voice library) |
| `__YOUR_GITHUB_OWNER__` | Your GitHub username/org | `your-username` |
| `__YOUR_FEED_REPO__` | The feed repo name | `your-feed-repo` |
| `__YOUR_NETLIFY_SUBDOMAIN__` | Your Netlify site subdomain | `your-podcast-feed` |
| `__YOUR_NAME__` | Your name (used in synthesis prompt) | `Jane Doe` |
| `__PODCAST_TITLE__` | Podcast title (matches config.yml > podcast.title) | `Jane's Weekly Digest` |
| `__SECTION_1_NAME__`, `__SECTION_1_DESCRIPTION__`, `__SECTION_1_SO_WHAT__` | Per-section labels from config.yml > synthesis.topic_clusters | `AI Tooling`, `AI tools and adoption`, `so what for the AI tooling stack` |
| `__SECTION_2_*__`, `__SECTION_3_*__` | Same, for the other two sections | — |
| `__WORD_COUNT_MIN__`, `__WORD_COUNT_MAX__` | From config.yml > synthesis.target_word_count_* | `1500`, `3000` |
| `__VOICE_GUIDE__` | From config.yml > synthesis.voice_guide | (paste the whole block) |
| `REPLACE_WITH_YOUR_CRED_ID` (5x) | n8n credential IDs you create | (n8n auto-fills when you re-link the credential) |

The two T1/T2/T3 regex blocks at the top of the **Filter & tier-score
signals** node are NOT in placeholder form — they're shown with example
patterns. Edit them in the node's JS code panel after import.

## Credentials you'll need to create in n8n

| Credential | Type | Purpose |
|---|---|---|
| Supabase service_role (HTTP Header Auth variant) | `httpHeaderAuth` | Used by **Fetch KB signals**. Header name `Authorization`, value `Bearer YOUR_SERVICE_ROLE_KEY` |
| Anthropic API | `anthropicApi` | Used by **Synthesize digest** |
| ElevenLabs xi-api-key | `httpHeaderAuth` | Header name `xi-api-key`, value is your ElevenLabs key |
| GitHub PAT (contents:write) | `httpHeaderAuth` | Header name `Authorization`, value `Bearer YOUR_PAT` (fine-grained PAT scoped to the feed repo only) |
| Supabase API (native) | `supabaseApi` | Used by **Log skip/success to Supabase** nodes (only if logging enabled) — handles both `apikey` and `Authorization` headers automatically. Different from the HTTP-header-auth credential above. |

## Disabling logging

If `pipeline_logging.enabled: false` in your config.yml, delete the two
`Log skip to Supabase` and `Log success to Supabase` nodes after import.
The pipeline runs the same — you just won't have audit rows in Supabase.

## Cost estimate per weekly run

| Step | Cost |
|---|---|
| Supabase query | Free (within free tier) |
| Anthropic synthesis (Opus 4.7, ~3k input + ~3k output tokens) | ~$0.20 |
| ElevenLabs TTS (~15 min audio at eleven_turbo_v2_5) | ~$0.05 |
| GitHub Contents API write | Free |
| Netlify deploy | Free (within free tier) |
| **Total** | **~$0.25/week** ≈ **$13/year** |

Downgrade `anthropic_model` to `claude-sonnet-4-6` to cut synthesis cost
to ~$0.05.
