"""Telegram-controlled flow: topic -> script -> images -> video -> approval.
Run: py -3.12 bot.py   |   first-time setup: py -3.12 bot.py chatid"""
import sys, json, time, base64, shutil, socket, datetime
from pathlib import Path
import requests
import pipeline as P
ROOT=P.ROOT; CFG=json.loads((ROOT/"config.json").read_text(encoding="utf-8-sig"))
TG=CFG.get("telegram_url","https://api.telegram.org")+"/bot"+CFG["telegram_token"]
GEM=CFG.get("gemini_url","https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent")
CF=CFG.get("cloudflare_url","https://api.cloudflare.com/client/v4")
offset=0
def tg(method,files=None,**data):
    r=requests.post(f"{TG}/{method}",data=data,files=files,timeout=180)
    if not r.ok: raise RuntimeError(f"Telegram {method} failed: {r.status_code}")
    return r.json()["result"]
def say(text): tg("sendMessage",chat_id=CFG["chat_id"],text=text[:4000])
def send(method,field,path,caption=""):
    with open(path,"rb") as f: tg(method,files={field:f},chat_id=CFG["chat_id"],caption=caption)
def updates(wait=50):
    global offset
    try: res=tg("getUpdates",offset=offset,timeout=wait)
    except (requests.RequestException,RuntimeError): time.sleep(5); return []
    if res: offset=res[-1]["update_id"]+1
    return [u["message"] for u in res if "message" in u]
def reply():
    """Next message from the owner only."""
    queue=reply.queue
    while True:
        while queue:
            m=queue.pop(0)
            if str(m["chat"]["id"])==str(CFG["chat_id"]): return m
        queue.extend(updates())
reply.queue=[]
def answer(): return reply().get("text","").strip()
def write_script(topic):
    prompt=("Write a 30-second medical education YouTube Short for a general US, UK, Canada and Europe audience. "
      f"Topic: {topic}\nRules: 60-80 words. Punchy second-person hook. Accurate mainstream guidance only. "
      "Say when to call emergency services if relevant. No drug doses beyond standard public first aid. "
      "Output only the script: 6 to 8 short lines, one caption per line, no headings or markdown.")
    for attempt in range(3):
        r=requests.post(GEM,headers={"x-goog-api-key":CFG["gemini_key"]},json={"contents":[{"parts":[{"text":prompt}]}]},timeout=90)
        if r.ok: return "".join(p.get("text","") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
        time.sleep(10)
    raise RuntimeError(f"Gemini failed: {r.status_code}")
def make_image(topic,line,path):
    prompt=("Cinematic 3D animated medical illustration, dramatic lighting, subject centred, anatomically accurate, "
      f"no text, no letters, no logos. Video about {topic}. Scene: {line}")
    r=requests.post(f"{CF}/accounts/{CFG['cloudflare_account_id']}/ai/run/@cf/black-forest-labs/flux-1-schnell",
      headers={"Authorization":"Bearer "+CFG["cloudflare_token"]},json={"prompt":prompt[:2000],"steps":4},timeout=180)
    if not r.ok: raise RuntimeError(f"Image generation failed: {r.status_code}")
    path.write_bytes(base64.b64decode(r.json()["result"]["image"]))
def get_photo(path):
    while True:
        m=reply()
        pics=m.get("photo"); doc=m.get("document")
        fid=pics[-1]["file_id"] if pics else doc["file_id"] if doc and doc.get("mime_type","").startswith("image/") else None
        if fid: break
        if m.get("text","").lower()=="stop": raise KeyboardInterrupt
        say("Send a picture, or 'stop'.")
    info=tg("getFile",file_id=fid)
    url=CFG.get("telegram_url","https://api.telegram.org")+f"/file/bot{CFG['telegram_token']}/{info['file_path']}"
    path.write_bytes(requests.get(url,timeout=120).content)
def images(topic,lines):
    folder=ROOT/"images"; shutil.rmtree(folder,ignore_errors=True); folder.mkdir()
    auto=bool(CFG.get("cloudflare_token"))
    for n,line in enumerate(lines,1):
        path=folder/f"{n}.jpg"
        if auto:
            make_image(topic,line,path); send("sendPhoto","photo",path,f"{n}. {line}")
        else:
            say(f"ADD IMAGE {n} of {len(lines)}: send me a picture for:\n{line}"); get_photo(path)
    while True:
        say("Check the pictures. Reply: ok, redo 2 (new picture 2), replace 2 (you send one), or stop.")
        a=answer().lower().split()
        if a==["ok"]: return
        if a==["stop"]: raise KeyboardInterrupt
        if len(a)==2 and a[1].isdigit() and 1<=int(a[1])<=len(lines):
            n=int(a[1]); path=folder/f"{n}.jpg"
            if a[0]=="replace": say("Send the new picture."); get_photo(path)
            elif a[0]=="redo" and auto: make_image(topic,lines[n-1],path); send("sendPhoto","photo",path,f"{n}. {lines[n-1]}")
def run():
    while updates(0): pass   # ignore old messages
    topics=ROOT/"topics.txt"
    queue=[t for t in topics.read_text(encoding="utf-8-sig").splitlines() if t.strip()] if topics.exists() else []
    say("Time for a new video. Reply go to start, or skip.")
    if answer().lower()!="go": say("Skipped for today."); return
    if queue: topic=queue[0]
    else: say("Your topic list is empty. Send me a topic."); topic=answer()
    script=write_script(topic)
    while True:
        say(f"Topic: {topic}\n\n{script}\n\nCheck the facts. Reply ok, new, stop, or send your edited script.")
        a=answer()
        if a.lower()=="ok": break
        if a.lower()=="stop": raise KeyboardInterrupt
        if a.lower()=="new": script=write_script(topic)
        elif "\n" in a: script=a
    rows=P.parse(script)
    images(topic,[c for _,c in rows])
    say("Making the video...")
    rid=datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    P.make(rid,base64.b64encode(script.encode()).decode())
    video=P.OUT/"pending"/f"{rid}.mp4"
    send("sendVideo","video",video,"Watch, then reply approve or reject.")
    while (a:=answer().lower()) not in ("approve","reject"): say("Reply approve or reject.")
    P.decide(rid,a)
    if queue and topic==queue[0]: topics.write_text("\n".join(queue[1:]),encoding="utf-8")
    say("Approved. Now post it to YouTube and Facebook." if a=="approve" else "Rejected and saved.")
def main():
    if sys.argv[1:]==["chatid"]:
        ms=updates(0)
        print(ms[-1]["chat"]["id"] if ms else "Send your bot a message first, then run this again."); return
    lock=socket.socket()
    try: lock.bind(("127.0.0.1",47655))
    except OSError: print("Already running."); return
    done=ROOT/"last_run.txt"; today=datetime.date.today().isoformat()
    if "--scheduled" in sys.argv and done.exists() and done.read_text()==today: print("Already done today."); return
    try: run()
    except KeyboardInterrupt: say("Stopped.")
    except SystemExit: say("The script or video step failed. Check the script length (150 words max).")
    except Exception as e:
        say("Error: "+(str(e) if isinstance(e,RuntimeError) else type(e).__name__)); raise SystemExit(1)
    done.write_text(today)
if __name__=="__main__": main()
