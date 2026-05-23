# sample/

What a finished episode looks like — both the markdown script Anthropic
produces and the rendered audio.

## Files

| File | What it is |
|---|---|
| `script-sample.md` | The markdown script (this is what your **Synthesize digest** node outputs each week — passes to **Generate audio (ElevenLabs)** next) |
| `episode-sample.mp3` | The rendered audio (2 min 40 sec, 1.3 MB) |

## Important caveat about the sample audio

This sample was rendered with **macOS `say` (Samantha voice)** because the
template repo can't ship audio that requires my API keys to produce. Your
production episodes will be rendered with **ElevenLabs** (`eleven_turbo_v2_5`
in the default config), which sounds dramatically more natural — closer to
"a real podcast host" than "a TTS demo."

To hear what production audio sounds like, listen to any commercial
ElevenLabs voice sample at <https://elevenlabs.io/app/voice-library>.

## The full production pipeline

```
content_items table (your KB)
       │
       ▼
[ Filter & tier-score ]   ← your tier patterns from config.yml
       │
       ▼
[ Synthesize digest ]     ← Anthropic Opus 4.7 produces a markdown like script-sample.md
       │
       ▼
[ Generate audio ]        ← ElevenLabs renders MP3 from the script
       │
       ▼
[ Commit to feed repo ]   ← GitHub Contents API write
       │
       ▼
[ GHA regenerates RSS ]   ← build_feed.py reads episodes/, writes index.xml
       │
       ▼
[ Netlify auto-deploys ]  ← serves at <subdomain>.netlify.app
       │
       ▼
   Apple Podcasts / Pocket Casts / etc.
```
