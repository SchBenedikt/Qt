import json,ssl,datetime,os,urllib.parse, pathlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from PIL import Image
ROOT=pathlib.Path(__file__).parent
LANG=os.environ.get('DEMO_LANG','en'); BASE='https://127.0.0.1:19473'; now=datetime.datetime.now(datetime.timezone.utc)
accounts=[('maya','Maya Lindqvist','photography.example'),('leon','Leon Bauer','open-source.example'),('sofia','Sofia Martin','creative.example'),('alex','Alex Rivera','outdoors.example'),('jules','Jules Weber','culture.example'),('nina','Nina Becker','photo.example')]
posts=[('sunset','Evening light over the Canadian Rockies. A little reminder to slow down and look around. #Nature #Photography','Abendlicht über den kanadischen Rocky Mountains. Eine kleine Erinnerung, mal innezuhalten. #Natur #Fotografie','Mountain peaks and still water at sunset','Emeric Laperriere / Pexels'),('coffee','Slow Saturday mornings: coffee, a good book and a little time away from screens.','Ruhiger Samstagmorgen: Kaffee, ein gutes Buch und eine kleine Auszeit vom Bildschirm.','Coffee, flowers and a book on a table','Juja Han / Wikimedia Commons (CC0)'),('dog','Golden hour with a four-legged hiking companion. #DogsOfFediverse','Goldene Stunde mit einem vierbeinigen Begleiter. #Hunde','Beagle on a rocky shoreline','Kim Dubois / Pexels'),('lake','A quiet spot at Grand Teton National Park. The mountains in the distance make it worth the walk.','Ein ruhiger Ort im Grand-Teton-Nationalpark. Der Blick auf die Berge ist die Wanderung wert.','Lake and mountains in Grand Teton National Park','Wikimedia Commons (CC0)'),('alps','The Dolomites are always worth a visit. Love those reflections in the evening light.','Die Dolomiten sind immer einen Besuch wert. Diese Spiegelungen im Abendlicht!','Mountain reflected in an alpine lake','Finn Semmer / Pexels'),(None,'Spent the afternoon improving accessibility in our little open-source project. The keyboard navigation feels so much better now. #OpenSource','Heute Nachmittag die Barrierefreiheit in unserem kleinen Open-Source-Projekt verbessert. Die Tastaturnavigation fühlt sich jetzt viel besser an. #OpenSource','',None)]
def iso(minutes=0): return (now-datetime.timedelta(minutes=minutes)).isoformat(timespec='milliseconds')
def acct(i):
 u,n,host=accounts[i]; return {'id':str(i+1),'username':u,'acct':u+'@'+host,'display_name':n,'url':BASE+'/users/'+u,'uri':BASE+'/users/'+u,'note':'<p>Demo profile · photography & open source</p>','avatar':'','avatar_static':'','header':'','header_static':'','locked':False,'bot':False,'followers_count':230+i*54,'following_count':110+i*21,'statuses_count':94+i*23,'created_at':'2025-03-01T00:00:00Z','fields':[],'emojis':[]}
def post(i):
 key,en,de,alt,credit=posts[i]; txt=de if LANG=='de' else en; attachments=[]
 if key:
  w,h=Image.open(ROOT/'media'/f'{key}.jpg').size; url=BASE+'/media/'+key+'.jpg'; attachments=[{'id':str(201+i),'type':'image','url':url,'preview_url':url,'remote_url':None,'description':alt,'meta':{'original':{'width':w,'height':h,'size':f'{w}x{h}','aspect':w/h},'small':{'width':w,'height':h,'aspect':w/h}}}]; txt+=f'<br/><small>Foto: {credit}</small>' if LANG=='de' else f'<br/><small>Photo: {credit}</small>'
 return {'id':str(6300-i),'uri':BASE+'/statuses/'+str(6300-i),'url':BASE+'/statuses/'+str(6300-i),'created_at':iso(4+15*i),'content':'<p>'+txt+'</p>','visibility':'public','sensitive':False,'spoiler_text':'','language':LANG,'account':acct(i),'replies_count':2+i,'reblogs_count':3+i,'favourites_count':12+5*i,'reblogged':False,'favourited':False,'bookmarked':False,'media_attachments':attachments,'mentions':[],'tags':[],'emojis':[],'card':None,'poll':None,'reblog':None,'in_reply_to_id':None,'in_reply_to_account_id':None}
statuses=[post(i) for i in range(len(posts))]
def reply_to_first(i, en, de):
    item=post(i)
    item.update(id=str(7000+i),uri=BASE+'/statuses/'+str(7000+i),
                url=BASE+'/statuses/'+str(7000+i),created_at=iso(2+i),
                content='<p>'+(de if LANG=='de' else en)+'</p>',
                media_attachments=[],replies_count=0,reblogs_count=0,
                favourites_count=3+i,in_reply_to_id=statuses[0]['id'],
                in_reply_to_account_id=statuses[0]['account']['id'])
    return item
replies=[
    reply_to_first(2,'Beautiful light! Did you take this on a hiking trip?',
                   'Wunderschönes Licht! Ist das Bild auf einer Wanderung entstanden?'),
    reply_to_first(3,'Those reflections are incredible. Thanks for sharing!',
                   'Die Spiegelungen sind unglaublich. Danke fürs Teilen!')
]
class H(BaseHTTPRequestHandler):
 def do_GET(self):
  p=urllib.parse.urlsplit(self.path); path=p.path; query=urllib.parse.parse_qs(p.query)
  if path.startswith('/media/'):
   f=ROOT/'media'/path.rsplit('/',1)[1]
   if f.is_file(): self.send_response(200); self.send_header('Content-type','image/jpeg'); self.send_header('Content-Length',str(f.stat().st_size)); self.end_headers(); self.wfile.write(f.read_bytes()); return
  title='Aloha Demo'
  if path.endswith('/api/v2/instance') or path.endswith('/api/v1/instance'):
   data={'domain':'127.0.0.1:19473','uri':'127.0.0.1:19473','title':title,'version':'4.4.0','source_url':'https://github.com/AlohaSocial/social','description':'Isolated storefront demo; entirely fictional profiles','short_description':'Demo','usage':{'users':{'active_month':6}},'configuration':{'statuses':{'max_characters':500,'max_media_attachments':4,'characters_reserved_per_url':23},'media_attachments':{'supported_mime_types':['image/jpeg','image/png','video/mp4'],'image_size_limit':10485760,'video_size_limit':41943040},'polls':{'max_options':4,'max_characters_per_option':50,'min_expiration':300,'max_expiration':2629746},'translation':{'enabled':False}},'urls':{},'rules':[],'registrations':{'enabled':False}}
  elif path.endswith('nodeinfo/2.0'): data={'version':'2.0','software':{'name':'nextcloud','version':'1.0.2'},'protocols':['activitypub'],'usage':{'users':{'total':6}},'openRegistrations':False,'services':{},'metadata':{}}
  elif '/api/v1/timelines/' in path: data=[s for s in statuses if not (query.get('only_media')==['true'] and not s['media_attachments']) and query.get('only_video')!=['true'] and 'max_id' not in query]
  elif '/api/v1/statuses/' in path:
   if path.endswith('/context'): data={'ancestors':[],'descendants':replies if '/'+statuses[0]['id']+'/' in path else []}
   else: data=next((x for x in statuses+replies if path.endswith('/'+x['id'])),statuses[0])
  elif path.endswith('/api/v2/config'): data={}
  elif '/api/v1/accounts/' in path and path.endswith('/statuses'): data=statuses
  elif '/api/v1/accounts/' in path and path.rsplit('/',1)[1].isdigit(): data=acct(int(path.rsplit('/',1)[1])-1)
  elif 'trends' in path or 'suggestions' in path or 'carousel' in path or 'collections' in path or 'continue' in path or '/lists' in path: data=[]
  elif '/.well-known/nodeinfo' in path: data={'links':[{'rel':'http://nodeinfo.diaspora.software/ns/schema/2.0','href':BASE+'/nodeinfo/2.0'}]}
  elif '/verify_credentials' in path: self.reply({'error':'guest demo'},401); return
  else: self.reply({'error':'not in demo'},404); return
  self.reply(data)
 def reply(self,data,status=200):
  body=json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
server=ThreadingHTTPServer(('127.0.0.1',19473),H); ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(ROOT/'demo.crt',ROOT/'demo.key'); server.socket=ctx.wrap_socket(server.socket,server_side=True); print('DEMO READY',flush=True);server.serve_forever()
