import asyncio, os, sys, json, random, base64, pathlib, subprocess, time, webbrowser, threading
from aiohttp import web, ClientSession
H=pathlib.Path.home(); ROOT=H/'ComfyUI-Installs/ComfyUI'; SH=H/'ComfyUI-Shared'; BASE='http://127.0.0.1:8189'; HERE=pathlib.Path(__file__).parent
MODEL='v1-5-pruned-emaonly-fp16.safetensors'; VIDEO='svd_xt.safetensors'
backend=None
progress={}
CLIENT="local-studio"

def node(name, **inputs): return {'class_type':name,'inputs':inputs}
def workflow(d):
    mode=d.get('mode','image'); seed=int(d.get('seed') or random.randrange(2**32)); w,h=map(int,d.get('size','512x512').split('x')); steps=max(1,min(int(d.get('steps',20)),40)); prompt=d.get('prompt',''); negative=d.get('negative','')
    g={}
    if mode in ('image','textvideo'):
        g.update({'1':node('CheckpointLoaderSimple',ckpt_name=MODEL),'2':node('CLIPTextEncode',text=prompt,clip=['1',1]),'3':node('CLIPTextEncode',text=negative,clip=['1',1]),'4':node('EmptyLatentImage',width=w,height=h,batch_size=1),'5':node('KSampler',model=['1',0],positive=['2',0],negative=['3',0],latent_image=['4',0],seed=seed,steps=steps,cfg=7.0,sampler_name='euler',scheduler='normal',denoise=1.0),'6':node('VAEDecode',samples=['5',0],vae=['1',2])})
        img=['6',0]
        if mode=='image': g['7']=node('SaveImage',filename_prefix='Studio/Image',images=img); return g
    else:
        path=d.get('upload','');
        if not path: raise ValueError('Choose an image to animate.')
        g['8']=node('LoadImage',image=path); img=['8',0]
    if not (SH/'models/checkpoints'/VIDEO).exists(): raise ValueError('The video model is not installed yet.')
    g.update({'10':node('ImageOnlyCheckpointLoader',ckpt_name=VIDEO),'11':node('SVD_img2vid_Conditioning',clip_vision=['10',1],init_image=img,vae=['10',2],width=512,height=288,video_frames=8 if int(d.get('frames',8))==8 else 14,motion_bucket_id=100,fps=6,augmentation_level=0.0),'12':node('VideoLinearCFGGuidance',model=['10',0],min_cfg=1.0),'13':node('KSampler',model=['12',0],positive=['11',0],negative=['11',1],latent_image=['11',2],seed=seed,steps=steps,cfg=2.5,sampler_name='euler',scheduler='karras',denoise=1.0),'14':node('VAEDecode',samples=['13',0],vae=['10',2]),'15':node('CreateVideo',images=['14',0],fps=6),'16':node('SaveVideo',video=['15',0],filename_prefix='Studio/Animation',format='mp4',codec='auto')})
    return g

async def req(method,path,data=None):
    async with ClientSession() as s:
        async with s.request(method,BASE+path,json=data) as r:
            val=await r.json();
            if r.status>=400: raise ValueError(json.dumps(val))
            return val
async def gallery(request):
    folder=SH/'output/Studio'; files=[]
    if folder.exists():
        for f in sorted(folder.iterdir(),key=lambda x:x.stat().st_mtime,reverse=True):
            if f.suffix.lower() in ('.png','.webp','.jpg','.mp4'): files.append({'filename':f.name,'subfolder':'Studio','type':'output'})
    return web.json_response(files[:40])
async def shutdown(request):
    async def stop():
        await asyncio.sleep(.4)
        if backend: backend.terminate()
        os._exit(0)
    asyncio.create_task(stop()); return web.json_response({'stopped':True})
async def index(request): return web.FileResponse(HERE/'index.html')
async def state(request):
    try: return web.json_response({'online':True,'video':(SH/'models/checkpoints'/VIDEO).exists(),'stats':await req('GET','/system_stats')})
    except Exception: return web.json_response({'online':False,'video':False})
async def submit(request):
    try:
        d=await request.json(); data=d.get('image_data')
        if data:
            raw=base64.b64decode(data.split(',',1)[1],validate=True)
            if len(raw)>20*1024*1024: raise ValueError('Image exceeds 20 MB.')
            from PIL import Image
            import io
            im=Image.open(io.BytesIO(raw)).convert('RGB'); im.thumbnail((2048,2048)); name='studio_'+str(time.time_ns())+'.png'; (SH/'input').mkdir(parents=True,exist_ok=True); im.save(SH/'input'/name); d['upload']=name
        result=await req('POST','/prompt',{'prompt':workflow(d),'client_id':CLIENT}); return web.json_response(result)
    except Exception as e: return web.json_response({'error':str(e)},status=400)
async def history(request):
    try: return web.json_response(await req('GET','/history/'+request.match_info['id']))
    except Exception as e: return web.json_response({'error':str(e)},status=500)
async def progress_status(request): return web.json_response(progress.get(request.match_info['id'],{}))
async def monitor():
    while True:
        try:
            async with ClientSession() as session:
                async with session.ws_connect(BASE+'/ws?clientId='+CLIENT, heartbeat=30) as ws:
                    async for msg in ws:
                        if msg.type.name != 'TEXT': continue
                        ev=json.loads(msg.data); data=ev.get('data',{}); pid=data.get('prompt_id')
                        if pid and ev.get('type')=='progress': progress[pid]={'value':data.get('value'), 'max':data.get('max')}
                        elif pid and ev.get('type')=='executing': progress[pid]={}
        except Exception: await asyncio.sleep(2)
async def queue(request):
    try: return web.json_response(await req('GET','/queue'))
    except Exception as e: return web.json_response({'error':str(e)})
async def media(request):
    from urllib.parse import urlencode
    async with ClientSession() as s:
        async with s.get(BASE+'/view?'+urlencode(dict(request.query))) as resp: return web.Response(body=await resp.read(),status=resp.status,content_type=resp.content_type)
async def main():
    global backend
    try: await req('GET','/system_stats')
    except Exception:
        log=open(HERE/'backend.log','a'); backend=subprocess.Popen([str(ROOT/'standalone-env/bin/python'),str(ROOT/'ComfyUI/main.py'),'--listen','127.0.0.1','--port','8189','--models-directory',str(SH/'models'),'--input-directory',str(SH/'input'),'--output-directory',str(SH/'output'),'--disable-api-nodes','--disable-all-custom-nodes'],stdout=log,stderr=log)
    @web.middleware
    async def local_only(request, handler):
        if request.host not in ('127.0.0.1:8190','localhost:8190'): return web.Response(status=403,text='Local access only')
        origin=request.headers.get('Origin')
        if origin and origin not in ('http://127.0.0.1:8190','http://localhost:8190'): return web.Response(status=403,text='Origin not permitted')
        return await handler(request)
    app=web.Application(client_max_size=30*1024*1024, middlewares=[local_only]); app.add_routes([web.get('/',index),web.get('/api/state',state),web.get('/api/gallery',gallery),web.post('/api/shutdown',shutdown),web.post('/api/create',submit),web.get('/api/history/{id}',history),web.get('/api/queue',queue),web.get('/api/progress/{id}',progress_status),web.get('/view',media)])
    asyncio.create_task(monitor()); runner=web.AppRunner(app); await runner.setup(); await web.TCPSite(runner,'127.0.0.1',8190).start();
    try: await asyncio.Event().wait()
    finally:
        if backend: backend.terminate()
if __name__=='__main__':
    try: asyncio.run(main())
    except KeyboardInterrupt: pass
