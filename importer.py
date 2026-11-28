import http.client, socket, ssl, ipaddress, time
from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup
import fitz

def fetch(url):
 deadline=time.monotonic()+20
 for _ in range(5):
  p=urlsplit(url)
  if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.port not in (None,80 if p.scheme=='http' else 443): raise ValueError('Use a public HTTP or HTTPS URL on a standard port.')
  port=p.port or (443 if p.scheme=='https' else 80)
  addresses=socket.getaddrinfo(p.hostname,port,type=socket.SOCK_STREAM)
  if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global or ipaddress.ip_address(a[4][0]).is_multicast for a in addresses): raise ValueError('Private or reserved network addresses are blocked.')
  ip=addresses[0][4][0]
  conn=(http.client.HTTPSConnection(p.hostname,port,timeout=8,context=ssl.create_default_context()) if p.scheme=='https' else http.client.HTTPConnection(p.hostname,port,timeout=8))
  conn._create_connection=lambda address,timeout=None,source_address=None: socket.create_connection((ip,port),timeout,source_address)
  try:
   conn.request('GET',(p.path or '/')+('?' + p.query if p.query else ''),headers={'User-Agent':'LeaseLens/2.0 contract preview','Accept':'text/html,application/pdf','Accept-Encoding':'identity'})
   r=conn.getresponse()
   if r.status in (301,302,303,307,308):
    url=urljoin(url,r.getheader('Location') or '');continue
   if r.status!=200: raise ValueError('Website returned HTTP '+str(r.status)+'. Paste contract text instead.')
   kind=r.getheader('Content-Type','').lower(); chunks=[]; size=0
   while True:
    if time.monotonic()>deadline: raise ValueError('Import timed out.')
    chunk=r.read1(65536)
    if not chunk: break
    size+=len(chunk)
    if size>10_000_000: raise ValueError('Remote document exceeds 10 MB.')
    chunks.append(chunk)
   return b''.join(chunks),kind
  finally: conn.close()
 raise ValueError('Too many redirects.')

def parse(raw,kind):
 if 'application/pdf' in kind or raw.startswith(b'%PDF-'):
  with fitz.open(stream=raw,filetype='pdf') as doc:
   if doc.needs_pass or len(doc)>100: raise ValueError('Use an unlocked PDF of up to 100 pages.')
   text='\n\n'.join(p.get_text() for p in doc)
 elif 'html' in kind:
  soup=BeautifulSoup(raw,'html.parser')
  for tag in soup.select('script,style,nav,footer,header,noscript,svg,form,aside'): tag.decompose()
  root=soup.find('main') or soup.find(attrs={'role':'main'}) or soup.body or soup
  text='\n'.join(s.strip() for s in root.stripped_strings if s.strip())
 else: raise ValueError('Only public HTML pages and PDF links are supported.')
 if len(text.strip())<40: raise ValueError('No readable contract text found. Paste the text manually.')
 if len(text)>160000: raise ValueError('Imported text is too long. Paste relevant sections manually.')
 return text
