import asyncio, base64, json, sys
import websockets

JOBS = [("banner",1280,720),("description",640,360),("av_a",640,640),("av_b",640,640),("av_c",640,640),("av_d",640,640)]

async def main():
    async with websockets.connect("ws://127.0.0.1:9335/session", max_size=None) as s:
        n = 0
        async def send(method, params):
            nonlocal n
            n += 1
            mine = n
            await s.send(json.dumps({"id": mine, "method": method, "params": params}))
            while True:
                m = json.loads(await s.recv())
                if m.get("id") == mine:
                    if m.get("type") == "error":
                        raise RuntimeError(m)
                    return m["result"]
        await send("session.new", {"capabilities": {}})
        try:
            for name, w, h in JOBS:
                ctx = (await send("browsingContext.create", {"type": "tab"}))["context"]
                await send("browsingContext.setViewport", {"context": ctx, "viewport": {"width": w, "height": h}, "devicePixelRatio": 1})
                await send("browsingContext.navigate", {"context": ctx, "url": f"file:///home/maksim/trainy-welcome/{name}.html", "wait": "complete"})
                await asyncio.sleep(1.5)
                d = await send("browsingContext.captureScreenshot", {"context": ctx})
                open(f"/tmp/welcome/{name}.png", "wb").write(base64.b64decode(d["data"]))
                await send("browsingContext.close", {"context": ctx})
        finally:
            n += 1
            await s.send(json.dumps({"id": n, "method": "browser.close", "params": {}}))
            await asyncio.sleep(3)

asyncio.run(main())
