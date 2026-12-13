"""Bounded, atomic local game library. GPL-3.0-or-later."""
import copy
import datetime
import json
import os
from pathlib import Path
import tempfile
import threading
import uuid

LOCK=threading.Lock()
MAX_BYTES=32*1024*1024
LABELS={'Best','Excellent','Good','Forced','Inaccuracy','Mistake','Blunder'}

def path():
    folder=os.environ.get('BLUNDERBOARD_DATA_DIR')
    if not folder: folder=str(Path.home()/'Library/Application Support/dev.blunderboard.mac')
    return Path(folder)/'Library.json'

def read_unlocked():
    p=path()
    if not p.exists(): return []
    if p.stat().st_size>MAX_BYTES: raise ValueError('Saved-game library exceeds the 32 MB limit.')
    try:
        data=json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(data,dict):raise ValueError()
        if data.get('version')!=1 or not isinstance(data.get('games'),list): raise ValueError()
        games=data['games']
        if len(games)>200 or not all(isinstance(g,dict) and all(k in g for k in ['id','name','updated','created','moves','headers','startFen']) for g in games):raise ValueError()
        if not all(isinstance(g['id'],str) and isinstance(g['name'],str) and isinstance(g['headers'],dict) and isinstance(g['moves'],list) and isinstance(g['startFen'],str) for g in games):raise ValueError()
        return games
    except (ValueError,TypeError,KeyError,UnicodeError):
        raise ValueError('Cannot read the saved-game library. The file was left unchanged; restore Library.json from a backup.')

def write_unlocked(games):
    data=json.dumps({'version':1,'games':games},ensure_ascii=False,indent=2).encode('utf-8')
    if len(data)>MAX_BYTES:raise ValueError('Library is full (32 MB). Remove a saved game or export it as PGN.')
    p=path();p.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=p.parent,prefix='.library-',delete=False) as f:
            temp=f.name;os.chmod(temp,0o600);f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(temp,p);temp=None
    finally:
        if temp:
            try:os.unlink(temp)
            except FileNotFoundError:pass

def annotation_data(values,total):
    result={}
    if not isinstance(values,dict):return result
    for key,a in values.items():
        if not str(key).isdigit() or not 1<=int(key)<=total or not isinstance(a,dict):continue
        if a.get('label') not in LABELS:continue
        entry={'label':a['label']}
        for field in ['cp','loss','depth','mate']:
            value=a.get(field)
            if value is None and field=='mate':entry[field]=None
            elif isinstance(value,(float,int)) and not isinstance(value,bool) and -200000<=value<=200000:entry[field]=int(value)
        for field,limit in [('explanation',500),('pv',2000),('best',5)]:
            if isinstance(a.get(field),str):entry[field]=a[field][:limit]
        result[str(int(key))]=entry
    return result

def metadata(g):
    return {k:g[k] for k in ['id','name','created','updated']}|{'white':g['headers'].get('White','White'),'black':g['headers'].get('Black','Black'),'result':g['headers'].get('Result','*'),'plies':len(g['moves'])}

def listing():
    with LOCK:return [metadata(g) for g in read_unlocked()]

def get(identifier):
    with LOCK:
        item=next((g for g in read_unlocked() if g['id']==identifier),None)
        if item is None:raise ValueError('This saved game no longer exists.')
        return copy.deepcopy(item)

def save(data):
    name=str(data.get('name','')).strip()
    if not name or len(name)>100:raise ValueError('Use a game name between 1 and 100 characters.')
    with LOCK:
        games=read_unlocked();identifier=data.get('libraryId');existing=next((g for g in games if g['id']==identifier),None)
        if identifier and not existing:raise ValueError('This saved game was removed. Save it as a new game instead.')
        if not existing and len(games)>=200:raise ValueError('Library holds up to 200 games. Export and remove a game first.')
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        item={'id':existing['id'] if existing else str(uuid.uuid4()),'name':name,'created':existing['created'] if existing else now,'updated':now,'startFen':data['startFen'],'moves':list(data['moves']),'headers':dict(data['headers']),'annotations':annotation_data(data.get('annotations',{}),len(data['moves']))}
        games=[g for g in games if g['id']!=item['id']];games.insert(0,item);write_unlocked(games)
        return metadata(item)

def remove(identifier):
    with LOCK:
        games=read_unlocked();filtered=[g for g in games if g['id']!=identifier]
        if len(games)==len(filtered):raise ValueError('This saved game no longer exists.')
        write_unlocked(filtered)
    return {'removed':identifier}
