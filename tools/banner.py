"""Draw the profile banner (profile/media/universe-{light,dark}.gif): the wordmark, one line, and the characters
standing in a row, waving one after another from Pip outward.

    DOTBUDDY_SRC=<dot-buddy checkout, built> CHARACTERS_SRC=<characters checkout> uv run --with pillow python tools/banner.py
"""
import os, sys, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
KIT=Path(os.environ['CHARACTERS_SRC'])/'design'; APP=Path(os.environ['DOTBUDDY_SRC'])
sys.path.insert(0,str(KIT/'tools')); import brand as B
from glyphs import CAP
PX=5; GW,GH=320,100; W,H=GW*PX,GH*PX; F=26
LINE='Small tools with friendly faces, for people who build software.'; OUT=Path(__file__).resolve().parents[1]/'profile/media'
CAST=['cloud','mandu','nuttle','acorn','pip','sprout','ghost','candle','pebble']
THEMES={
 'light':dict(bg='#fbfaf7',word='#1f3554',shadow='#8fd0ff',text='#4d5d72',ground='#f1eee6',edge='#dcd6c6',dot='#cfd9e6',halo=None),
 'dark': dict(bg='#131c29',word='#eef1f6',shadow='#33618f',text='#a9b4c4',ground='#1b2636',edge='#2b3b52',dot='#3a4d68',halo=None)}
rgb=B.rgb
def strip(p):
    im=Image.open(p).convert('RGBA'); return [im.crop((i*F,0,i*F+F,F)) for i in range(im.width//F)]
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable,'-I',str(APP/'charas/chars.py'),td],check=True,stdout=subprocess.DEVNULL)
    S={}
    for c in CAST:
        d=Path(td)/c if (Path(td)/c).exists() else KIT.parent/'packs'/c
        S[c]={m:strip(d/f'{m}.png') for m in ('idle','blink','wave','cheer') if (d/f'{m}.png').exists()}
def halo(im,c):
    o=Image.new('RGBA',(F+2,F+2)); a=im.getchannel('A').point(lambda v:255 if v>=128 else 0)
    s=Image.new('RGBA',im.size,c+(255,))
    for dx in (0,1,2):
        for dy in (0,1,2): o.paste(s,(dx,dy),a)
    o.paste(im,(1,1),a); return o
N=36; FPS=8                                   # 4.5 s loop: each waves for 4 frames, three frames after its neighbour
def scene(t,n):
    im=Image.new('RGB',(W,H),rgb(t['bg'])); d=ImageDraw.Draw(im); d.fontmode='1'
    gy=GH-13
    for x,y in ((18,14),(47,30),(30,52),(66,9),(262,12),(290,26),(246,40),(303,50),(12,36),(281,56)):
        d.rectangle((x*PX,y*PX,x*PX+PX-1,y*PX+PX-1),fill=rgb(t['dot']))
    d.rectangle((0,gy*PX,W,H),fill=rgb(t['ground'])); d.rectangle((0,gy*PX,W,gy*PX+PX-1),fill=rgb(t['edge']))
    cells,tw=B.word('Dot Buddy'); k=2*PX; x0=(W-tw*k)//2; y0=11*PX
    for c,o in ((t['shadow'],1),(t['word'],0)):
        for x,y in cells:
            X,Y=x0+(x+o)*k,y0+(y+o)*k; d.rectangle((X,Y,X+k-1,Y+k-1),fill=rgb(c))
    f=ImageFont.truetype(str(APP/'bin/fonts/Galmuri11.ttf'),36)
    d.text((W//2,y0+(CAP+6)*k+10),LINE,font=f,fill=rgb(t['text']),anchor='mm')
    step=GW/len(CAST)
    for i,c in enumerate(CAST):
        s=S[c]; order=abs(i-4)                # Pip in the middle starts, the wave runs outward
        a=n-2-order*4
        fr=s['wave'][a//2%len(s['wave'])] if 0<=a<12 else s['blink'][0] if 'blink' in s and n==(27+i*2)%N and not 0<=a<12 else s['idle'][(n//6+i)%len(s['idle'])]
        off=0
        if t['halo']: fr=halo(fr,rgb(t['halo'])); off=1
        x=round(step*i+(step-F)/2)-off; y=gy-F-off+1
        big=fr.resize((fr.width*PX,fr.height*PX),Image.NEAREST); im.paste(big,(x*PX,y*PX),big)
    return im
for name,t in THEMES.items():
    fr=[scene(t,n) for n in range(N)]
    cols={}
    for im in fr:
        for _,c in im.getcolors(1<<20): cols.setdefault(c,len(cols))
    assert len(cols)<=256,len(cols)
    pal=Image.new('P',(1,1)); pal.putpalette(([v for c in cols for v in c]+[0]*768)[:768])
    q=[im.quantize(palette=pal,dither=0) for im in fr]
    p=OUT/f'universe-{name}.gif'; q[0].save(p,save_all=True,append_images=q[1:],duration=1000//FPS,loop=0,optimize=False)
    print(p,p.stat().st_size,len(cols))
