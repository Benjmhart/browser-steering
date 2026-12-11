# browser-steering

Your coding agent drives a browser faster, more accurately and on far fewer tokens. This Claude Code plugin has two
parts:
- **A playbook skill.** It teaches Claude to ask the page a question instead of looking at all of it, to act by
  reference instead of by pixel, and to check results by reading them.
- **Two hooks.** They cap page reads and shrink large images before they enter the context.

This README is also the tutorial: what each habit saves, measured, and why it is more accurate as well.

## What looking at a page costs

Everything an agent observes stays in its context for the rest of the session, and every later turn pays for it
again. These numbers come from `python3 bench/measure.py`, run on real pages in a headless Chromium:

| page | screenshot 1920×1080 | screenshot 1024×768 | whole text | text, capped 6k chars | every element | interactive only | one answer by script |
|---|---|---|---|---|---|---|---|
| en.wikipedia.org/wiki/Web_browser | 1,844 | 1,049 | 5,028 | 1,500 | 12,500 | 3,601 | 22 |
| github.com/anthropics/claude-code | 1,844 | 1,049 | 1,095 | 1,095 | 8,618 | 1,036 | 20 |
| news.ycombinator.com | 1,844 | 1,049 | 974 | 974 | 5,364 | 984 | 14 |

How the columns were measured, all in tokens:
- **Screenshots** use the published estimate of width × height / 750, after the long edge is scaled to 1,568 px.
- **Text** is counted at 4 characters a token. "Every element" is capped at 50,000 characters, the read tools' default.
- **One answer by script** is a script that returns one link's text and URL.

What the table shows:
- **A script returning one value is 50 to 600 times cheaper** than any way of looking at the whole page. It is also
  exact: there are no coordinates to miss and no pixels to misread.
- **Every element is the most expensive way to look.** Interactive elements only cost 3 to 8 times less, and
  `find` costs less still.
- **A screenshot is not the worst for tokens, but it is the worst for accuracy.** Clicking from one means guessing
  coordinates, and checking a result from one means reading pixels. Use screenshots to judge how something looks,
  never to find a button. A 1024×768 window costs about 40% less per shot than a 1920×1080 one.

## The habits

The skill tells Claude to work like this whenever it drives a browser:

1. **Right browser, own tab, small window.** Check the profile first, so its logins are the right ones. Open a tab of
   its own rather than taking over one of yours. Resize to 1024×768 once, before any screenshot.
2. **Look with text, cheapest first:**
   1. A script that returns just the answer.
   2. `find`.
   3. `read_page` limited to interactive elements, or to one region by `ref_id`.
   4. `get_page_text`, capped.
   5. A screenshot, only to judge looks.
3. **Act by reference.** Click and type by `ref`, fill fields with `form_input`, and batch steps it can predict.
4. **Wait for a condition, not a time.** Poll for the element, the URL or the spinner, with a timeout, instead of
   sleeping and taking a screenshot.
5. **Check by reading.** After an action, read the URL, the field's value or the message text, by script.
6. **Long jobs go to a subagent**, which returns only the result. Its screenshots stay out of the main context.
7. **It steers; you sign in and approve.** Claude does the whole job in the page itself, and hands you only a sign-in,
   a 2FA code, a CAPTCHA, a payment or a click that is yours to give. With
   [point-here](https://github.com/Benjmhart/point-here), it puts a numbered box and an arrow on the spot instead of a
   description. With [agent-decide](https://github.com/Benjmhart/agent-decide), it hands you the tab (`tabs look`) and
   waits for the page to move on (`tabs wait`), then carries on by itself: you never have to say you're done. A
   sign-in you'll do later becomes a link on your to-do list, which opens already marked when you get to it.

The same habits apply to Playwright: `page.evaluate` returning one value, `getByRole` locators, `waitFor` a
condition, and screenshots of one element.

## The hooks

Both hooks change only the default. When a call sets a value itself, that value wins.

- **browser-budget.** Claude in Chrome's `read_page` and `get_page_text` return up to 50,000 characters by default
  (about 12k tokens), and `read_page` includes every element, hidden ones too. The hook makes the default 6,000
  characters, and makes `read_page` return interactive elements only unless the call asks for a region or a filter.
  It applies inside `browser_batch` too.
- **image-downscale.** When Claude reads an image larger than 1,024 px on either side, the hook substitutes a 1,024 px
  copy. That is the size the model ends up seeing anyway, so the agent rarely loses detail it could have used. Name a
  file `*.full.png` to read it whole, or crop it to the region you need. It uses ffmpeg; without ffmpeg, the image is
  read unchanged.

## Install

```
/plugin marketplace add Benjmhart/browser-steering
/plugin install browser-steering@browser-steering
```

It is for [Claude in Chrome](https://code.claude.com/docs/en/chrome) and also helps with Playwright. Two companion
plugins are recommended:
- [point-here](https://github.com/Benjmhart/point-here), for pointing at things on a page.
- [agent-decide](https://github.com/Benjmhart/agent-decide), for tabs per task, checking the right browser, and links
  on errands and decisions.

## Test

`python3 test_hooks.py` runs both hooks the way Claude Code runs them. `python3 bench/measure.py [URL...]` measures
any pages you like. Both use the standard library only, and the benchmark needs a Chromium.

## Licence

MIT

## More tools

- [herdr-queues](https://github.com/Benjmhart/herdr-queues): the sidebar and popup that sort every agent into what needs you now
- [herdr-inandout](https://github.com/Benjmhart/herdr-inandout): back and forward through the herdr workspaces you visited, like a browser
- [herdr-machine-icons](https://github.com/Benjmhart/herdr-machine-icons): one icon per pane for the machine it runs on
- [agent-upgrade](https://github.com/Benjmhart/agent-upgrade): restarts your Claude Code agents onto a new version without losing work
- [agent-refresh](https://github.com/Benjmhart/agent-refresh): an agent low on context saves its handoff, gets a fresh context, and carries on
- [agent-decide](https://github.com/Benjmhart/agent-decide): every question your agents are waiting on, on every machine, answered from one screen
- [agent-next](https://github.com/Benjmhart/agent-next): what every agent means to do next, on one screen: start a job, message it or ask it
- [point-here](https://github.com/Benjmhart/point-here): Claude points at what you need to read or click on a web page
