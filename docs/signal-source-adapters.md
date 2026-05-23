# Signal source adapters

The shipped workflow queries **Supabase** for signals. If your KB lives
elsewhere, swap the first two nodes (`Fetch KB signals` and the input
normalization at the top of `Filter & tier-score signals`). Everything
downstream is source-agnostic — it only cares that you produce an array
of objects with these fields:

```js
{
  id: string,                    // any unique identifier
  title: string,
  tldr: string,                  // one-sentence summary
  summary: string,               // multi-paragraph summary
  topics: string[],              // optional, used for filtering
  relevance_score: number,       // 0-1; used for tier-boost ordering
  source_url: string,            // optional, used for dedupe
  trusted_voice: string,         // optional, matched against tier patterns
  executive_angle: string,       // optional, "why this matters to a leader"
  actionable_takeaway: string,   // optional, "what to do about it"
}
```

If your source doesn't already have synthesized fields (`tldr`, `summary`,
etc.), you have two options:

- **Pre-process at ingestion time** — write a separate pipeline that takes raw newsletters and produces these fields. Cheaper at digest time.
- **Per-item synthesis inside the workflow** — add a Claude call per item right after fetching. Heavier weekly cost (~$0.01-0.05 per item depending on length), but no separate ingestion pipeline needed.

---

## Variant 1: Obsidian (most common)

Assumes your Obsidian vault is **git-backed** (via Obsidian Git plugin or
similar). n8n queries GitHub directly — no local file dependency, works
in n8n Cloud.

**Vault structure assumed:**
```
your-vault/
└── newsletters/
    ├── 2026-05-22-source-a-title.md
    ├── 2026-05-22-source-b-title.md
    └── ...
```

**Each note's frontmatter:**
```yaml
---
source: source-a               # used by tier patterns
date: 2026-05-22
relevance: 0.85                # 0-1
topics: [ai-adoption, hr-tech]
url: https://example.com/post
---

**TLDR**: One-sentence summary.

**Summary**:
Multiple paragraphs...

**Takeaway**: What to do about it.
```

**Node swap:**

Replace `Fetch KB signals` with:

1. **GitHub HTTP request** — `GET /repos/{owner}/{vault-repo}/contents/newsletters?ref=main`
   Returns a directory listing.
2. **Filter** — keep entries where `name` matches `YYYY-MM-DD-*.md` and `YYYY-MM-DD` is within the last 7 days.
3. **Per-file HTTP request** — `GET` each file's `download_url` to fetch raw markdown.
4. **Parse markdown** — extract YAML frontmatter + body sections. Use a JS Code node with a small frontmatter parser:
   ```js
   const lines = $json.body.split('\n');
   const fmStart = lines.indexOf('---');
   const fmEnd = lines.indexOf('---', fmStart + 1);
   const fm = Object.fromEntries(
     lines.slice(fmStart + 1, fmEnd).map(l => {
       const [k, ...v] = l.split(':');
       return [k.trim(), v.join(':').trim()];
     })
   );
   const bodyText = lines.slice(fmEnd + 1).join('\n');
   // Extract sections by regex from bodyText
   const tldr = bodyText.match(/\*\*TLDR\*\*[:：]?\s*(.+?)(?:\n\n|$)/s)?.[1] || '';
   const summary = bodyText.match(/\*\*Summary\*\*[:：]?\s*([\s\S]+?)(?:\n\n\*\*|$)/)?.[1] || '';
   const takeaway = bodyText.match(/\*\*Takeaway\*\*[:：]?\s*(.+?)(?:\n\n|$)/s)?.[1] || '';
   return [{
     json: {
       id: $json.name,
       title: $json.name.replace(/^\d{4}-\d{2}-\d{2}-/, '').replace(/\.md$/, ''),
       tldr, summary, actionable_takeaway: takeaway,
       trusted_voice: fm.source,
       relevance_score: parseFloat(fm.relevance || '0.5'),
       topics: (fm.topics || '').replace(/[\[\]]/g, '').split(',').map(s => s.trim()),
       source_url: fm.url,
     },
   }];
   ```
5. Pass the array to the existing `Filter & tier-score signals` node.

**Tradeoffs:**
- ✓ No extra Claude calls — frontmatter carries the metadata
- ✓ Notes are useful as standalone records (Obsidian doubles as your KB)
- ✗ Requires disciplined note-taking with consistent frontmatter
- ✗ If you take notes in less-structured form, you'll need per-item synthesis (see Variant 2 approach below applied to your markdown)

## Variant 2: RSS feeds (zero-KB setup)

Read directly from newsletter RSS feeds. No knowledge base required —
the cost is a per-item synthesis pass.

**Node swap:**

Replace `Fetch KB signals` with:

1. **n8n RSS Feed Read node**, once per source. Configure each with the feed URL and "last 7 days" filter.
2. **Merge** — combine results from all feeds into one array.
3. **Loop over items** with a `SplitInBatches` node (batch size 1).
4. **Per-item Anthropic call** — Claude Sonnet 4.6 or Haiku 4.5 (cheaper than Opus for this) extracts `tldr`, `summary`, `topics`, `relevance_score`, `executive_angle`, `actionable_takeaway` as JSON. Prompt template:
   ```
   Extract structured fields from this newsletter item. Return ONLY valid JSON, no preamble.

   Title: {{ $json.title }}
   Source: {{ $json.creator || $json.author }}
   Published: {{ $json.pubDate }}
   Body:
   {{ $json.content || $json.contentSnippet }}

   Output schema:
   {
     "tldr": "one-sentence summary",
     "summary": "2-3 paragraph summary",
     "topics": ["topic1","topic2"],
     "relevance_score": 0.0-1.0 (your judgment of how broadly relevant this is),
     "executive_angle": "one-line why this matters to a leader",
     "actionable_takeaway": "one-line what to do about it"
   }
   ```
5. **Merge** results back into a single array.
6. Pass to `Filter & tier-score signals`.

**Tradeoffs:**
- ✓ No KB infrastructure — just RSS URLs
- ✓ Adapts to whatever newsletters you subscribe to today
- ✗ Per-item Claude cost: ~$0.01-0.05 × ~20 items/week = ~$0.20-1/run extra
- ✗ Slower runs (one Claude call per item adds latency)
- ✗ Quality depends on RSS feed completeness — many newsletter feeds truncate

## Variant 3: Notion database

Same shape as Obsidian, but using Notion's database API.

**Node swap:**

1. **Notion node** — Query database with filter `Date > now - 7 days`.
2. **JS Code node** — map Notion property names to the expected schema.

Notion is cleaner than Obsidian for this because the database fields are
already structured — no markdown parsing needed. Worse for note-taking
ergonomics IMO, better for pipeline compatibility.

## Variant 4: Plain markdown folder (synced via iCloud, Dropbox, etc.)

n8n Cloud can't reach your local filesystem. Two workarounds:

- **Mirror to GitHub** — a local rsync or git-auto-commit script pushes your markdown folder to a private GitHub repo nightly. Then use the Obsidian variant above against that repo.
- **Use a self-hosted n8n** — n8n self-hosted on a machine that mounts your synced folder can read directly via the `Read Binary File` node.

The GitHub mirror approach is more reliable for unattended weekly cron runs.

---

## Which to pick

| Your situation | Recommended variant |
|---|---|
| Already taking structured Obsidian notes with frontmatter | **Obsidian** |
| Want to start without setting up a KB | **RSS** (accept the per-item cost) |
| Already in Notion for everything | **Notion** |
| Markdown notes synced via iCloud, no git | **Plain folder → GitHub mirror → Obsidian variant** |
| Already running a Supabase-backed second brain | **Use the shipped Supabase variant as-is** |

---

## A note on tier patterns regardless of variant

The tier-pattern matching (T1/T2/T3 regex in `Filter & tier-score signals`)
expects the row to have a `trusted_voice`, `source_url`, or `title` field.
As long as your adapter produces at least one of those three, tier matching
works without modification.
