"""Use an encrypted Browserbase context with normal Google sign-in."""
import os, time, json, subprocess, sys, re
import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from urllib.parse import urlparse

KEY=os.environ["BROWSERBASE_API_KEY"]
CONTEXT=os.environ["BROWSERBASE_CONTEXT_ID"]
MODE=os.getenv("FLOW_MODE","login")
PROJECT="https://flow.google.com/project/b9c0b110-5dee-4a95-8338-96d01c86ad20"
PROMPTS=[
    "Immediate explosive boxing entry: three lightning-fast body hooks, elbow slip, wrist trap, shoulder throw counter. Finish mid-motion as the red-haired fighter rolls low across the floor.",
    "Continue precisely from the rolling body pose and existing momentum in the first frame. Low scissor sweep, handspring dodge, spinning heel kick into forearm block, then the teal fighter launches upward.",
    "Continue the exact upward jump and screen positions from the reference frame. Rapid aerial exchange with flying knee, double kick, air parry, wall rebound and diving axe kick. End on impact at ground level with dust still moving.",
    "Continue from the impact and falling rubble in the reference. Lightning blade feint, rapid diagonal dash, three projectile deflections with fiery palm strikes, duck under an energy arc. End as the cyan fighter lunges.",
    "Continue the exact cyan lunge in the starting frame. Fire spiral counter, a rapid exchange of close-range elbows and knees, a rising flame strike into a cyan shield, explosive shockwave, then both fighters land and hold their positions.",
]
def open_session():
    response=requests.post("https://api.browserbase.com/v1/sessions",headers={"X-BB-API-Key":KEY},json={"timeout":840,"browserSettings":{"context":{"id":CONTEXT,"persist":True},"recordSession":False,"logSession":False,"solveCaptchas":False}},timeout=45)
    if not response.ok:
        raise RuntimeError(f"Browserbase session creation failed (HTTP {response.status_code})")
    session=response.json()
    print(f"Browserbase session: https://www.browserbase.com/sessions/{session['id']}",flush=True)
    return session
def exact(page,role,name):
    return page.get_by_role(role,name=name,exact=True)
def check_account(page):
    import re
    print("Project loaded",page.url.startswith("https://flow.google.com/"),flush=True)
    panel=page.get_by_role("button",name="Close account panel",exact=True)
    if not panel.count():
        account=page.get_by_role("button",name=re.compile(r"Google Account:",re.I)).filter(visible=True)
        if not account.count():account=page.get_by_role("button",name="Account details",exact=True).filter(visible=True)
        account.first.wait_for(timeout=20000)
        print("Account control visible",flush=True)
        account.first.click(timeout=15000)
    print("Reading account panel",flush=True)
    expected="dipanmajumdar2005@gmail.com"
    deadline=time.monotonic()+25
    while time.monotonic()<deadline:
        texts=[]
        for frame in page.frames:
            try:
                body=frame.locator("body")
                texts.append(body.inner_text(timeout=1500))
                texts.append(body.aria_snapshot(timeout=1500))
            except Exception:pass
        text="\n".join(texts)
        matches=re.findall(r"([\d,]+)\s+(?:Google Flow|AI|Flow) credits",text,re.I)
        if expected.lower() in text.lower() and matches:break
        time.sleep(2)
    else:
        print("Account panel check: intended email visible",expected.lower() in text.lower(),"credit label visible",bool(matches),flush=True)
        raise RuntimeError("Could not verify intended account and Flow credits")
    if int(matches[0].replace(",",""))<10*(5-int(os.getenv("FLOW_RESUME_COUNT","0"))):
        raise RuntimeError("Insufficient included Flow credits")
    close=page.get_by_role("button",name=re.compile("Close account panel|^Close$",re.I))
    if close.count():close.first.click(timeout=10000)
    else:page.keyboard.press("Escape")
    print("Verified intended Google account and sufficient Flow credits",flush=True)
def choose_reference(page, title):
    start=exact(page,"button","Start")
    if not start.count():
        exact(page,"button","Clear prompt").click(timeout=10000)
    start.click(timeout=15000)
    print("Selecting reference",title,flush=True)
    page.get_by_role("option",name=title,exact=True).first.click(timeout=15000)
    add=exact(page,"button","Add to prompt")
    if add.count():add.click(timeout=15000)
    page.get_by_role("heading",name="Select a frame image").wait_for(state="hidden",timeout=15000)
    print("Reference selected and applied",flush=True)

def export_shot(page, urls, index):
    direct_share=exact(page,"button","Share").filter(visible=True)
    if direct_share.count():
        direct_share.first.click(timeout=15000)
    else:
        exact(page,"button","More options").click()
        page.get_by_text("Share media",exact=True).click()
    print(f"Opened export for shot {index}",flush=True)
    switch=page.get_by_role("switch",name="Include inputs")
    if switch.get_attribute("aria-checked")=="true":switch.click()
    page.context.grant_permissions(["clipboard-read","clipboard-write"],origin="https://flow.google.com")
    exact(page,"button","Copy link").click()
    print(f"Requested share link for shot {index}",flush=True)
    page.get_by_text("Share link copied",exact=True).wait_for(timeout=45000)
    share=page.evaluate("navigator.clipboard.readText()")
    print(f"Share confirmation received for shot {index}",flush=True)
    close=exact(page,"button","Close share dialog")
    if close.count():close.click()
    if not share.startswith("https://flow.google.com/shared/video/"):raise RuntimeError("Flow share export unavailable")
    public=page.context.new_page()
    public.goto(share,wait_until="domcontentloaded",timeout=45000)
    print(f"Loaded share page for shot {index}",flush=True)
    public.locator("video").wait_for(state="attached",timeout=30000)
    public.wait_for_function("document.querySelector('video')?.currentSrc?.startsWith('https://flow-content.google/')",timeout=30000)
    url=public.locator("video").evaluate("(v)=>v.currentSrc")
    if urlparse(url).hostname!="flow-content.google" or url in urls:raise RuntimeError("Invalid or duplicate Flow export")
    urls.append(url)
    public.close()
    print(f"Collected fresh export for shot {index}",flush=True)

def save_end_frame(page, index):
    video=page.locator("video").filter(visible=True).first
    page.wait_for_function("document.querySelector('video')?.readyState >= 2",timeout=30000)
    # Scrub the actual editor timeline just before the 8-second boundary.
    # Clicking the timeline updates the editor's playhead used by Save frame.
    label=page.get_by_text("08",exact=True).filter(visible=True).first
    label.scroll_into_view_if_needed(timeout=10000)
    box=label.bounding_box()
    page.mouse.click(box["x"]+box["width"]/2-2,box["y"]+box["height"]/2)
    page.wait_for_function("document.querySelector('video')?.currentTime > 7.5 && document.querySelector('video')?.currentTime < 8",timeout=12000)
    page.wait_for_function("!document.querySelector('video')?.seeking",timeout=12000)
    timestamp=video.evaluate("(v)=>v.currentTime")
    save=exact(page,"button","Save frame")
    save.wait_for(state="visible",timeout=15000)
    save.click(timeout=15000)
    page.get_by_text("Frame saved",exact=True).wait_for(timeout=30000)
    # Newest assets are at the front of the editor strip.
    saved=page.get_by_role("button",name=re.compile("^Saved frame from ")).first
    saved.wait_for(timeout=15000)
    title=saved.locator("img").get_attribute("alt")
    if not title or not title.startswith("Saved frame from "):
        title=saved.get_attribute("aria-label") or saved.inner_text()
    if not title.startswith("Saved frame from "):raise RuntimeError("Saved continuation frame title missing")
    print(f"Saved closing frame for shot {index} at {timestamp:.3f}s",flush=True)
    return title,timestamp

def generate(page):
    page.goto(PROJECT,wait_until="domcontentloaded",timeout=45000)
    agent_settings=page.get_by_role("button",name="Agent settings",exact=True)
    if agent_settings.count():
        close_agent=exact(page,"button","Close").filter(visible=True)
        if close_agent.count():close_agent.first.click(timeout=15000)
        toggle=exact(page,"button","Flow Agent")
        if toggle.count() and toggle.first.get_attribute("aria-pressed")=="true":
            toggle.first.click(timeout=15000)
    check_account(page)
    print("Opening generation settings",flush=True)
    exact(page,"button","Settings trigger").click(timeout=15000)
    page.get_by_role("radio",name="Video",exact=True).click()
    page.get_by_role("radio",name="Frames",exact=True).click()
    page.get_by_role("radio",name="x1",exact=True).click()
    exact(page,"button","Select model family").click()
    page.get_by_text("Veo 3.1 - Lite",exact=True).last.click()
    page.get_by_role("link",name="10 credits",exact=True).wait_for(timeout=10000)
    exact(page,"button","Settings trigger").click()
    print("Verified Veo Lite 10-credit setting",flush=True)
    run_id=os.getenv("FLOW_RESUME_ID") or os.environ["GITHUB_RUN_ID"]
    resume_count=int(os.getenv("FLOW_RESUME_COUNT","0"))
    if resume_count not in range(5) or (resume_count and not os.getenv("FLOW_RESUME_ID")):
        raise RuntimeError("Invalid continuation recovery settings")
    urls=[]
    ends=[]
    reference="Martial artists fighting in arena"
    for index,prompt in enumerate(PROMPTS,1):
        tiles=page.get_by_role("img",name="Generated video thumbnail")
        if index<=resume_count:
            tiles.nth(resume_count-index).click(timeout=15000)
            print(f"Recovering existing shot {index}",flush=True)
        else:
            baseline=tiles.count()
            choose_reference(page,reference)
            field=page.get_by_role("textbox",name="What do you want to create?")
            field.fill(f"AnimeForge run {run_id} shot {index}. Same two original adult fighters, red-haired woman in orange and black, dark-haired man in teal, same arena, preserve screen direction, exact costumes and faces. {prompt} Start moving immediately from the exact reference pose, carry momentum forward, very fast continuous sakuga martial arts, sharp impact frames, speed lines and agile camera tracking. No idle stance, no repeated moves, no slow motion, no fade, no scene reset, no cuts within shot. 16:9 original battle sound effects only, no music or dialogue.")
            exact(page,"button","Start generation").click(timeout=15000)
            print(f"Submitted chained shot {index}",flush=True)
            deadline=time.monotonic()+210
            while tiles.count()<=baseline:
                if time.monotonic()>deadline:raise RuntimeError(f"Shot {index} did not finish")
                time.sleep(4)
            tiles.first.click(timeout=15000)
        page.get_by_text(f"AnimeForge run {run_id} shot {index}.",exact=False).first.wait_for(timeout=20000)
        print(f"Verified completed shot {index}",flush=True)
        # Export before saving the closing frame, as asset creation changes the project order.
        export_shot(page,urls,index)
        if index<5:
            reference,timestamp=save_end_frame(page,index)
            ends.append(timestamp)
        else:
            ends.append(8.0)
        exact(page,"button","Back button to go to previous page").click()
        page.get_by_role("textbox",name="What do you want to create?").wait_for(timeout=15000)
    return urls,ends

def main():
    session=open_session()
    result=None
    with sync_playwright() as p:
        try:
            browser=p.chromium.connect_over_cdp(session["connectUrl"])
            page=browser.contexts[0].pages[0]
            if MODE=="login":
                page.goto("https://flow.google.com/",wait_until="domcontentloaded",timeout=45000)
                print("Complete Google sign-in in the authenticated Browserbase Live View. This session has a 12 minute login window.",flush=True)
                deadline=time.monotonic()+720
                while time.monotonic()<deadline:
                    if page.url.startswith("https://flow.google.com/"):
                        try:
                            page.goto(PROJECT,wait_until="domcontentloaded",timeout=15000)
                            check_account(page)
                            print("Login verified. Closing session to persist the context.",flush=True)
                            break
                        except (RuntimeError,PlaywrightTimeout):
                            pass
                    time.sleep(10)
                else:raise RuntimeError("Cloud Google login has not been completed")
            elif MODE=="generate":
                result=generate(page)
            else:raise RuntimeError("Unknown workflow mode")
            browser.close()
        except Exception as exc:
            # CDP exceptions can contain signed connection URLs. Do not print them.
            print("Browser operation stopped:",type(exc).__name__,flush=True)
            if isinstance(exc,PlaywrightTimeout):
                # Print only the expected controls, never account or session details.
                try:
                    names=page.get_by_role("button").evaluate_all("(els)=>els.filter(e=>e.getBoundingClientRect().width>0).map(e=>e.getAttribute('aria-label')||e.textContent.trim()).filter(x=>/account|settings|generation|^start$|^close$|video|frame|library|project/i.test(x)).slice(0,25)")
                    print("Visible relevant controls:",[n if len(n)<80 and '@' not in n else '[account or long label]' for n in names],flush=True)
                except Exception:pass
                for label in ("Settings trigger","Account details","Start","Start generation","Close account panel"):
                    try:print(label,exact(page,"button",label).count(),flush=True)
                    except Exception:pass
            raise RuntimeError("Cloud browser test did not finish. Check Browserbase dashboard.") from None
    if result:
        urls,ends=result
        env=dict(os.environ,FLOW_CLIP_URLS=json.dumps(urls),FLOW_SHOT_ENDS=json.dumps(ends))
        subprocess.run([sys.executable,"-u","flow/assemble.py"],env=env,check=True)
if __name__=="__main__":main()
