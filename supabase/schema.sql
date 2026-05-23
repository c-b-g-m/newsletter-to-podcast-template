-- newsletter-to-podcast-template — Supabase schema
--
-- Apply this migration if you're using the Supabase signal-source variant.
-- Two tables:
--   1. content_items  — your newsletter knowledge base (the workflow QUERIES this)
--   2. pipeline_runs  — optional run logs (the workflow WRITES to this if enabled)
--
-- How to apply:
--   - Supabase Dashboard → SQL Editor → paste this file → Run
--   - Or: `supabase db push` with this in your migrations folder
--
-- IMPORTANT: This template does NOT include an ingestion pipeline. You're
-- responsible for getting newsletters INTO content_items. Common patterns:
--   - Email forwarding rules + a Gmail->Supabase ingestion script
--   - RSS scrapers writing to this table
--   - Manual paste from a "Save to KB" browser extension
-- See docs/signal-source-adapters.md for ideas.

-- =============================================================
-- 1. content_items — the knowledge base
-- =============================================================
CREATE TABLE IF NOT EXISTS public.content_items (
  id                      uuid PRIMARY KEY DEFAULT extensions.uuid_generate_v4(),
  source_type             text NOT NULL CHECK (source_type IN (
    'url', 'podcast_audio', 'youtube', 'tiktok', 'pdf',
    'document', 'email', 'newsletter', 'screenshot'
  )),
  source_url              text,
  source_date             timestamptz,
  title                   text,
  raw_content             text,                   -- original full text (optional)
  summary                 text NOT NULL,          -- multi-paragraph summary
  tldr                    text NOT NULL,          -- one-sentence summary
  topics                  text[] DEFAULT '{}',    -- e.g. {'ai-agents','hr-tech'}
  trusted_voice           text,                   -- e.g. 'nate-jones'; used by tier matching
  relevance_score         real NOT NULL DEFAULT 0.5 CHECK (relevance_score BETWEEN 0 AND 1),
  executive_angle         text,                   -- one-line "why this matters to a leader"
  actionable_takeaway     text,                   -- one-line "what to do about it"
  archived                boolean NOT NULL DEFAULT false,
  ingested_at             timestamptz NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.content_items IS
  'Knowledge base of synthesized newsletter signals. The newsletter-digest workflow queries this table weekly.';

CREATE INDEX IF NOT EXISTS idx_content_items_source_type
  ON public.content_items (source_type) WHERE archived = false;
CREATE INDEX IF NOT EXISTS idx_content_items_ingested_at
  ON public.content_items (ingested_at DESC) WHERE archived = false;
CREATE INDEX IF NOT EXISTS idx_content_items_relevance
  ON public.content_items (relevance_score DESC, ingested_at DESC) WHERE archived = false;

ALTER TABLE public.content_items ENABLE ROW LEVEL SECURITY;

-- service_role bypasses RLS automatically, so the workflow can read/write.
-- No anon/authenticated policies — KB is not user-facing. If you want a
-- dashboard that reads this table, add a SELECT policy here.

-- =============================================================
-- 2. pipeline_runs — optional run audit log
-- =============================================================
-- The n8n workflow writes one row per run if pipeline_logging.enabled=true
-- in config.yml. Useful for dashboards, observability, and missed-week
-- detection. Skip this table if you don't want logging.

CREATE TABLE IF NOT EXISTS public.pipeline_runs (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  output_type         text NOT NULL,                -- e.g. 'newsletter_digest'
  skill_id            text NOT NULL,                -- canonical pipeline name
  started_at          timestamptz NOT NULL DEFAULT now(),
  finished_at         timestamptz,
  status              text NOT NULL DEFAULT 'running',  -- 'running' | 'succeeded' | 'skipped' | 'failed'
  model_used          text,                         -- e.g. 'claude-opus-4-7' (filled by Anthropic node response)
  output_path         text,                         -- audio URL on success
  items               jsonb DEFAULT '[]'::jsonb     -- manifest of what the run produced
);

COMMENT ON TABLE public.pipeline_runs IS
  'One row per pipeline execution. Source of truth for "did this week run?"';

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_output_type_started
  ON public.pipeline_runs (output_type, started_at DESC);

ALTER TABLE public.pipeline_runs ENABLE ROW LEVEL SECURITY;
-- Same as above: workflow uses service_role, so no extra policies needed.
-- Add SELECT policies if you build a dashboard that reads this.

-- =============================================================
-- Smoke test (uncomment to verify the migration applied cleanly)
-- =============================================================
-- INSERT INTO public.content_items (source_type, title, tldr, summary, relevance_score)
-- VALUES ('newsletter', 'Smoke test', 'TLDR here.', 'Summary here.', 0.5)
-- RETURNING id;
-- DELETE FROM public.content_items WHERE title = 'Smoke test';
