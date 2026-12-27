"""Read public model directory metadata, without making inference calls."""
import requests
seen=set()
for term in ("image-to-video","wan2.2","wan2-2","LTX-video","wan-i2v","RIFE","frame-interpolation","stable-video-diffusion","i2v"):
    try:
        results=requests.get("https://huggingface.co/api/spaces",params={"search":term,"expand":["runtime","host","sdk"],"limit":100,"sort":"likes","direction":-1},timeout=10).json()
        if not isinstance(results,list):print("Directory unavailable",term);continue
        print("Catalog",term,len(results),list(results[0]) if results else "")
        for row in results:
            runtime=row.get("runtime") or {}
            hw=(runtime.get("hardware") or {}).get("current")
            if row["id"] in seen or not hw or hw.startswith(("cpu","zero")) or runtime.get("stage")!="RUNNING":continue
            seen.add(row["id"])
            print("Dedicated",row["id"],hw,row.get("sdk"))
    except Exception as exc:print(type(exc).__name__)
