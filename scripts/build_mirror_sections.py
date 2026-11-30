#!/usr/bin/env python3
"""Final layout pass, after the portal theme and before favicon pass."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import posixpath, re, json, shutil
ROOT=Path(__file__).resolve().parent.parent
SITE=ROOT/'site'; THEME=ROOT/'branding/mirror-theme'; BASE='https://banan333.github.io/mirror-of-china/'
MARK='<!-- MIRROR_FULL_LAYOUT_V3 -->'
STYLE='<!-- MIRROR_FULL_STYLE_V3 -->'
START='<!-- MIRROR_FULL_HEADER_BEGIN -->'; END='<!-- MIRROR_FULL_HEADER_END -->'
FSTART='<!-- MIRROR_FULL_FOOTER_BEGIN -->'; FEND='<!-- MIRROR_FULL_FOOTER_END -->'
T={
'ru':dict(brand='Зеркало Поднебесной',home='Главная',faq='База знаний',wizard='Помощник поступления',admissions='Поступление',check='Мой план',life='Жизнь в РУТ',resources='Площадки',data='Открытые данные',official='Сайт РУТ',kicker='МОСКВА · РОССИЯ И КИТАЙ',wizard_h='Твой путь в РУТ',wizard_p='Выбери условия поступления и интересующую программу. Мы соберём персональный маршрут подготовки, чтобы тебе было проще начать.',check_h='Твой план подготовки',check_p='Следи за документами, экзаменами и подготовкой к приезду. Отмечай выполненные действия и возвращайся к своему плану.',private='Твои ответы остаются в браузере. Регистрация не нужна.',plan='01 / Выбор · 02 / Подготовка · 03 / Поступление',next='Следующий шаг',wizard_side='Составь маршрут, затем переходи к персональному плану.',check_side='Если ещё не выбрал программу, начни с помощника.',notice='Независимый студенческий проект. Актуальные условия уточняйте в РУТ.'),
'zh':dict(brand='天朝之镜',home='首页',faq='知识库',wizard='申请助手',admissions='入学申请',check='行动计划',life='校园生活',resources='项目平台',data='开放数据',official='大学官网',kicker='莫斯科 · 俄罗斯与中国',wizard_h='你的俄交大申请之路',wizard_p='选择申请条件和感兴趣的专业，获取适合自己的申请准备路线。',check_h='你的申请准备计划',check_p='跟进材料、考试和赴俄准备，标记已完成的任务，随时继续。',private='回答仅保存在浏览器中，无需注册。',plan='01 / 选择 · 02 / 准备 · 03 / 申请',next='下一步',wizard_side='生成申请路线后，前往个人行动计划。',check_side='尚未选择专业？请先使用申请助手。',notice='独立学生项目，并非大学官方网站。请向学校核实最新要求。')}

def e(s):return escape(str(s),quote=True)
def rel(page,target):return posixpath.relpath(target, page.parent.relative_to(SITE).as_posix())
def lang_of(page):return 'zh' if page.relative_to(SITE).parts[0]=='zh' else 'ru'
def routes(lang):return {'home':f'{lang}/index.html','admissions':f'{lang}/index.html#start','faq':f'{lang}/index.html#knowledge','wizard':f'{lang}/guides/index.html','check':f'{lang}/checklist/index.html','life':f'{lang}/index.html#life','resources':f'{lang}/resources/index.html','data':'open-data/index.html'}
def href(page,target):
    u=urlsplit(target);return rel(page,u.path)+('?' + u.query if u.query else '')+('#'+u.fragment if u.fragment else '')
def section(page):
    p=page.relative_to(SITE).as_posix()
    if p=='open-data/index.html':return 'data'
    if p.endswith('/guides/index.html'):return 'wizard'
    if p.endswith('/checklist/index.html'):return 'check'
    if p.endswith('/resources/index.html'):return 'resources'
    return 'faq'
def header(page,lang,kind):
    t=T[lang]; r=routes(lang); other='zh' if lang=='ru' else 'ru'; p=page.relative_to(SITE).as_posix()
    translated=other+p[2:] if p.startswith(('ru/','zh/')) else routes(other)['home']
    if not (SITE/translated).is_file():translated=routes(other)['home']
    def a(k):return f'<a href="{e(href(page,r[k]))}"'+(' aria-current="page"' if k==('admissions' if kind in ('wizard','check') else kind) else '')+f'>{t[k]}</a>'
    ru=translated if lang=='zh' else p; zh=translated if lang=='ru' else p
    return START+f'''<header class="mc-site-nav" data-mirror-layout="full"><div class="mirror-nav-wrap"><a class="mirror-brand" href="{e(href(page,r['home']))}"><span class="mirror-seal">中</span><span><b>{t['brand']}</b><small>MIRROR OF CHINA</small></span></a><nav class="mc-links mirror-navlinks" aria-label="{'网站导航' if lang=='zh' else 'Навигация'}">{''.join(a(k) for k in ('admissions','life','faq','resources'))}</nav><div class="mirror-langs"><a class="{'mc-lang' if lang=='zh' else 'active'}" href="{e(href(page,ru))}" lang="ru">RU</a><a class="{'mc-lang' if lang=='ru' else 'active'}" href="{e(href(page,zh))}" lang="zh-CN">中文</a></div></div></header>'''+END

def footer(page,lang):
    t=T[lang];return FSTART+f'<footer class="mirror-footer"><div><strong>{t["brand"]} · Mirror of China</strong><p>{t["notice"]}</p></div><a href="{e(href(page,routes(lang)["data"]))}">{t["data"]}</a><a href="https://rut-miit.ru/" target="_blank" rel="noopener noreferrer">{t["official"]} ↗</a></footer>'+FEND

def hero(page,lang,kind):
    t=T[lang];r=routes(lang); other='check' if kind=='wizard' else 'wizard'; h=t[kind+'_h'];p=t[kind+'_p'];
    return f'''<section class="v5-hero mirror-editorial-hero"><div class="mirror-editorial-copy"><div class="v5-kicker">{t['kicker']} / {t[kind]}</div><h1>{h}</h1><p>{p}</p><div class="v5-micro">{t['private']}</div></div><aside class="mirror-editorial-aside"><span class="mirror-kicker">{t['next']}</span><strong>{t[other]}</strong><p>{t[kind+'_side']}</p><a data-mirror-route="{other}" href="{e(href(page,r[other]))}">{t[other]} →</a><small>{t['plan']}</small></aside></section>'''

def strip_block(s,a,b):return re.sub(re.escape(a)+r'.*?'+re.escape(b),'',s,flags=re.S)
def patch_anchors(s,page):
    # Only actual anchor tags, never canonical/hreflang, schema, JSON or JS.
    def change(m):
        tag=m.group(0)
        def url(n):
            q,v=n.groups();u=urlsplit(v)
            if v.startswith(BASE):target=v[len(BASE):]
            elif u.path.startswith('/mirror-of-china/') and not u.netloc:target=v[len('/mirror-of-china/'):]
            else:return n.group(0)
            u=urlsplit(target);p=u.path
            if not p or p.endswith('/'):p+='index.html'
            elif (SITE/p).is_dir():p+='/index.html'
            if not (SITE/p).is_file():return n.group(0)
            return 'href='+q+e(href(page,p+('?' + u.query if u.query else '')+('#'+u.fragment if u.fragment else '')))+q
        return re.sub(r'\bhref=(["\'])(.*?)\1',url,tag,flags=re.S|re.I)
    # Skip script blocks to avoid touching JS strings.
    parts=re.split(r'(<script\b[^>]*>.*?</script\s*>)',s,flags=re.S|re.I)
    return ''.join(part if i%2 else re.sub(r'<a\b[^>]*>',change,part,flags=re.I) for i,part in enumerate(parts))

def is_redirect(s):return bool(re.search(r'<meta\b[^>]*http-equiv=["\']refresh',s,re.I))
def add_head(s,page):
    s=re.sub(re.escape(STYLE)+r'\s*<link\b[^>]*>','',s,flags=re.S)
    css=f'{STYLE}<link rel="stylesheet" href="{e(rel(page,"assets/mirror-full.css"))}">'
    return re.sub(r'</head\s*>',lambda m:css+m.group(0),s,count=1,flags=re.I)

def main():
    assets=SITE/'assets';assets.mkdir(exist_ok=True);shutil.copyfile(THEME/'full.css',assets/'mirror-full.css')
    pages=sorted(SITE.rglob('index.html')); count=0
    for page in pages:
        p=page.relative_to(SITE).as_posix();s=page.read_text(encoding='utf-8');
        if is_redirect(s):continue
        if p in ('index.html','ru/index.html','zh/index.html'):
            page.write_text(patch_anchors(s,page),encoding='utf-8');continue
        lang=lang_of(page);t=T[lang];kind=section(page)
        s=strip_block(s,START,END);s=strip_block(s,FSTART,FEND);s=s.replace(MARK,'')
        s=strip_block(s,'<!-- MIRROR_UNIFIED_NAV_BEGIN -->','<!-- MIRROR_UNIFIED_NAV_END -->')
        s=re.sub(r'<(?:nav|header)\b[^>]*class=["\'](?:v5-nav|mc-site-nav)["\'][^>]*>.*?</(?:nav|header)>','',s,flags=re.S|re.I)
        # No old topbar in standalone FAQ detail pages.
        s=re.sub(r'<header\b[^>]*class=["\']topbar["\'][^>]*>.*?</header>','',s,flags=re.S|re.I)
        body=re.search(r'<body\b[^>]*>',s,re.I)
        if not body:raise ValueError('Missing body: '+p)
        s=s[:body.end()]+MARK+header(page,lang,kind)+s[body.end():]
        if kind in ('wizard','check'):
            if 'id="v5-root"' not in s or 'id="v5-application"' not in s:raise ValueError('Missing application mount: '+p)
            if kind=='wizard' and 'id="v5-catalog"' not in s:raise ValueError('Missing catalogue: '+p)
            s,n=re.subn(r'<section class="v5-hero(?: mirror-editorial-hero)?">.*?</section>',lambda m:hero(page,lang,kind),s,count=1,flags=re.S)
            if n!=1:raise ValueError('Missing wizard hero: '+p)
            s=re.sub(r'<title>.*?</title>',lambda m:f'<title>{e(t[kind+"_h"])} | {e(t["brand"])}</title>',s,count=1,flags=re.S)
        if p=='open-data/index.html' and '<main class="mirror-data-content">' not in s:
            start=s.index(END)+len(END);end=s.lower().rindex('</body>')
            s=s[:start]+'<main class="mirror-data-content">'+s[start:end]+'</main>'+s[end:]
        # Preserve existing article content, sources, ids, forms and scripts.
        s=re.sub(r'</body\s*>',lambda m:footer(page,lang)+m.group(0),s,count=1,flags=re.I)
        s=s.replace('>Все 24 FAQ<','>Все вопросы<').replace('>24 FAQ<','>База знаний<')
        # Keep the extra hero link synchronized with the state-aware navigation link.
        script_marker='<!-- MIRROR_FULL_ROUTE_SYNC -->'
        s=re.sub(re.escape(script_marker)+r'<script>.*?</script>','',s,flags=re.S)
        # Plan links are synchronized by admissions_v5.js, not by top navigation.
        s=patch_anchors(add_head(s,page),page)
        page.write_text(s,encoding='utf-8');count+=1
    verify();print(f'OK: full redesigned layout applied to {count} secondary pages; original application logic retained')

class Inspector(HTMLParser):
    def __init__(self):super().__init__();self.anchors=[];self.ids=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if tag=='a' and a.get('href'):self.anchors.append(a['href'])

def verify_navigation():
    expected = {'ru':['Поступление','Жизнь в РУТ','База знаний','Площадки'],
                'zh':['入学申请','校园生活','知识库','项目平台']}
    class Menu(HTMLParser):
        def __init__(self):
            super().__init__(); self.inside=False; self.link=False; self.labels=[]; self.hrefs=[]
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs); classes=attrs.get('class','').split()
            if tag=='nav' and ('navlinks' in classes or 'mirror-navlinks' in classes):
                self.inside=True
            if self.inside and tag=='a':
                self.link=True; self.labels.append(''); self.hrefs.append(attrs.get('href',''))
        def handle_data(self,data):
            if self.link: self.labels[-1]+=data
        def handle_endtag(self,tag):
            if tag=='a': self.link=False
            if tag=='nav' and self.inside: self.inside=False
    for page in sorted(SITE.rglob('index.html')):
        text=page.read_text(encoding='utf-8')
        if is_redirect(text): continue
        menu=Menu(); menu.feed(text)
        lang=lang_of(page)
        if [label.strip() for label in menu.labels]!=expected[lang]:
            raise ValueError('Navigation labels/order mismatch: '+str(page))
        for i, link in enumerate(menu.hrefs):
            u=urlsplit(link)
            if u.scheme or u.netloc: raise ValueError('External navigation: '+str(page))
            target=page.parent/unquote(u.path) if u.path else page
            if target.is_dir(): target=target/'index.html'
            if not target.is_file(): raise ValueError('Broken menu link: '+str(page)+' '+link)
            if i<3:
                fragment=('start','life','knowledge')[i]
                if u.fragment!=fragment: raise ValueError('Wrong menu anchor: '+str(page)+' '+link)
                target_text=target.read_text(encoding='utf-8')
                if not re.search(r'\bid=["\']'+fragment+r'["\']',target_text):
                    raise ValueError('Missing menu anchor: '+str(target)+' #'+fragment)
            elif target.resolve()!=(SITE/lang/'resources/index.html').resolve():
                raise ValueError('Wrong platforms route: '+str(page))
    print('OK: same four navigation links, order and targets on all RU/ZH pages')

def verify():
    verify_navigation()
    for page in sorted(SITE.rglob('index.html')):
        p=page.relative_to(SITE).as_posix();s=page.read_text(encoding='utf-8')
        if is_redirect(s) or p in ('index.html','ru/index.html','zh/index.html'):continue
        if s.count(MARK)!=1 or s.count('class="mc-site-nav" data-mirror-layout="full"')!=1 or s.count(STYLE)!=1 or s.count(FSTART)!=1:raise ValueError('Full layout missing/duplicated: '+p)
        if re.search(r'<(?:nav|header)\b[^>]*class=["\']v5-nav["\']',s):raise ValueError('Legacy navigation: '+p)
        a=Inspector();a.feed(s)
        for link in a.anchors:
            u=urlsplit(link)
            if link.startswith(BASE):raise ValueError('Internal link escapes local site: '+p+' '+link)
            if u.scheme or u.netloc or not u.path:continue
            target=page.parent/unquote(u.path)
            if target.is_dir():target=target/'index.html'
            if not target.is_file():raise ValueError('Broken internal link: '+p+' '+link)
        if section(page) in ('wizard','check'):
            for marker in ('id="v5-root"','id="v5-application"','assets/admissions_v5.js','mirror-editorial-hero'):
                if marker not in s:raise ValueError('Application component missing: '+p+' '+marker)
    print('OK: secondary layout, navigation and local link checks passed')
if __name__=='__main__':main()
