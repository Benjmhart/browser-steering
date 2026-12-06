#!/usr/bin/env python3
"""python3 bench/measure.py [URL...]: what each way of looking at a page costs an agent, in tokens, on real pages.

For each page, in a headless Chromium (standard library only; CHROME=path to pick one):
  screenshot at 1920x1080 and at 1024x768 (an image costs about w*h/750 tokens once its long edge is scaled to 1568 px
  or less; it stays in context for the rest of the session)
  the page's whole text, as get_page_text returns it by default (up to 50,000 characters), and capped at 6,000
  every element vs only the interactive ones (links, buttons, fields), as an outline like read_page's
  one question answered in the page by script, returning just the value (here: the text and href of the first link
  whose text contains a word you'd look for)
Text tokens are estimated at 4 characters a token. Prints a Markdown table.
"""
import base64, json, os, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.request

PAGES = sys.argv[1:] or ["https://en.wikipedia.org/wiki/Web_browser", "https://github.com/anthropics/claude-code",
                         "https://news.ycombinator.com/"]
WANT = {"wikipedia": "history", "github": "issues", "ycombinator": "login"}


class Tab:
    """A minimal DevTools websocket client: masked text frames out, whole frames in."""
    def __init__(self, url):
        host, path = url[5:].split("/", 1)
        h, p = host.split(":")
        self.s = socket.create_connection((h, int(p)), 30)
        self.s.sendall(f"GET /{path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n"
                       .encode())
        self.f, self.n = self.s.makefile("rb"), 0
        while self.f.readline() not in (b"\r\n", b""):
            pass

    def __call__(self, method, **params):
        self.n += 1
        msg = json.dumps({"id": self.n, "method": method, "params": params}).encode()
        n = len(msg)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + struct.pack(">H", n) if n < 65536
                                else bytes([0xff]) + struct.pack(">Q", n))
        mask = os.urandom(4)
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(msg)))
        buf = b""
        while True:
            h = self.f.read(2)
            n = h[1] & 0x7f
            n = struct.unpack(">H" if n == 126 else ">Q", self.f.read(2 if n == 126 else 8))[0] if n >= 126 else n
            buf += self.f.read(n)
            if not h[0] & 0x80:   # more fragments follow
                continue
            m, buf = json.loads(buf), b""
            if m.get("id") == self.n:
                return m.get("result", {})

    def js(self, expr):
        return self("Runtime.evaluate", expression=expr, returnByValue=True)["result"].get("value")


def img_tokens(w, h):
    k = min(1, 1568 / max(w, h))
    return round(w * k * h * k / 750)


OUTLINE = """(() => { const I = 'a,button,input,select,textarea,summary,[role=button],[role=link],[role=tab],[role=menuitem]';
  const all = [...document.querySelectorAll(%s)];
  return all.map(e => (e.getAttribute('role') || e.tagName.toLowerCase()) + ' "' + ((e.innerText || e.value ||
    e.getAttribute('aria-label') || e.placeholder || '').trim().replace(/\\s+/g, ' ').slice(0, 80)) + '"').join('\\n'); })()"""


def main():
    chrome = os.environ.get("CHROME") or next(filter(None, map(shutil.which, ("chromium", "google-chrome-stable",
                                                                                "google-chrome", "chrome"))), None)
    if not chrome:
        sys.exit("no Chromium found: set CHROME")
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0)); port = so.getsockname()[1]
    ch = subprocess.Popen([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", f"--remote-debugging-port={port}",
                           f"--user-data-dir={tempfile.mkdtemp()}", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                ws = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list").read())[0]["webSocketDebuggerUrl"]
                break
            except (OSError, IndexError, ValueError):
                time.sleep(0.2)
        t = Tab(ws)
        print("| page | screenshot 1920×1080 | screenshot 1024×768 | whole text | text, capped 6k chars | "
              "every element | interactive only | one answer by script |")
        print("|---|---|---|---|---|---|---|---|")
        for url in PAGES:
            shots = []
            for w, h in ((1920, 1080), (1024, 768)):
                t("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
                t("Page.navigate", url=url)
                for _ in range(60):
                    time.sleep(0.5)
                    if t.js("document.readyState") == "complete":
                        break
                time.sleep(1)
                shots.append(img_tokens(w, h))
            text = t.js("document.body.innerText") or ""
            every = t.js(OUTLINE % "'*'") or ""
            inter = t.js(OUTLINE % "I") or ""
            word = next((v for k, v in WANT.items() if k in url), "a")
            ans = json.dumps(t.js(f"""(() => {{ const a = [...document.querySelectorAll('a')].find(a =>
                a.innerText.toLowerCase().includes({json.dumps(word)})); return a && [a.innerText.trim(), a.href]; }})()"""))
            tok = lambda s, cap=50000: round(min(len(s), cap) / 4)
            name = url.split("//")[1].rstrip("/")
            print(f"| {name} | {shots[0]:,} | {shots[1]:,} | {tok(text):,} | {tok(text, 6000):,} | {tok(every):,} | "
                  f"{tok(inter):,} | {tok(ans)} |")
    finally:
        ch.kill()


if __name__ == "__main__":
    main()
