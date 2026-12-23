"""Monta UM vídeo no estilo realista: cenas de banco (Pexels) + foto real do produto + voz.

Uso:  python robo/realista/montar.py ROTEIRO.json PASTA
PASTA precisa ter cenas/<id>.mp4 e fotos/<foto>. Saem PASTA/realista-<n>.mp4 e PASTA/f<n>.jpg
(folha com 7 quadros para conferir). Formato do roteiro e regras: LEIAME.md nesta pasta.
"""
import asyncio,edge_tts,json,subprocess,sys,os,urllib.request,wave,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
v=json.load(open(sys.argv[1],encoding='utf8')); n=str(v['n'])
R=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fontes').replace(os.sep,'/')+'/'
if not os.path.exists(R+'Inter.ttf'):
    os.makedirs(R,exist_ok=True); urllib.request.urlretrieve('https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf',R+'Inter.ttf')
os.chdir(sys.argv[2])
assert len(v['voz'])==6 and len(v['txt'])==5 and len(v['segs'])==6,'precisa de 6 falas, 5 textos e 6 cenas'
assert v['modo'] in('branco','cena') and (v['modo']=='cena' or v.get('cor')),'modo branco precisa de "cor"'
for s in v['segs']:
    a=f"cenas/{s['cena']}.mp4" if 'cena' in s else 'fotos/'+s.get('foto',v['foto']); assert os.path.exists(a),'falta '+a
W,H,SR,FPS=1080,1920,44100,30; O=f't{n}/'; os.makedirs(O,exist_ok=True)
rng=np.random.default_rng(7)   # música calma feita aqui mesmo, sem direitos de terceiros
def X(d): return np.arange(int(SR*d))/SR
def lp(s,a): k=np.exp(-np.arange(200)*a); return np.convolve(s,k/k.sum())[:len(s)]
def add(A,t,s,v=1):
    i=int(t*SR)
    if 0<=i<len(A): s=s[:len(A)-i]; A[i:i+len(s)]+=s*v
bum=lambda f0,f1,d,q:(lambda x:np.sin(2*np.pi*(f0*x+(f1-f0)/q*(1-np.exp(-x*q))))*np.exp(-x*d))(X(.4))
def lofi(DUR):
    A=np.zeros(int(SR*DUR)+SR); B=60/84
    ac=[(174.6,220,261.6,329.6),(164.8,196,246.9,293.7),(146.8,174.6,220,261.6),(130.8,164.8,196,246.9)]
    mel=[(0,659),(1.5,587),(2.5,523),(4,493.9),(6.5,440),(8,523),(9.5,440),(11,392),(12,493.9),(14,392)]
    for b in range(int(DUR/B)+1):
        t=b*B
        if b%4==0:
            x=X(B*4.1); tr=1+.12*np.sin(2*np.pi*4.5*x)
            for i,f in enumerate(ac[(b//4)%4]): add(A,t+i*.018,(np.sin(2*np.pi*f*x)+.25*np.sin(4*np.pi*f*x)*np.exp(-x*4))*np.exp(-x*.8)*tr*np.minimum(1,x*60),.085)
            f=ac[(b//4)%4][0]/2; x=X(B*2); add(A,t,np.sin(2*np.pi*f*x)*np.exp(-x*1.2)*np.minimum(1,x*80),.3)
        if b%4 in(0,2): add(A,t,bum(48,120,11,30),.5)
        if b%4==2: add(A,t+B*.66,bum(48,120,11,30),.32)
        if b%2==1: x=X(.18); add(A,t+.012,lp(rng.uniform(-1,1,len(x)),.45)*np.exp(-x*22),.55)
        for h in(0,.62): x=X(.05); r=rng.uniform(-1,1,len(x)); add(A,t+h*B,(r-lp(r,.5))*np.exp(-x*95),.05)
    for q,f in mel: x=X(1); add(A,q*B,np.sin(2*np.pi*f*x+.6*np.sin(4*np.pi*f*x)*np.exp(-x*9))*np.exp(-x*4)*np.minimum(1,x*200),.09)
    return lp(A,.55)*1.15+.004*rng.uniform(-1,1,len(A))
F=v['voz']+["Comenta EU QUERO, que eu te mando o link!"]
def run(*a): subprocess.run(['ffmpeg','-y','-v','error',*a],check=True)
out=np.zeros(SR*40); t=.2; T=[]
for i,x in enumerate(F):
    m=f'{O}v{i}.mp3'; old=f'{O}v{i}.txt'
    if not os.path.exists(m) or open(old,encoding='utf8').read()!=x:
        for k in range(4):
            try: asyncio.run(edge_tts.Communicate(x,"pt-BR-FranciscaNeural",rate="+12%").save(m)); break
            except Exception:
                if k==3: raise
        open(old,'w',encoding='utf8').write(x)
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',m,'-f','s16le','-ac','1','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.int16)/32768
    nz=np.nonzero(np.abs(a)>.012)[0]; a=a[max(0,nz[0]-800):nz[-1]+2000]; a=a/np.abs(a).max()*.85
    j=int(t*SR); out[j:j+len(a)]+=a; T.append(t); t+=len(a)/SR+(.08 if x.endswith(',') else .2)
DUR=round(t+.7,1); cut=[0]+[round((x-.1)*FPS)/FPS for x in T[1:6]]+[DUR]; print(n,DUR,[round(c,2) for c in cut],round(T[6],2))
N=int(SR*DUR); vz=out[:N]; mus=lofi(DUR+1)[:N]; mus=mus/np.sqrt((mus**2).mean())*.12
k=int(SR*.12); env=np.convolve(np.abs(vz),np.ones(k)/k,'same'); a=mus*(1-.55*np.clip(env/.06,0,1))+vz
f=int(SR*.4); a[-f:]*=np.linspace(1,0,f); a=np.tanh(a*1.2); a*=.84/np.abs(a).max()
with wave.open(O+'som.wav','w') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a*32767).astype('<i2').tobytes())
S=1.25; SW,SH=int(W*S),int(H*S)
def quadro(arq,crop,larg,cy,cx=.5):
    l,tp,r,b=crop; foto=Image.open('fotos/'+arq).convert('RGB'); fw,fh=foto.size; p=foto.crop((int(l*fw),int(tp*fh),int(r*fw),int(b*fh))); w=int(larg*S); h=int(w*p.height/p.width)
    p=p.resize((w,h),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,45,2)); x=int(SW/2-cx*w); y=int(cy*S-h/2)
    if v['modo']=='branco':   # foto de estudio: multiplica sobre fundo claro
        yy,xx=np.mgrid[0:SH,0:SW]; q=np.clip(np.hypot((xx-SW/2)/SW,(yy-cy*S)/SH)*1.3,0,1)[...,None]
        bg=Image.fromarray((np.array([255,255,255])*(1-q)+np.array(v['cor'])*q).astype('uint8')); lay=Image.new('RGB',(SW,SH),'white'); lay.paste(p.point(lambda q:min(255,int(q*255/242))),(x,y)); return ImageChops.multiply(bg,lay)
    s=max(SW/fw,SH/fh)*1.05; bg=foto.resize((int(fw*s),int(fh*s))); bg=bg.crop(((bg.width-SW)//2,(bg.height-SH)//2,(bg.width-SW)//2+SW,(bg.height-SH)//2+SH)).filter(ImageFilter.GaussianBlur(45)); bg=Image.blend(bg,Image.new('RGB',bg.size,(20,20,25)),.25)
    m=Image.new('L',(w,h),255); fe=int(60*S); ar=np.ones((h,w)); 
    if y>0 or y+h<SH:
        r1=np.clip(np.minimum(np.arange(h),np.arange(h)[::-1])/fe,0,1); ar*=r1[:,None]
    bg.paste(p,(x,y),Image.fromarray((ar*255).astype('uint8'))); return bg
def prod(nome,d,arq,crop,larg,cy,zoom=1.1,cx=.5):
    im=quadro(arq,crop,larg,cy,cx); q=round(d*FPS); pr=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',nome],stdin=subprocess.PIPE)
    for i in range(q):
        e=1-(1-min(1,i/11))**3; z=1+(zoom-1)*(i/q)+.05*(1-e); bw,bh=SW/z,SH/z; cyy=min(max(cy*S-bh*cy/H,0),SH-bh); x0=(SW-bw)/2
        pr.stdin.write(im.resize((W,H),Image.BICUBIC,box=(x0,cyy,x0+bw,cyy+bh)).tobytes())
    pr.stdin.close(); assert pr.wait()==0
for i,s in enumerate(v['segs']):
    d=round(cut[i+1]-cut[i],4); nome=f'{O}c{i}.mp4'
    if 'cena' not in s: prod(nome,d,s.get('foto',v['foto']),s.get('corte',[0,0,1,1]),s['largura'],s['y'],s.get('zoom',1.1),s.get('x',.5))
    else:
        vf=(s['filtro']+',' if s.get('filtro') else '')+f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS},setsar=1,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
        run('-ss',str(s.get('inicio',0)),'-i',f"cenas/{s['cena']}.mp4",'-t',str(d+.1),'-an','-vf',vf,'-frames:v',str(round(d*FPS)),'-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',nome)
open(O+'l.txt','w').write(''.join(f"file 'c{i}.mp4'\n" for i in range(6)))
def txt(nome,linhas,y,tam,fundo=None,cor='white'):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im); ft=ImageFont.truetype(R+'Inter.ttf',tam); ft.set_variation_by_axes([28,700])
    for i,l in enumerate(linhas):
        tw=d.textlength(l,font=ft); x=(W-tw)/2; yy=y+i*tam*1.35
        assert tw<W-90,(l,tw)
        if fundo: d.rounded_rectangle((x-28,yy-10,x+tw+28,yy+tam*1.22),22,fill=fundo)
        d.text((x,yy),l,font=ft,fill=cor,stroke_width=0 if fundo else 5,stroke_fill=(0,0,0,230))
    im.save(nome)
Y=(255,214,0,255);K=(20,20,20,255);P=(0,0,0,170); c=cut
C=[(v['txt'][i],1330 if i==0 else 1420,66,P if i else None,'white',c[i],c[i+1]) for i in range(5)]
C+=[([v['preco']],225,112,Y,K,c[5],DUR),([v['sub']],400,44,P,'white',c[5],DUR),(['Comenta EU QUERO',f'que eu mando o link (nº {n})'],1530,54,P,'white',T[6]-.1,DUR),([v.get('aviso','Imagens ilustrativas · #publi')],150,30,None,'white',0,DUR)]
ins=[]; fc='[0:v]null[b0]'
for i,(l,y,s_,fu,co,x,z) in enumerate(C):
    txt(f'{O}x{i}.png',l,y,s_,fu,co); ins+=['-i',f'{O}x{i}.png']; fc+=f";[b{i}][{i+1}:v]overlay=enable='between(t,{x},{z-.01})'[b{i+1}]"
q=len(C); saida=f'realista-{n}.mp4'
run('-f','concat','-i',O+'l.txt',*ins,'-i',O+'som.wav','-filter_complex',fc,'-map',f'[b{q}]','-map',f'{q+1}:a','-t',str(DUR),'-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-maxrate','4300k','-bufsize','8M','-c:a','aac','-b:a','160k','-movflags','+faststart',saida)
o=Image.new('RGB',(2100,534))
for i,s in enumerate([(cut[i]+cut[i+1])/2 for i in range(5)]+[cut[5]+1,DUR-.6]):
    run('-ss',str(s),'-i',saida,'-frames:v','1','-vf','scale=300:-2',f'{O}q{i}.png'); o.paste(Image.open(f'{O}q{i}.png'),(i*300,0))
o.save(f'f{n}.jpg'); print('pronto:',os.path.abspath(saida))
