import asyncio, base64, json, glob, os
import websockets
D=os.getcwd()
names=sorted(f[:-4] for f in glob.glob("*.svg"))
jobs=[(n,f"{n}.svg",1024,1024) for n in names]
html='<body style="margin:0;background:#222;display:grid;grid-template-columns:repeat(3,340px);gap:12px;padding:12px">'+"".join(f'<img src="{n}.svg" style="width:340px;border-radius:50%">' for n in names)+'</body>'
open("sheet.html","w").write(html)
jobs.append(("sheet","sheet.html",1076,728))
async def main():
    async with websockets.connect("ws://127.0.0.1:9335/session", max_size=None) as s:
        n=0
        async def send(m,p):
            nonlocal n
            n+=1; mine=n
            await s.send(json.dumps({"id":mine,"method":m,"params":p}))
            while True:
                r=json.loads(await s.recv())
                if r.get("id")==mine:
                    if r.get("type")=="error": raise RuntimeError(r)
                    return r["result"]
        await send("session.new",{"capabilities":{}})
        try:
            for name,f,w,h in jobs:
                ctx=(await send("browsingContext.create",{"type":"tab"}))["context"]
                await send("browsingContext.setViewport",{"context":ctx,"viewport":{"width":w,"height":h},"devicePixelRatio":1})
                await send("browsingContext.navigate",{"context":ctx,"url":f"file://{D}/{f}","wait":"complete"})
                await asyncio.sleep(1)
                d=await send("browsingContext.captureScreenshot",{"context":ctx})
                open(f"{name}.png","wb").write(base64.b64decode(d["data"]))
                await send("browsingContext.close",{"context":ctx})
        finally:
            n+=1
            await s.send(json.dumps({"id":n,"method":"browser.close","params":{}}))
asyncio.run(main())
