# Subscribing in Apple Podcasts (and other apps)

Your feed URL is the one you configured in Netlify:

```
https://<your-subdomain>.netlify.app/index.xml
```

You don't need to "submit" this to Apple Podcasts Connect unless you want
the show to be **discoverable in Apple Podcasts search**. For a private/
unlisted feed that only you (and people you share the URL with) follow,
you can skip Apple's submission process entirely and just subscribe by URL.

## Apple Podcasts on iPhone — three ways

### Option 1: Tap-to-follow link (cleanest)

Send yourself a link with the `podcast://` scheme instead of `https://`:

```
podcast://<your-subdomain>.netlify.app/index.xml
```

Tap it in Mail, Messages, or any app that linkifies URLs. iOS routes
`podcast://` to the Apple Podcasts app, which opens with a **Follow Show**
prompt.

How to send yourself this link: email yourself, text yourself, or — if
you set up Gmail MCP — create a draft to yourself in seconds.

> Some mail clients won't auto-linkify `podcast://` (only `https://`).
> If the link isn't tappable, fall back to Option 2.

### Option 2: Manual paste in Apple Podcasts

1. Open **Apple Podcasts** on your iPhone.
2. Tap the **Library** tab at the bottom.
3. Top-right corner, tap **…** (three dots).
4. Tap **Follow a Show by URL**.
5. Paste your feed URL: `https://<your-subdomain>.netlify.app/index.xml`
6. Tap **Follow**.

The show appears in your library with all available episodes.

### Option 3: Apple Podcasts on Mac

1. Open **Podcasts.app** on your Mac.
2. Top menu bar: **File → Follow a Show by URL…** (Cmd+U)
3. Paste your feed URL.
4. Click **Follow**.

Subscriptions sync between Mac and iPhone via iCloud (if you're signed
into the same Apple ID on both).

---

## Other podcast apps

| App | How to subscribe by URL |
|---|---|
| **Pocket Casts** | Profile → Settings → "Subscribe to URL" → paste |
| **Overcast** | + (top-left on Podcasts tab) → "Add URL" → paste |
| **Spotify** | ❌ Doesn't support direct RSS subscription. Requires submission via Spotify for Podcasters. |
| **Castro** | Sidebar menu → "Add by URL" → paste |
| **AntennaPod (Android)** | + → "Add podcast by RSS address" → paste |

---

## Sharing the feed with others

If you want a friend to subscribe to your unlisted feed, send them the
same `podcast://` link. They'll get a Follow prompt and the show appears
in their library. The feed itself doesn't authenticate anyone — anyone
with the URL can subscribe. Treat it as "unlisted, not private."

If you genuinely need access control (paid subscribers, internal-only),
the template doesn't support that out of the box. You'd need to:

- Move the MP3 hosting behind authentication (e.g., signed URLs via Vercel/Cloudflare Workers)
- Generate per-listener feed URLs with embedded tokens
- Use a service like Supercast, Pocket Casts Plus, or a custom membership layer

Out of scope for this template.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "Couldn't follow show" in Apple Podcasts | Check `<itunes:image>` is ≥1400×1400. Check feed validates at <https://castfeedvalidator.com>. |
| Show follows but no episodes appear | Episode `<enclosure>` URL must return `Content-Type: audio/mpeg`. Test with `curl -I <url>`. |
| New episodes don't appear after a publish | Apple Podcasts polls feeds every 4-24 hours. Force a refresh: swipe down on the show's page in the app. |
| Old episode URL changed (filename moved) | The `<guid>` field is what subscribers track. Don't change filenames after publish; new filename = new episode in their library. |
