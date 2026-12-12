---
name: browser-steering
description: How to drive a web browser quickly, accurately and cheaply in tokens - Claude in Chrome, Playwright, or the DevTools protocol. Load it before any browser work (navigating, reading a page, clicking, filling forms, checking a result, taking a screenshot) and before handing a person a page: you do the work, they only sign in and approve.
---

# Browser steering

Every observation you make of a page stays in your context for the rest of the session. Measured on real pages
(see the plugin's README): a script that returns the one value you need costs **~20 tokens**; a screenshot
**1,000-1,800**; the page's whole text up to **5,000**; every element up to **12,500**. So: ask the page a question,
don't look at all of it.

## 1. Before the first click

- **The right browser and profile.** Their logins live there. If agent-decide's `tabs` is installed, `tabs check`
  first; otherwise ask once which browser, and don't guess from the window title.
- **Your own tab.** Open a new one (if agent-decide's `tabs` is installed, `tabs use --task T --for PURPOSE URL`);
  never navigate a tab the person has open. Close yours when the task is done.
- **Small window, once.** `resize_window` to 1024×768 before any screenshot: ~1,000 tokens a shot instead of ~1,800,
  and it fits a laptop screen when the person looks.

## 2. Look with text, cheapest first

1. **A script that returns just the answer** (`javascript_tool`, Playwright `evaluate`): "is the Save button
   enabled", "the value of the total", "the href of the Invoices link". Return a string, a number or a short array,
   never a DOM dump.
2. **`find "what you want"`**: a few matching elements with refs.
3. **`read_page` interactive only**, or with `ref_id` to read one region.
4. **`get_page_text`** when you must read prose; cap it (`max_chars`).
5. **A screenshot only to judge how something looks** (layout, a chart, a visual bug) - never to find a button or
   read text. For detail, crop to the region rather than zooming the whole page.

## 3. Act by reference, not by pixel

- Click and type by `ref` (from `find`/`read_page`), fill with `form_input`. Coordinates miss when the page shifts.
- **Batch what you can predict** (`browser_batch`: navigate, click by ref, type, read) instead of one round trip per
  step.
- **Wait for a condition, not a time**: a script that polls (`document.querySelector(...)`, the URL, a spinner gone)
  with a timeout, instead of sleep-and-screenshot.
- **Verify by reading**: after an action, check the URL, the field's value, the message text - by script. A
  screenshot to "see if it worked" costs 50× more and is easier to misread.

## 4. Long jobs go to a subagent

More than a few pages, or any loop that takes screenshots: hand it to a subagent with a precise brief, and get back
only the result. Its screenshots and dumps die with it instead of filling your context.

## 5. You steer; the person signs in and approves

Do the whole job in the browser yourself: navigate, read, fill, create, copy the value you need. Hand the person only
what you can't or mustn't do: a sign-in or 2FA, a CAPTCHA, a payment, an approval or a final click that is theirs
(send, publish, delete, accept terms), their own words or judgment. Then take the tab back and carry on.

- **Point, don't describe**: with the point-here plugin (if installed), a numbered box and an arrow on the button, the field, the
  code box (`pointHere([{text: "Sign in", label: "click here"}])`). One line in chat says what the numbers mean.
- **Hand over the tab, wait for the page**: if agent-decide's `tabs` is installed, `tabs look TAB "sign in as the
  work account"` (👉 and an errand), then `tabs wait TAB` in the background: it returns once the page leaves the
  sign-in, 2FA or challenge page (or `--until 'JS'` holds), and closes the errand itself. Otherwise ask in chat for
  the step, ask them to say when done, then check the page by script.
- **Later, not now?** If agent-decide is installed, leave the page as a link on an errand or decision
  (`errands add --link URL --browser NAME --point "TEXT|LABEL"`); otherwise give the link in chat.
- **Say when you're in their tab**: point-here's (if installed) `pointHere.busy("reading invoices")` banner,
  `pointHere.idle()` when done, so they don't close it under you.
- Never type passwords, payment details or 2FA codes for them; never click a confirmation that is theirs to give.

## Playwright and raw DevTools

The same order holds: `page.evaluate` returning one value; locators by role and text (`getByRole('button',
{name: 'Save'})`) rather than CSS paths or coordinates; `waitFor` a condition; screenshots of one element
(`locator.screenshot()`), not the page. Print only the fields you need from a script's output.
