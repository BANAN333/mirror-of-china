#!/usr/bin/env python3
"""Static, bilingual FAQ detail pages; preserves approved portal and source data."""
from pathlib import Path
import json, re
from html import escape
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import build_mirror_theme as theme
import build_mirror_sections as layout
import build_mirror_locale as locale
ROOT=Path(__file__).resolve().parent.parent
SITE=ROOT/'site'; BASE=theme.BASE
NS='http://www.sitemaps.org/schemas/sitemap/0.9'; XHTML='http://www.w3.org/1999/xhtml'
MARK='<!-- MIRROR_SEO_FAQ_V1 -->'
LANGS=('ru','zh')
def e(v):return escape(str(v),quote=True)
def items():
    db={l:theme.get_items(l) for l in LANGS}
    if {x['id'] for x in db['ru']}!={x['id'] for x in db['zh']}:raise ValueError('Unpaired verified FAQ')
    for xs in db.values():
        for x in xs:
            if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]*',x['id']) or x['id'].endswith('.'):
                raise ValueError('Unsafe FAQ ID: '+x['id'])
    return db

def path_for(lang,ident):return SITE/lang/'faq'/ident/'index.html'
def url_for(lang,ident):return BASE+lang+'/faq/'+ident+'/'
def hreflang(ident):return ''.join(f'<link rel="alternate" hreflang="{code}" href="{e(url_for(l,ident))}">' for l,code in [('ru','ru'),('zh','zh-CN')])
def summary(text,zh):
    s=' '.join(text.split());limit=95 if zh else 155
    if len(s)<=limit:return s
    return (s[:limit] if zh else (s[:limit].rsplit(' ',1)[0] or s[:limit])).rstrip(' ,.;:，。')+'…'
def render(lang,x,db):
    zh=lang=='zh';ident=x['id'];page=path_for(lang,ident);t=layout.T[lang];url=url_for(lang,ident)
    question=x['question'];answer=x['answer'];source=x['source'];date=x['last_verified'];topic=theme.topic(x)
    label=theme.TOPICS[topic][int(zh)];back='返回知识库' if zh else 'Вернуться к базе знаний';related='相关问答' if zh else 'Связанные вопросы';official='官方来源' if zh else 'Официальный источник';verified='核实日期' if zh else 'Дата проверки';brand='俄罗斯交通大学' if zh else 'РУТ (МИИТ)'
    candidates=[y for y in db[lang] if y['id']!=ident];candidates.sort(key=lambda y:(theme.topic(y)!=topic,y['id']))
    links=''.join(f'<li><a href="../{e(y["id"])}/index.html">{e(y["question"])}</a></li>' for y in candidates[:3])
    # The collection already has FAQPage markup. Keep detail pages as WebPage + Question, rather than repeat FAQPage.
    schema={'@context':'https://schema.org','@type':'WebPage','url':url,'name':question,'description':summary(answer,zh),'inLanguage':'zh-CN' if zh else 'ru','mainEntity':{'@type':'Question','name':question,'acceptedAnswer':{'@type':'Answer','text':answer}},'citation':source['url']}
    ld=json.dumps(schema,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    title=question+' | '+brand
    s=f'''<!doctype html><html lang="{'zh-CN' if zh else 'ru'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><title>{e(title)}</title><meta name="description" content="{e(summary(answer,zh))}"><link rel="canonical" href="{e(url)}">{hreflang(ident)}<script type="application/ld+json">{ld}</script></head><body>{MARK}{layout.MARK}{layout.header(page,lang,'faq')}<main class="rg-wrap"><article class="rg-sheet"><div class="rg-eyebrow">{e(t['brand'])} · {e(label)}</div><p><a href="../../index.html#faq-{e(ident)}">← {back}</a></p><h1>{e(question)}</h1><p class="rg-lead" style="white-space:pre-line">{e(answer)}</p><p><strong>{official}:</strong> <a href="{e(source['url'])}" target="_blank" rel="noopener noreferrer">{e(source['title'])} ↗</a></p><p>{verified}: <time datetime="{e(date)}">{e(date)}</time></p><p class="rg-notice">{e(t['notice'])}</p><h2>{related}</h2><ul>{links}</ul></article></main>{layout.footer(page,lang)}</body></html>'''
    return locale.rewrite(page,layout.add_head(s,page))
def update_overview(lang,xs):
    page=SITE/lang/'index.html';s=page.read_text(encoding='utf-8')
    s=re.sub(r'<a\b[^>]*data-mirror-seo="faq"[^>]*>.*?</a>','',s,flags=re.S)
    label='查看独立问答页面' if lang=='zh' else 'Открыть отдельную страницу'
    for x in xs:
        ident=x['id'];anchor='#faq-'+ident
        pat=r'(<a\b[^>]*href=["\']'+re.escape(anchor)+r'["\'][^>]*>.*?</a>)'
        link=f'<a data-mirror-seo="faq" href="faq/{e(ident)}/index.html">{label}</a>'
        s,n=re.subn(pat,lambda m:m.group(0)+link,s,count=1,flags=re.S)
        if n!=1:raise ValueError('Missing FAQ permalink: '+lang+' '+ident)
    page.write_text(s,encoding='utf-8')
def sitemap(db):
    file=SITE/'sitemap.xml';tree=ET.parse(file);root=tree.getroot()
    if root.tag!='{'+NS+'}urlset':raise ValueError('Unexpected sitemap format')
    ET.register_namespace('',NS);ET.register_namespace('xhtml',XHTML)
    entries={}
    for el in list(root):
        loc=el.findtext('{'+NS+'}loc')
        if loc and any(loc.startswith(BASE+l+'/faq/') for l in LANGS):root.remove(el)
        elif loc:
            if loc in entries:root.remove(el)
            else:entries[loc]=el
    def add(url,alternates):
        el=entries.get(url)
        if el is None:
            el=ET.SubElement(root,'{'+NS+'}url');ET.SubElement(el,'{'+NS+'}loc').text=url;entries[url]=el
        for child in list(el):
            if child.tag=='{'+XHTML+'}link' and child.get('rel')=='alternate':el.remove(child)
        for code,href in alternates:ET.SubElement(el,'{'+XHTML+'}link',{'rel':'alternate','hreflang':code,'href':href})
    data_alt=[('ru',BASE+'ru/open-data/'),('zh-CN',BASE+'zh/open-data/')]
    for l in LANGS:add(BASE+l+'/open-data/',data_alt)
    for x in db['ru']:
        ident=x['id'];alts=[('ru',url_for('ru',ident)),('zh-CN',url_for('zh',ident))]
        for l in LANGS:add(url_for(l,ident),alts)
    ET.indent(tree,space='  ');tree.write(file,encoding='utf-8',xml_declaration=True)
    print(f'OK: sitemap contains {len(entries)} unique URLs')

class Page(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.canon=[];self.alts={};self.h1=0;self.schema=[];self.ld=False;self.lang=''
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='html':self.lang=a.get('lang')
        if tag=='a':self.links.append((a.get('href',''),a.get('lang',''),a.get('data-mirror-seo','')))
        if tag=='link' and a.get('rel')=='canonical':self.canon.append(a.get('href'))
        if tag=='link' and a.get('rel')=='alternate':self.alts[a.get('hreflang')]=a.get('href')
        if tag=='h1':self.h1+=1
        if tag=='script' and a.get('type')=='application/ld+json':self.ld=True
    def handle_data(self,data):
        if self.ld:self.schema.append(json.loads(data))
    def handle_endtag(self,tag):
        if tag=='script':self.ld=False

def verify():
    db=items();root=ET.parse(SITE/'sitemap.xml').getroot();urls=[el.findtext('{'+NS+'}loc') for el in root];urlset=set(urls)
    if len(urlset)!=len(urls):raise ValueError('Duplicate sitemap URL')
    for l in LANGS:
        overview=Page();overview.feed((SITE/l/'index.html').read_text(encoding='utf-8'))
        expected={f'faq/{x["id"]}/index.html' for x in db[l]}
        found=[h for h,_,m in overview.links if m=='faq']
        if set(found)!=expected or len(found)!=len(expected):raise ValueError('Missing/duplicate FAQ overview links: '+l)
        for x in db[l]:
            ident=x['id'];page=path_for(l,ident);s=page.read_text(encoding='utf-8');p=Page();p.feed(s);url=url_for(l,ident)
            if p.h1!=1 or p.canon!=[url] or p.lang!=('ru' if l=='ru' else 'zh-CN') or url not in urlset:raise ValueError('Invalid SEO metadata: '+str(page))
            if p.alts!={'ru':url_for('ru',ident),'zh-CN':url_for('zh',ident)}:raise ValueError('Wrong alternates: '+str(page))
            if e(x['question']) not in s or e(x['answer']) not in s or e(x['source']['url']) not in s or e(x['last_verified']) not in s:raise ValueError('FAQ content mismatch: '+str(page))
            if len(p.schema)!=1 or p.schema[0]['mainEntity']['acceptedAnswer']['text']!=x['answer']:raise ValueError('Invalid structured data: '+str(page))
            other='zh' if l=='ru' else 'ru';expected_lang='zh-CN' if other=='zh' else 'ru'
            switches=[(page.parent/unquote(urlsplit(h).path)).resolve() for h,code,_ in p.links if code==expected_lang]
            if path_for(other,ident).resolve() not in switches:raise ValueError('Language switch mismatch: '+str(page))
    print(f'OK: {sum(map(len,db.values()))} static FAQ pages; complete content, links, canonical, hreflang and sitemap')

def main():
    db=items();expected={path_for(l,x['id']) for l in LANGS for x in db[l]}
    for p in expected:p.parent.mkdir(parents=True,exist_ok=True);p.touch(exist_ok=True)
    for l in LANGS:
        for x in db[l]:path_for(l,x['id']).write_text(render(l,x,db),encoding='utf-8')
        update_overview(l,db[l])
        for p in (SITE/l/'faq').glob('*/index.html'):
            if p not in expected and MARK in p.read_text(encoding='utf-8'):p.unlink()
    sitemap(db);verify()
if __name__=='__main__':main()
