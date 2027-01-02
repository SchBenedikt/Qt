from pathlib import Path
import hashlib, json, time, urllib.parse, urllib.request
from PIL import Image, ImageOps

root = Path(__file__).parent
media = root / 'media'
media.mkdir(exist_ok=True)
sources = json.loads((root / 'sources.json').read_text(encoding='utf-8'))
pexels = {'sunset': 4912201, 'dog': 19562406, 'alps': 19726585}
for entry in sources:
    key = entry['key']
    if key in pexels:
        ident = pexels[key]
        urls = [f'https://images.pexels.com/photos/{ident}/pexels-photo-{ident}.jpeg?auto=compress&cs=tinysrgb&w=1600']
    else:
        name = entry['file'].replace(' ', '_')
        digest = hashlib.md5(name.encode()).hexdigest()
        path = f'{digest[0]}/{digest[:2]}/{urllib.parse.quote(name)}'
        urls = [f'https://upload.wikimedia.org/wikipedia/commons/{path}']
    for attempt in range(3):
        try:
            request = urllib.request.Request(urls[0], headers={'User-Agent':'AlohaSocial-StoreDemo/1.0 (public licensed photos; project https://github.com/AlohaSocial/Desktop)'})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read(40*1024*1024+1)
            if len(data) > 40*1024*1024: raise ValueError('Photo exceeds 40 MiB')
            from io import BytesIO
            with Image.open(BytesIO(data)) as original:
                photo = ImageOps.exif_transpose(original).convert('RGB')
                photo.thumbnail((1600, 1200))
                photo.save(media/(key+'.jpg'), quality=90)
            print(key, photo.size, entry['license'], flush=True)
            break
        except Exception:
            if attempt == 2: raise
            time.sleep(2**attempt)
