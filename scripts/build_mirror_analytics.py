#!/usr/bin/env python3
"""Final HTML pass: opt-out-aware Umami analytics, no URL parameters or form values."""
from pathlib import Path
from html.parser import HTMLParser
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
SOURCE = ROOT / 'branding' / 'mirror-theme' / 'analytics.js'
ASSET = SITE / 'assets' / 'mirror-analytics.js'
START = '<!-- MIRROR_ANALYTICS_BEGIN -->'
END = '<!-- MIRROR_ANALYTICS_END -->'
BLOCK = re.compile(r'\n?' + re.escape(START) + r'.*?' + re.escape(END) + r'\n?', re.S)

class Head(HTMLParser):
    def __init__(self, text):
        super().__init__(); self.redirect = False; self.referrer = []; self.trackers = []; self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            if a.get('http-equiv', '').lower() == 'refresh': self.redirect = True
            if a.get('name', '').lower() == 'referrer': self.referrer.append(a.get('content', ''))
        if tag == 'script' and ('umami.is/script.js' in a.get('src','') or 'mirror-analytics.js' in a.get('src','')):
            self.trackers.append(a.get('src',''))

def block_for(page, clean):
    prefix = '../' * len(page.parent.relative_to(SITE).parts)
    # Avoid transmitting admission-plan URLs through HTTP Referer headers, too.
    h = Head(clean)
    if h.referrer and h.referrer != ['no-referrer']:
        raise ValueError('Existing referrer policy needs review: ' + str(page))
    meta = '' if h.referrer else '<meta name="referrer" content="no-referrer">\n'
    return '\n' + START + '\n' + meta + f'<script defer src="{prefix}assets/mirror-analytics.js"></script>\n' + END + '\n'

def verify():
    if not ASSET.is_file() or ASSET.read_bytes() != SOURCE.read_bytes(): raise ValueError('Missing or stale analytics JS')
    count = 0
    for page in sorted(SITE.rglob('index.html')):
        s = page.read_text(encoding='utf-8'); h = Head(s)
        if h.redirect:
            if h.trackers or START in s: raise ValueError('Analytics on redirect: ' + str(page))
            continue
        prefix = '../' * len(page.parent.relative_to(SITE).parts)
        if h.trackers != [prefix + 'assets/mirror-analytics.js'] or h.referrer != ['no-referrer'] or s.count(START) != 1 or s.count(END) != 1:
            raise ValueError('Analytics or privacy settings missing/duplicated: ' + str(page))
        count += 1
    if not count: raise ValueError('No HTML pages')
    print(f'OK: Umami analytics on {count} non-redirect HTML pages; privacy guard and one tracker per page')

def main():
    plans = []
    for page in sorted(SITE.rglob('index.html')):
        original = page.read_text(encoding='utf-8'); clean = BLOCK.sub('', original); h = Head(clean)
        if h.redirect:
            if h.trackers: raise ValueError('Unexpected tracker on redirect: ' + str(page))
            plans.append((page,clean)); continue
        if h.trackers: raise ValueError('Unexpected analytics script: ' + str(page))
        out,n = re.subn(r'</head\s*>',lambda m:block_for(page,clean)+m.group(0),clean,count=1,flags=re.I)
        if n != 1: raise ValueError('Missing head: ' + str(page))
        plans.append((page,out))
    if not plans: raise ValueError('No site HTML found')
    ASSET.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(SOURCE,ASSET)
    for page,out in plans:
        if page.read_text(encoding='utf-8') != out: page.write_text(out,encoding='utf-8')
    verify()

if __name__ == '__main__': main()
