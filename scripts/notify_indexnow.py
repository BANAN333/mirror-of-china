#!/usr/bin/env python3
"""Notify IndexNow about changed sitemap pages after a successful deploy."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
BASE = 'https://banan333.github.io/mirror-of-china/'
HOST = 'banan333.github.io'
KEY_FILE = SITE / 'b23a6bcd2f5b4041b58dec402230991a.txt'
NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'

def old_file(revision, path):
    p = subprocess.run(['git', 'show', revision + ':' + path], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.stdout if p.returncode == 0 else None

def urls(data):
    return {u.text.strip() for u in ET.fromstring(data).iter(NS+'loc')
            if u.text and u.text.strip().startswith(BASE)}

def local_file(url):
    path = unquote(urlsplit(url).path[len(urlsplit(BASE).path):])
    if path.startswith('/') or '..' in Path(path).parts:
        raise ValueError('Unexpected URL: ' + url)
    if not path or path.endswith('/'):
        path += 'index.html'
    return 'site/' + path

def changed_urls(before):
    subprocess.run(['git','rev-parse','--verify',before+'^{commit}'],cwd=ROOT,
                   check=True,stdout=subprocess.DEVNULL)
    current = urls((SITE/'sitemap.xml').read_bytes())
    previous_data = old_file(before, 'site/sitemap.xml')
    previous = urls(previous_data) if previous_data else set()
    changed = set()
    for url in current:
        path = local_file(url)
        if not (ROOT/path).is_file():
            raise ValueError('Missing sitemap target: '+path)
        if url not in previous or (ROOT/path).read_bytes() != old_file(before,path):
            changed.add(url)
    for url in previous-current:
        if not (ROOT/local_file(url)).is_file():
            changed.add(url)
    return sorted(changed)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before',required=True)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if not re.fullmatch(r'[0-9a-f]{40}',args.before) or args.before=='0'*40:
        raise SystemExit('No valid previous commit; notification skipped.')
    pending=changed_urls(args.before)
    print(f'IndexNow: {len(pending)} changed/new/deleted URLs')
    if args.dry_run:
        for url in pending: print(url)
        return
    if not pending:
        return
    key=KEY_FILE.read_text(encoding='utf-8').strip()
    if not re.fullmatch(r'[A-Za-z0-9-]{8,128}',key) or KEY_FILE.stem!=key:
        raise ValueError('Invalid IndexNow key file')
    key_location=BASE+KEY_FILE.name
    with urlopen(Request(key_location,headers={'User-Agent':'MirrorOfChina-IndexNow/1.0'}),timeout=20) as response:
        if response.read().decode('utf-8').strip()!=key:
            raise ValueError('Published IndexNow key does not match')
    for i in range(0,len(pending),10000):
        body=json.dumps({'host':HOST,'key':key,'keyLocation':key_location,
                         'urlList':pending[i:i+10000]}).encode('utf-8')
        request=Request('https://api.indexnow.org/indexnow',data=body,
                        headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
        with urlopen(request,timeout=30) as response:
            print('IndexNow HTTP:',response.status)
            if response.status not in (200,202):
                raise RuntimeError('Unexpected IndexNow response')

if __name__=='__main__':
    main()
