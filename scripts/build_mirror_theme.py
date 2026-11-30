#!/usr/bin/env python3
"""Apply approved portal design after existing generators; no network/dependencies."""
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
import json, re, shutil
ROOT=Path(__file__).resolve().parent.parent
SITE=ROOT/'site'; THEME=ROOT/'branding'/'mirror-theme'; BASE='https://banan333.github.io/mirror-of-china/'
TOPICS={
 'about':('О РУТ (МИИТ)','认识俄罗斯交通大学'), 'admissions':('Поступление','入学申请'),
 'documents':('Документы и перевод','申请材料与翻译'), 'programs':('Программы и двойной диплом','专业与双文凭'),
 'tuition':('Стоимость обучения и финансирование','学费与资助'), 'housing':('Общежитие и приезд','宿舍与抵达'),
 'life':('Студенческая жизнь','校园生活'), 'contacts':('Контакты и помощь','联系与咨询')}

def esc(x):return escape(str(x),quote=True)
def topic(item):
    i=item['id']; c=item['category']
    if 'contacts' in i:return 'contacts'
    if c=='about_university':return 'about'
    if c in ('education','international'):return 'programs'
    if any(s in i for s in ('tuition','payment','scholarship','budget_quota')):return 'tuition'
    if any(s in i for s in ('dormitor','arrival','migration')):return 'housing'
    if c=='student_life':return 'life'
    if any(s in i for s in ('documents','foreign_education','passport','translation','visa')):return 'documents'
    return 'admissions' if c=='admission' else 'about'

def get_items(lang):
    db=json.loads((ROOT/'data'/lang/'faq.json').read_text(encoding='utf-8-sig'))
    items=[x for x in db['items'] if x['status']=='verified']
    ids=[x['id'] for x in items]
    if not ids or len(set(ids))!=len(ids):raise ValueError('Empty or duplicate FAQ: '+lang)
    for x in items:
        if not re.fullmatch(r'[a-zA-Z0-9._-]+',x['id']):raise ValueError('Invalid FAQ ID: '+x['id'])
        u=urlsplit(x['source']['url'])
        if u.scheme!='https' or not u.netloc:raise ValueError('Invalid FAQ source: '+x['id'])
    return items

def groups_html(items,lang):
    zh=lang=='zh'; out=[]
    for j,(key,names) in enumerate(TOPICS.items(),1):
        subset=[x for x in items if topic(x)==key]
        if not subset:continue
        body=[]
        for x in subset:
            ident=esc(x['id']); src=x['source']; d=esc(x['last_verified']);label='核实日期' if zh else 'Проверено'; permalink='此问题的链接' if zh else 'Ссылка на вопрос'; source='官方来源' if zh else 'Официальный источник'
            body.append(f'<details open class="faq-card" id="faq-{ident}" data-category="{key}"><summary>{esc(x["question"])}</summary><p class="answer">{esc(x["answer"])}</p><div class="faq-meta"><a href="{esc(src["url"])}" target="_blank" rel="noopener noreferrer">{source}: {esc(src["title"])} ↗</a><span>{label}: <time datetime="{d}">{d}</time></span><a href="#faq-{ident}">{permalink}</a></div></details>')
        title=names[1 if zh else 0];count=f'{len(subset)} 条问答' if zh else f'Вопросов: {len(subset)}'
        out.append(f'<article class="topic" data-category="{key}" id="topic-{key}"><span class="mark">{j:02d} / {count}</span><h3>{esc(title)}</h3><div class="faq">{"".join(body)}</div></article>')
    return '\n'.join(out)

def schema(items,lang):
    obj={'@context':'https://schema.org','@type':'FAQPage','url':BASE+lang+'/','inLanguage':'zh-CN' if lang=='zh' else 'ru','mainEntity':[{'@type':'Question','name':x['question'],'acceptedAnswer':{'@type':'Answer','text':x['answer']}} for x in items]}
    return '<script type="application/ld+json">'+json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'

def render(which,db,photos):
    lang='zh' if which=='zh' else 'ru'; items=db[lang]; zh=lang=='zh'; root=which=='root'; prefix='' if root else '../'
    title=('天朝之镜｜俄罗斯交通大学入学指南与知识库' if zh else 'Зеркало Поднебесной — поступление и жизнь в РУТ (МИИТ)')
    desc=('俄罗斯交通大学申请指南、专业、材料、费用、宿舍和校园生活。' if zh else 'Поступление в Российский университет транспорта: программы, документы, стоимость, общежитие и студенческая жизнь.')
    vals={'PREFIX':prefix,'LANG':lang,'BASE':BASE,'TITLE':esc(title),'DESCRIPTION':esc(desc),'CANONICAL':BASE+('' if root else lang+'/'),'SCHEMA':'' if root else schema(items,lang),'FAQ_GROUPS':'' if root else groups_html(items,lang),'COUNT_LABEL':f'全部 {len(items)} 条问答' if zh else f'Показано {len(items)} из {len(items)} вопросов','FAQ_COUNT':str(len(items))}
    for i,p in enumerate(photos,1):
        name=p['name']; local=THEME/'photos'/name
        vals['PHOTO_'+str(i)]=esc(prefix+'assets/photos/'+name if local.is_file() else p['url'])
    text=(THEME/f'page-{which}.html').read_text(encoding='utf-8')
    # Substitute template tokens in one pass, so actual content is never reinterpreted.
    text=re.sub(r'%%([A-Z0-9_]+)%%',lambda m:vals[m.group(1)],text)
    if '%%' in text:raise ValueError('Unresolved template token: '+which)
    return text

def main():
    db={l:get_items(l) for l in ('ru','zh')}
    if set(x['id'] for x in db['ru'])!=set(x['id'] for x in db['zh']):raise ValueError('Verified RU/ZH IDs differ')
    photos=json.loads((THEME/'photos.json').read_text(encoding='utf-8'))
    assets=SITE/'assets';assets.mkdir(parents=True,exist_ok=True)
    for src,dst in [('portal.css','mirror-theme.css'),('portal.js','mirror-portal.js'),('secondary.css','mirror-secondary.css')]:shutil.copyfile(THEME/src,assets/dst)
    local_count=0
    for p in photos:
        name=p['name']; src=THEME/'photos'/name
        if src.is_file():
            dest=assets/'photos'/name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(src,dest);local_count+=1
    changed=[]
    for which in ('root','ru','zh'):
        path=SITE/('index.html' if which=='root' else which+'/index.html');changed.append(path)
        path.write_text(render(which,db,photos),encoding='utf-8')
    marker='<!-- MIRROR_WARM_THEME -->'
    count=0
    for p in SITE.rglob('index.html'):
        if p in changed or p==SITE/'resources'/'index.html':continue
        content=p.read_text(encoding='utf-8')
        if re.search(r'<meta\b[^>]*http-equiv=["\']refresh',content,re.I):continue
        content=re.sub(r'\n?'+re.escape(marker)+r'\s*<link[^>]*>\s*','\n',content)
        prefix='../'*len(p.parent.relative_to(SITE).parts)
        new=f'\n{marker}\n<link rel="stylesheet" href="{prefix}assets/mirror-secondary.css">\n'
        content,n=re.subn(r'</head\s*>',lambda m:new+m.group(0),content,count=1,flags=re.I)
        if n!=1:raise ValueError('Missing head: '+str(p))
        p.write_text(content,encoding='utf-8');count+=1
    print(f'OK: approved theme; {len(db["ru"])} RU + {len(db["zh"])} ZH full static FAQ; {count} secondary pages themed')
    print(f'Photos: {local_count}/{len(photos)} local; others use original official URLs and fallback')
if __name__=='__main__':main()

def verify():
    from html.parser import HTMLParser
    from urllib.parse import unquote
    class Page(HTMLParser):
        def __init__(self):super().__init__();self.ids=[];self.hrefs=[];self.faq=[]
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if 'id' in a:self.ids.append(a['id'])
            if tag=='details' and a.get('class')=='faq-card':self.faq.append(a.get('id'))
            if tag in ('a','link','script','img'):
                link=a.get('href') or a.get('src')
                if link:self.hrefs.append(link)
    for lang in ('root','ru','zh'):
        p=SITE/('index.html' if lang=='root' else lang+'/index.html');txt=p.read_text(encoding='utf-8'); parser=Page();parser.feed(txt)
        if len(parser.ids)!=len(set(parser.ids)):raise ValueError('Duplicate HTML ID: '+str(p))
        if 'noindex' in txt:raise ValueError('Unexpected noindex: '+str(p))
        if txt.count('class="mc-site-nav"')!=1 or len(re.findall(r'class="slide(?: active)?"',txt))!=6:raise ValueError('Missing navbar or carousel: '+str(p))
        if lang!='root':
            items=get_items(lang); expected={'faq-'+x['id'] for x in items}
            if set(parser.faq)!=expected or len(parser.faq)!=len(expected):raise ValueError('FAQ coverage mismatch: '+lang)
            for x in items:
                for value in (x['question'],x['answer'],x['source']['url'],x['last_verified']):
                    if esc(value) not in txt:raise ValueError('Missing FAQ data: '+x['id'])
            raw=re.search(r'<script type="application/ld\+json">(.*?)</script>',txt,re.S)
            if not raw or len(json.loads(raw.group(1))['mainEntity'])!=len(items):raise ValueError('FAQ JSON-LD mismatch: '+lang)
        for href in parser.hrefs:
            u=urlsplit(href)
            if u.scheme or u.netloc:continue
            if not u.path:
                if u.fragment and unquote(u.fragment) not in parser.ids:raise ValueError(f'Missing anchor {href}: {p}')
                continue
            target=(p.parent/unquote(u.path)).resolve()
            if target.is_dir():target=target/'index.html'
            if not target.is_file():raise ValueError(f'Missing local target {href}: {p}')
    print('OK: full FAQ content, source/date coverage, JSON-LD, carousel, local links and language routes')
