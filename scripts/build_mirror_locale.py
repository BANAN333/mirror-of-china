#!/usr/bin/env python3
"""Final locale routing pass. No data changes, no network."""
from pathlib import Path
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote, urlunsplit
import re, posixpath, json
import build_mirror_sections as layout

ROOT=Path(__file__).resolve().parent.parent
SITE=ROOT/'site'
BASE=layout.BASE
MARK='<!-- MIRROR_LOCALE_V1 -->'
FILES=[('faq-ru.json','Русский JSON','俄文 JSON'),('faq-zh.json','Китайский JSON','中文 JSON'),('faq-pairs.json','Парные записи RU/ZH','中俄配对问答 JSON'),('faq-bilingual.jsonl','JSONL для поиска и RAG','用于检索与 RAG 的 JSONL'),('faq-ru.csv','Русский CSV','俄文 CSV'),('faq-zh.csv','Китайский CSV','中文 CSV'),('README.md','Описание формата','数据格式与说明')]

def local_path(page, href):
    u=urlsplit(unescape(href)); p=u.path
    if u.scheme or u.netloc:
        if not unescape(href).startswith(BASE): return None
        p=p[len(urlsplit(BASE).path):]; target=p
    elif p.startswith('/mirror-of-china/'):
        target=p[len('/mirror-of-china/'):]
    elif p.startswith('/'):
        target=p.lstrip('/')
    elif p:
        target=posixpath.normpath(posixpath.join(page.parent.relative_to(SITE).as_posix(),unquote(p)))
    else: return None
    if target in ('','.'):target='index.html'
    if target.startswith('../'):return None
    if (SITE/target).is_dir() or target.endswith('/'):
        target=target.rstrip('/')+'/index.html'
    return target,u

def rel(page,target,u=None):
    path=posixpath.relpath(target,page.parent.relative_to(SITE).as_posix())
    return path+('?' + u.query if u and u.query else '')+('#'+u.fragment if u and u.fragment else '')

def anchors(s,fn):
    parts=re.split(r'(<(?:script|style)\b[^>]*>.*?</(?:script|style)\s*>)',s,flags=re.S|re.I)
    return ''.join(p if i%2 else re.sub(r'(<a\b[^>]*>)(.*?)(</a\s*>)',fn,p,flags=re.S|re.I) for i,p in enumerate(parts))

def attrs(tag):
    class Parser(HTMLParser):
        a={}
        def handle_starttag(self,t,attrs):self.a=dict(attrs)
    p=Parser();p.feed(tag);return p.a

def is_switch(a,label):
    return a.get('lang','').lower() in ('ru','zh','zh-cn') or bool(set(a.get('class','').split())&{'mc-lang','v5-switch'}) or label.strip() in ('中文','中文版','RU','Русский','Русская версия','Русская версия →','中文知识库 →')

def set_href(tag,value):
    return re.sub(r'\bhref\s*=\s*(["\'])(.*?)\1',lambda m:'href='+m[1]+escape(value,quote=True)+m[1],tag,count=1,flags=re.S|re.I)

def make_data_pages():
    for lang in ('ru','zh'):
        p=SITE/lang/'open-data'/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.touch(exist_ok=True)
    for lang in ('ru','zh'):
        zh=lang=='zh';page=SITE/lang/'open-data'/'index.html';t=layout.T[lang]
        items=json.loads((ROOT/'data'/lang/'faq.json').read_text(encoding='utf-8-sig'))['items'];count=sum(x['status']=='verified' for x in items)
        title='开放数据' if zh else 'Открытые данные';desc='俄罗斯交通大学双语知识库：可下载的原始问答与数据格式。' if zh else 'Двуязычная база знаний о РУТ (МИИТ): исходные записи и форматы для скачивания.'
        rows=[]
        for file,ru,cn in FILES:
            if (SITE/'open-data'/file).is_file():rows.append(f'<li><a href="../../open-data/{file}">{cn if zh else ru} ↗</a></li>')
        if not rows:raise ValueError('No open data files')
        canonical=BASE+lang+'/open-data/'
        page.write_text(f'''<!doctype html><html lang="{'zh-CN' if zh else 'ru'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | {t['brand']}</title><meta name="description" content="{desc}"><link rel="canonical" href="{canonical}"><link rel="alternate" hreflang="ru" href="{BASE}ru/open-data/"><link rel="alternate" hreflang="zh-CN" href="{BASE}zh/open-data/"></head><body>{layout.MARK}{layout.header(page,lang,'data')}<main class="mirror-data-content"><div class="rg-eyebrow">{t['brand']} · OPEN DATA</div><h1>{title}</h1><p>{desc}</p><p><strong>{count} {'组中俄双语问答' if zh else 'пар вопросов RU/ZH'}</strong></p><ul>{''.join(rows)}</ul><p>{t['notice']}</p><p><a href="../resources/index.html">{t['resources']} →</a></p></main>{layout.footer(page,lang)}</body></html>''',encoding='utf-8')
        page.write_text(layout.add_head(page.read_text(encoding='utf-8'),page),encoding='utf-8')

def rewrite(page,s):
    name=page.relative_to(SITE).as_posix();lang=layout.lang_of(page)
    def change(m):
        tag,body,end=m.groups();a=attrs(tag);h=a.get('href','');result=local_path(page,h)
        if result is None:return m[0]
        target,u=result;label=unescape(re.sub('<[^>]+>','',body)).strip();switch=is_switch(a,label)
        new=target
        if switch:
            # Shared bilingual legacy data landing has two localized counterparts.
            if name=='open-data/index.html':
                dest='zh' if a.get('lang','').startswith('zh') or label in ('中文','中文版') else 'ru'
                new=f'{dest}/open-data/index.html'
        elif target=='open-data/index.html':new=f'{lang}/open-data/index.html'
        elif target=='resources/index.html':new=f'{lang}/resources/index.html'
        elif target=='index.html' and name!='index.html':new=f'{lang}/index.html'
        elif target.startswith(('ru/','zh/')) and target.endswith('.html') and target[:2]!=lang:
            counterpart=lang+target[2:]
            if name!='index.html' and (SITE/counterpart).is_file():new=counterpart
        if new!=target or (h.startswith(BASE) or h.startswith('/mirror-of-china/')) and (SITE/new).is_file():
            tag=set_href(tag,rel(page,new,u))
        return tag+body+end
    s=anchors(s,change)
    # Preserve section and FAQ anchor when switching the language of the home/FAQ page.
    # Does not modify assistant/checklist language links (they carry plan state).
    if name in ('index.html','ru/index.html','zh/index.html'):
        s=re.sub(re.escape(MARK)+r'<script>.*?</script>','',s,flags=re.S)
        js="""<script>(()=>{function sync(){const hash=location.hash;document.querySelectorAll('.langs a[lang]').forEach(a=>{const base=a.getAttribute('href').split('#')[0];a.setAttribute('href',base+(hash&&hash!=='#top'?hash:''));});}window.addEventListener('hashchange',sync);sync();})();</script>"""
        s=s.replace('</body>',MARK+js+'</body>',1)
    return s

def verify():
    for page in sorted(SITE.rglob('index.html')):
        s=page.read_text(encoding='utf-8');name=page.relative_to(SITE).as_posix();lang=layout.lang_of(page)
        if layout.is_redirect(s):continue
        def check(m):
            a=attrs(m[1]);label=unescape(re.sub('<[^>]+>','',m[2])).strip();r=local_path(page,a.get('href',''))
            if r is None:return m[0]
            target,u=r
            if target in ('resources/index.html','open-data/index.html') and not is_switch(a,label):raise ValueError('Shared language-losing route: '+name+' -> '+target)
            if target.startswith(('ru/','zh/')) and target.endswith('.html') and not (SITE/target).is_file():raise ValueError('Missing localized page: '+name+' -> '+target)
            if name.startswith(('ru/','zh/')) and target.startswith(('ru/','zh/')) and target.endswith('.html') and target[:2]!=lang and not is_switch(a,label) and (SITE/(lang+target[2:])).is_file():raise ValueError('Cross-language normal link: '+name+' -> '+target)
            if name.startswith(('ru/','zh/')) and target.startswith(('ru/','zh/')) and is_switch(a,label) and a.get('lang') and (SITE/(target[:2]+name[2:])).is_file() and target!=target[:2]+name[2:]:
                raise ValueError('Language switch leaves section: '+name+' -> '+target)
            return m[0]
        anchors(s,check)
    for lang in ('ru','zh'):
        if not (SITE/lang/'open-data/index.html').is_file():raise ValueError('Missing localized open data: '+lang)
    print('OK: localized navigation, footer links and same-section language switches')

def main():
    make_data_pages()
    for page in sorted(SITE.rglob('index.html')):
        s=page.read_text(encoding='utf-8')
        if layout.is_redirect(s):continue
        page.write_text(rewrite(page,s),encoding='utf-8')
    verify()
if __name__=='__main__':main()
