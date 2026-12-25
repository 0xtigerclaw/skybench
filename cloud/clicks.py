"""Tests how well each open model points at buttons in a 1280x800 picture: on a 0-1000 grid, and in pixels.
Needs Pillow and the Nebius key saved with agents/save-key.sh."""
import base64,io,json,re,subprocess,time,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
key=subprocess.run(['security','find-generic-password','-s','skybench-nebius','-w'],capture_output=True,text=True).stdout.strip()
W,H=1280,800
T={'Home':(60,40),'Reports':(420,95),'Settings':(1190,40),'Phone':(300,260),'Employer':(840,330),'City':(1120,480),'Delete':(180,610),'Save draft':(700,740)}
im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im); f=ImageFont.load_default(16)
for n,(x,y) in T.items():
    d.rounded_rectangle((x-48,y-16,x+48,y+16),6,outline='#345',fill='#e8eef5',width=2); d.text((x,y),n,fill='#111',font=f,anchor='mm')
b=io.BytesIO(); im.save(b,'PNG'); url='data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
ms=['zai-org/GLM-5.3-Flash','nvidia/Nemotron-3.5-Super-VL','thinkingmachines/Inkling-2-Small','deepseek-ai/DeepSeek-V4.1-Flash-1017','Qwen/Qwen3.8-27B','meta-models/muse-spark-open','zai-org/GLM-5.4','moonshotai/Kimi-K3.1-Pro']
SP={'grid':'Give x and y from 0 to 1000 across the picture, whatever its size (0,0 is top left, 1000,1000 is bottom right).','pixels':f'Give x and y in pixels. The picture is {W} wide and {H} high.'}
def go(a):
    m,s=a
    q=f'This is a screenshot. Give the centre of each of these buttons: {", ".join(T)}. {SP[s]} Reply only with JSON like {{"Home":[x,y],...}}'
    body={'model':m,'max_tokens':12000,'messages':[{'role':'user','content':[{'type':'image_url','image_url':{'url':url}},{'type':'text','text':q}]}]}
    r=urllib.request.Request('https://api.tokenfactory.nebius.com/v1/chat/completions',json.dumps(body).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json','User-Agent':'curl/8'})
    try:
        c=json.load(urllib.request.urlopen(r,timeout=100))['choices'][0]['message'].get('content') or ''
        g=json.loads(re.search(r'\{.*\}',c,re.S)[0]); hit=0; off=[]
        for n,(x,y) in T.items():
            px,py=g[n][:2]
            if s=='grid': px,py=px*W/1000,py*H/1000
            hit+=abs(px-x)<=48 and abs(py-y)<=16; off.append((round(px-x),round(py-y)))
        return m,s,f'{hit}/8',off
    except Exception as e: return m,s,'ERR',repr(e)[:120]
with ThreadPoolExecutor(16) as p:
    for l in p.map(go,[(m,s) for m in ms for s in SP]): print(*l)
