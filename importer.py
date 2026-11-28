import re, http.client, socket, ssl, ipaddress, time, gzip, io
from urllib.parse import urlsplit, urljoin, quote
from bs4 import BeautifulSoup, NavigableString, Tag
import fitz

MAX_BYTES=10_000_000

def fetch(url):
 deadline=time.monotonic()+30
 for _ in range(8):
  p=urlsplit(url.strip())
  if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.port not in (None,80 if p.scheme=='http' else 443): raise ValueError('Use a public HTTP or HTTPS URL on a standard port.')
  port=p.port or (443 if p.scheme=='https' else 80)
  try: addresses=socket.getaddrinfo(p.hostname,port,type=socket.SOCK_STREAM)
  except OSError: raise ValueError('Could not resolve the website. Check the URL or upload the PDF.')
  if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global or ipaddress.ip_address(a[4][0]).is_multicast for a in addresses): raise ValueError('Private or reserved network addresses are blocked.')
  # Keep DNS pinning, try IPv4 first and other validated addresses on connection failure.
  ips=list(dict.fromkeys(a[4][0] for a in sorted(addresses,key=lambda a:a[0]!=socket.AF_INET)))
  def connect(address,timeout=None,source_address=None):
   for ip in ips:
    remaining=deadline-time.monotonic()
    if remaining<=0: break
    try: return socket.create_connection((ip,port),min(5,remaining),source_address)
    except OSError: continue
   raise OSError('Unable to connect to validated public addresses.')
  remaining=deadline-time.monotonic()
  if remaining<=0: raise ValueError('Import timed out. Download the PDF and upload it instead.')
  conn=(http.client.HTTPSConnection(p.hostname,port,timeout=min(10,remaining),context=ssl.create_default_context()) if p.scheme=='https' else http.client.HTTPConnection(p.hostname,port,timeout=min(10,remaining)))
  conn._create_connection=connect
  try:
   path=quote(p.path or '/',safe="/%:@!$&'()*+,;=-._~")+('?' + quote(p.query,safe="%/:@!$&'()*+,;=?-._~") if p.query else '')
   conn.request('GET',path,headers={'User-Agent':'LeaseLens/8.0 contract importer','Accept':'application/pdf,text/html,application/xhtml+xml,text/plain,*/*;q=0.5','Accept-Encoding':'identity'})
   r=conn.getresponse()
   if r.status in (301,302,303,307,308):
    location=r.getheader('Location')
    if not location: raise ValueError('Website redirected without a destination. Upload the document instead.')
    url=urljoin(url,location);continue
   if r.status!=200: raise ValueError('Website returned HTTP '+str(r.status)+'. Open the link in your browser, download the PDF, then upload it here.')
   kind=r.getheader('Content-Type','').lower(); encoding=r.getheader('Content-Encoding','').lower(); chunks=[]; size=0
   while True:
    if time.monotonic()>deadline: raise ValueError('Import timed out. Download and upload the PDF instead.')
    chunk=r.read1(65536)
    if not chunk: break
    size+=len(chunk)
    if size>MAX_BYTES: raise ValueError('Remote document exceeds 10 MB.')
    chunks.append(chunk)
   raw=b''.join(chunks)
   if encoding=='gzip':
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g: raw=g.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError('Remote document exceeds 10 MB after decompression.')
   elif encoding not in ('','identity'): raise ValueError('Unsupported website encoding. Download the document and upload it instead.')
   return raw,kind,url
  except (OSError,http.client.HTTPException) as e: raise ValueError('Could not download the document ('+type(e).__name__+'). Download the PDF in your browser and upload it.')
  finally: conn.close()
 raise ValueError('Too many redirects. Download and upload the document instead.')

def parse(raw,kind,base_url=""):
 if b'%PDF-' in raw[:1024] or 'application/pdf' in kind:
  try:
   with fitz.open(stream=raw,filetype='pdf') as doc:
    if doc.needs_pass or len(doc)>100: raise ValueError('Use an unlocked PDF of up to 100 pages.')
    pages=[p.get_text(sort=True) for p in doc]
    if any(not p.strip() for p in pages): raise ValueError('At least one PDF page has no readable text. Use a text-based or OCR-processed copy.')
    text='\n\n'.join(pages)
  except fitz.FileDataError: raise ValueError('The remote file was not a readable PDF. Download and upload it manually.')
 elif 'html' in kind or raw.lstrip()[:100].lower().startswith((b'<!doctype html',b'<html')):
  soup=BeautifulSoup(raw,'html.parser')
  for tag in soup.select('script,style,nav,footer,header,noscript,svg,form,aside'): tag.decompose()
  root=soup.find('main') or soup.find(attrs={'role':'main'}) or soup.body or soup
  # Separate semantic blocks while preserving inline phrases and policy links.
  blocks={'p','div','section','article','li','ul','ol','h1','h2','h3','h4','h5','h6','tr','blockquote','dt','dd','details','summary','br','hr','table'}
  pieces=[]
  def walk(node):
   if isinstance(node,NavigableString):
    if str(node).strip(): pieces.append(str(node).strip())
    return
   if not isinstance(node,Tag): return
   boundary=node.name in blocks
   if boundary: pieces.append(None)
   for child in node.children: walk(child)
   if node.name=='a' and node.get('href'):
    try: href=urljoin(base_url,node['href']);parsed=urlsplit(href)
    except ValueError: return
    if parsed.scheme in ('https','http') and parsed.hostname and not parsed.username and not parsed.password and href not in node.get_text():
     if re.search(r'policy|guarantor|terms|agreement|payment|refund|handbook|inventory|insurance|guest|allocation',href+' '+node.get_text(),re.I): pieces.append('('+href+')')
   if boundary: pieces.append(None)
  walk(root)
  paragraphs=[]; current=[]
  for piece in pieces+[None]:
   if piece is None:
    if current: paragraphs.append(' '.join(current));current=[]
   else: current.append(piece)
  text='\n\n'.join(paragraphs)
 elif 'text/plain' in kind: text=raw.decode('utf-8',errors='replace')
 else: raise ValueError('Only public HTML, plain text and PDF links are supported. Download and upload the PDF instead.')
 if len(text.strip())<40: raise ValueError('No readable contract text found. Paste the text manually.')
 if len(text)>160000: raise ValueError('Imported text is too long. Use a shorter complete agreement; do not omit material clauses.')
 return text
