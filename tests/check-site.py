#!/usr/bin/env python3
"""Dependency-free checks for preserved routes, page structure, and local links."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
PAGES=sorted(p.name for p in ROOT.glob('*.html') if '/assets/site.css' in p.read_text())
class Page(HTMLParser):
 def __init__(self):
  super().__init__();self.ids=[];self.links=[];self.assets=[];self.h1=0;self.labels=[];self.fields=[];self.options=[];self.duplicate_attributes=[]
 def handle_starttag(self,tag,attrs):
  names=[key for key,_ in attrs]
  if len(names)!=len(set(names)):self.duplicate_attributes.append(tag)
  a=dict(attrs)
  if a.get('id'): self.ids.append(a['id'])
  if tag=='a' and a.get('href'): self.links.append(a['href'])
  if tag in ['script','img'] and a.get('src'): self.assets.append(a['src'])
  if tag=='link' and a.get('rel') in ['stylesheet','icon']:self.assets.append(a['href'])
  if tag=='h1':self.h1+=1
  if tag=='option':self.options.append(a)
  if tag=='label':self.labels.append(a.get('for'))
  if tag in ['input','textarea','select']:self.fields.append(a.get('id'))
errors=[];checks=0
original=json.loads((ROOT/'tests/original-files.json').read_text())
# Audit #13 deliberately changes the operational Event form. Keep its original
# digest in the baseline and verify the exact reviewed retry-safe successor.
reviewed_successors={'event-request.html':'1a292c2c61dbb3cb4db8c56525b37c3be923a467e39097cb6b9b46f2da417e85'}
for name,digest in original.items():
 p=ROOT/('support-center.html' if name=='index.html' else name)
 checks+=1
 expected=reviewed_successors.get(name,digest)
 if name not in ['support.html','privacy.html','terms.html'] and (not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected):errors.append('Original or reviewed content changed/missing: '+name)
class ArticleText(HTMLParser):
 def __init__(self):
  super().__init__(); self.depth=0; self.parts=[]; self.articles=[]
 def handle_starttag(self,tag,attrs):
  if self.depth: self.depth+=tag not in ['br','img','input','meta','link','hr']
  elif 'content-card' in dict(attrs).get('class','').split(): self.depth=1;self.parts=[]
 def handle_endtag(self,tag):
  if self.depth:
   self.depth-=1
   if self.depth==0:self.articles.append(' '.join(' '.join(self.parts).split()))
 def handle_data(self,data):
  if self.depth:self.parts.append(data)
for name,expected in json.loads((ROOT/'tests/preserved-document-content.json').read_text()).items():
 parser=ArticleText();parser.feed((ROOT/name).read_text());checks+=1
 # Preserve the original articles; the reviewed October 7 YouTube disclosure is additive.
 actual=[a for a in parser.articles if not (name=='privacy.html' and a.startswith('YouTube Connection YouTube data in Count and the Staff Portal '))]
 if actual!=expected:errors.append(name+': original policy/support article text changed')
parsed={}
for p in ROOT.glob('*.html'):
 parser=Page();parser.feed(p.read_text());parsed[p.name]=parser
for name in PAGES:
 p=parsed[name];checks+=3
 if p.duplicate_attributes:errors.append(name+': duplicate HTML attributes on '+', '.join(p.duplicate_attributes))
 if p.h1!=1:errors.append(name+': must have exactly one h1')
 if len(p.ids)!=len(set(p.ids)):errors.append(name+': duplicate IDs')
 if any(f not in p.labels for f in p.fields):errors.append(name+': form control missing label')
 for href in p.links+p.assets:
  u=urlsplit(href)
  if u.scheme or u.netloc:continue
  checks+=1
  path=(unquote(u.path).lstrip('/') or 'index.html') if u.path else name
  target=ROOT/path
  if not target.exists():errors.append(name+': missing target '+href)
  if u.fragment and target.suffix=='.html' and u.fragment not in parsed[target.name].ids:errors.append(name+': missing anchor '+href)
checks+=1
if len(parsed['contact.html'].options)!=7:errors.append('Contact product selector must include the four products and three general/suite choices')
print(json.dumps({'checks':checks,'preserved_original_files':len(original),'product_info_pages':len(PAGES),'errors':errors},indent=2))
sys.exit(bool(errors))
