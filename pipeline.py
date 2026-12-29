"""make <run_id> <base64 script> | decide <run_id> approve|reject
Script: one line per caption, optionally "scene|caption"."""
import sys, base64, re, shutil, subprocess, csv, datetime, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent; OUT=ROOT/"outputs"; W,H,FPS=1080,1920,24
REL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
def fail(m): print(m,file=sys.stderr); sys.exit(1)
def parse(text):
    rows=[]
    for line in text.splitlines():
        if not line.strip(): continue
        sc,sep,cap=line.partition("|")
        rows.append((sc.strip(),cap.strip()) if sep else ("plain",line.strip()))
    words=sum(len(c.split()) for _,c in rows)
    if not words: fail("Script is empty.")
    if words>150: fail(f"Script has {words} words; limit is 150 for a Short.")
    return rows
def picture(rid,n):
    """images/<run id>/1.jpg illustrates line 1; images/1.jpg is the manual fallback."""
    from PIL import Image, ImageOps
    for ext in ("png","jpg","jpeg","webp"):
        for f in (ROOT/"images"/rid/f"{n}.{ext}",ROOT/"images"/f"{n}.{ext}"):
            if not f.exists(): continue
            return ImageOps.fit(Image.open(f).convert("RGB"),(int(W*1.2),int(H*1.2)))
def camera(pic,k,p):
    from PIL import Image
    p=min(max(p,0),1); p=p*p*(3-2*p)
    z=1+.14*(p if k%2==0 else 1-p)
    cw,ch=pic.width/z,pic.height/z
    x=(pic.width-cw)*(.5+.3*(p-.5)*(1 if k%4<2 else -1)); y=(pic.height-ch)/2
    return pic.resize((W,H),Image.BILINEAR,box=(x,y,x+cw,y+ch))
def captions(d,V,cap,p):
    """Three words at a time; the spoken word is highlighted (timing estimated from word length)."""
    words=cap.upper().split(); total=sum(len(w)+2 for w in words); run=0; cur=len(words)-1
    for j,w in enumerate(words):
        run+=len(w)+2
        if p*total<run: cur=j; break
    start=cur//3*3; group=words[start:start+3]; size=92
    while size>50 and V.F(size).getlength(" ".join(group))>960: size-=4
    f=V.F(size); x=(W-f.getlength(" ".join(group)))/2
    for j,w in enumerate(group):
        d.text((x,1330),w,font=f,anchor="lm",fill=V.YEL if start+j==cur else V.WHITE,stroke_width=10,stroke_fill=(0,0,0))
        x+=f.getlength(w+" ")
def make(rid,b64):
    rows=parse(base64.b64decode(b64).decode("utf-8"))
    import numpy as np, soundfile as sf
    from kokoro_onnx import Kokoro
    from PIL import Image, ImageDraw
    import visuals as V
    for f in ("kokoro-v1.0.onnx","voices-v1.0.bin"):
        if not (ROOT/f).exists():
            urllib.request.urlretrieve(REL+f,str(ROOT/(f+".part"))); (ROOT/(f+".part")).rename(ROOT/f)
    k=Kokoro(str(ROOT/"kokoro-v1.0.onnx"),str(ROOT/"voices-v1.0.bin"))
    audio,T,t=[],[],0
    for sc,cap in rows:
        a,sr=k.create(cap,voice="am_michael",speed=1.1,lang="en-us")
        a=np.concatenate([a,np.zeros(int(sr*.12),dtype=a.dtype)]); audio.append(a)
        T.append((t,t+len(a)/sr,sc,cap)); t+=len(a)/sr
    pend=OUT/"pending"; pend.mkdir(parents=True,exist_ok=True)
    wav=pend/f"{rid}.wav"; mp4=pend/f"{rid}.mp4"; sf.write(wav,np.concatenate(audio),sr)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(mp4)],stdin=subprocess.PIPE)
    pics=[picture(rid,n) for n in range(1,len(T)+1)]
    i=0
    for n in range(int(t*FPS)):
        now=n/FPS
        while now>=T[i][1] and i<len(T)-1: i+=1
        a,b,sc,cap=T[i]; p=(now-a)/(b-a)
        def scene(k,q):
            if pics[k]: return camera(pics[k],k,q)
            im=Image.new("RGB",(W,H),(18,20,38)); V.draw(ImageDraw.Draw(im),T[k][2],q/.8,q*(T[k][1]-T[k][0])); return im
        im=scene(i,p)
        if i and now-a<.2: im=Image.blend(scene(i-1,1),im,max(0,(now-a)/.2))
        captions(ImageDraw.Draw(im),V,cap,p)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): fail("FFmpeg failed.")
    wav.unlink(); print(mp4)
def decide(rid,choice):
    if choice not in ("approve","reject"): fail("Choice must be approve or reject.")
    src=OUT/"pending"/f"{rid}.mp4"
    if not src.exists(): fail("No pending video for this run.")
    folder=OUT/("approved" if choice=="approve" else "rejected"); folder.mkdir(parents=True,exist_ok=True)
    shutil.move(str(src),folder/src.name)
    with open(OUT/"log.csv","a",newline="") as f: csv.writer(f).writerow([datetime.datetime.now().isoformat(timespec="seconds"),rid,choice])
    print(folder/src.name)
if __name__=="__main__":
    cmd,rid,arg=(sys.argv+["","",""])[1:4]
    if not re.fullmatch(r"[A-Za-z0-9_-]+",rid): fail("Bad run id.")
    {"make":make,"decide":decide}.get(cmd,lambda *_:fail("Unknown command."))(rid,arg)
