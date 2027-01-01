import json,uuid,urllib.request,urllib.parse,threading
from PySide6.QtCore import QObject,Signal
from core import number,payload,pool_snapshot,valid_wallet
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None

def get(url):
 if urllib.parse.urlsplit(url).hostname not in ('api.coinbase.com','api.unmineable.com') or not url.startswith('https://'):raise ValueError('Unexpected API URL')
 req=urllib.request.Request(url,headers={'User-Agent':'IdleMinerLinux/1.8'})
 with urllib.request.build_opener(NoRedirect).open(req,timeout=12) as r:
  raw=r.read(2_000_001)
  if len(raw)>2_000_000:raise ValueError('Response too large')
  return json.loads(raw)
class Network(QObject):
 ready=Signal(object)
 def __init__(self):
  super().__init__();self.pool_cancel=threading.Event()
 def cancel_pool(self):
  self.pool_cancel.set()
 def fetch(self,key,s):
  self.cancel_pool();self.pool_cancel=cancel=threading.Event()
  def run():
   result={'key':key,'price':None,'pool':None,'errors':[]}
   coin=s['coin']
   try:
    d=get(f'https://api.coinbase.com/v2/prices/{coin}-USD/spot')['data']
    if d['base']!=coin or d['currency']!='USD':raise ValueError('Currency mismatch')
    spot=number(d['amount'])
    if spot<=0:raise ValueError('Invalid price')
    result['price']=spot
   except Exception:result['errors'].append('Price unavailable; retrying automatically.')
   result['price_error']=' '.join(result['errors'])
   if not cancel.is_set() and s['pool_stats'] and valid_wallet(s['address'],coin):
    try:
     a=get('https://api.unmineable.com/v4/address/'+urllib.parse.quote(s['address'],safe='')+'?coin='+coin)
     d=payload(a)
     reported=d['address']
     # Ethereum accounts identify 20 bytes, independent of hex letter case;
     # still reject malformed/checksum-invalid provider addresses.
     matches=(isinstance(reported,str) and valid_wallet(reported,'ETH') and reported.lower()==s['address'].lower()) if coin=='ETH' else reported==s['address']
     if not matches:raise ValueError('Address mismatch')
     account=str(uuid.UUID(d['uuid']))
     if not cancel.is_set():
      stats=get(f'https://api.unmineable.com/v4/account/{account}/stats')
      result['pool']=pool_snapshot(a,stats,coin)
    except Exception:result['errors'].append('Pool stats unavailable; retrying automatically.')
   if cancel.is_set():
    result['pool']=None;result['errors']=[result['price_error']] if result['price_error'] else []
   self.ready.emit(result)
  threading.Thread(target=run,daemon=True).start()
