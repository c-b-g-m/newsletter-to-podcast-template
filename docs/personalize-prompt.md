# Personalizing the synthesis prompt

The default prompt produces a generic spoken-format digest with three topic
clusters. You'll want to tune it for your voice and topics. This doc shows
what to change and where.

## What's in the prompt

The full prompt lives in `workflow/supabase-variant.json` inside the
**Synthesize digest** node's `messages.values[0].content` field. After
import into n8n, you can edit it directly in the node panel — much easier
than touching the JSON.

The prompt has six logical sections (in order):

1. **Role + audience framing** — "synthesizing for [person] who listens during commute"
2. **Output structure** — exact markdown shape with cold open, sections, close
3. **Writing rules** — short sentences, no em-dashes, pronunciation guidance
4. **Voice guide** — your specific tone preferences
5. **Grouping note** — how to handle uneven distribution across sections
6. **Begin instruction** — "Begin the markdown output now."

## Things to change first

### 1. Topic clusters (the biggest lever)

Default has three: `__SECTION_1__`, `__SECTION_2__`, `__SECTION_3__`. Each
needs three pieces:

| Field | Example | What it does |
|---|---|---|
| `__SECTION_N_NAME__` | "AI Tooling" | Shows up as an `##` header in the script and announces the section aloud |
| `__SECTION_N_DESCRIPTION__` | "AI tools, agent architecture, model releases" | Helps Claude route signals to the right section |
| `__SECTION_N_SO_WHAT__` | "so what for the AI tooling stack" | The closing line for the section — tells Claude what kind of takeaway you want |

Edit all three for each cluster. You can have 2 sections, 4 sections, 5
sections — just add or remove blocks in the prompt.

### 2. Voice guide

The default is generic. Replace with your actual voice. Examples that
work well:

> **Direct. No filler. Numbers over adjectives. No hedging language.
> Comfortable with "I don't know." Pushes back on the source if the
> argument is weak — doesn't just summarize.**

> **Warm but punchy. Conversational like a friend who reads a lot. Quotes
> liberally. Names sources by their actual names, not just "one analyst."
> Allergic to consultant-speak.**

Drop your voice description into `__VOICE_GUIDE__` in the prompt.

### 3. Target length

`__WORD_COUNT_MIN__` and `__WORD_COUNT_MAX__` in the prompt control total
length. Defaults are 1500–3000 (≈10–20 spoken minutes at conversational
pace).

For shorter episodes (5–8 min commute), use 800–1500. For deeper dives
(25–35 min), use 4000–5500.

ElevenLabs `eleven_turbo_v2_5` reads ~150-170 words/minute, so do the math.

### 4. Cold open + close instructions

The default cold open is "one-sentence hook + one-sentence preview." If
you prefer a different opening (e.g., always lead with a numbered stat,
always start with a question), edit those bracketed instructions in the
prompt.

The default close is "single specific action." Same — edit to match
what you want each episode to end on.

## Things you probably want to leave alone

- **The "no em-dashes" rule.** Em-dashes don't read aloud well — they create awkward pauses. Resist removing.
- **The "no URLs in spoken text" rule.** Apple Podcasts won't auto-link from audio anyway, and URLs read aloud are useless.
- **The "[verify this number]" instruction.** This is a hallucination guard. Removing it raises the risk of fabricated statistics.
- **The "begin the markdown output now" terminator.** Without it, Claude sometimes adds preamble like "Sure, here's your digest:" that breaks downstream parsing.

## Testing changes safely

Before activating the workflow for real:

1. In n8n, open the **Synthesize digest** node.
2. Edit the prompt.
3. Click **Execute previous nodes** to populate `$json` with real data.
4. Click **Test step** on the Synthesize node only.
5. Read the output. If it's wrong shape, the downstream nodes will fail —
   fix the prompt before saving.

This is much faster than waiting for a Wednesday run to see the result.

## A note on model choice

Default: `claude-opus-4-7`. Best quality, ~$0.20/run.

If you want to cut cost ~75%, switch to `claude-sonnet-4-6` in the node's
`modelId` field. Sonnet handles this prompt well — the structural
constraint is what's hard, not the reasoning, and Sonnet follows
structural constraints faithfully.

Don't use Haiku for synthesis — it follows the structure but the prose
quality drops noticeably. Haiku is fine for the per-item extraction step
in the RSS variant though.
