"""Use an encrypted Browserbase context with normal Google sign-in."""
import os, time, json, subprocess, sys, re
import requests
from pathlib import Path
from browserbase import Browserbase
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
        # The outer account control remains actionable when the nested Google
        # Account button is visible but covered by its own container.
        for locator in (exact(page,"button","Account details").filter(visible=True),
                        page.get_by_role("button",name=re.compile(r"Google Account:",re.I)).filter(visible=True)):
            try:
                locator.first.wait_for(timeout=15000)
                print("Account control visible",flush=True)
                locator.first.click(timeout=10000)
                break
            except PlaywrightTimeout:
                continue
        else:
            raise RuntimeError("Could not open Flow account panel")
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
    for attempt in range(1,4):
        start=exact(page,"button","Start")
        if not start.count():
            exact(page,"button","Clear prompt").click(timeout=10000)
        start.click(timeout=15000)
        print("Selecting reference",title,flush=True)
        # The editor can abbreviate media names differently from the asset picker.
        # Search by the stable visible prefix and select the newest matching asset.
        prefix=title.rstrip("…").rstrip(".").strip()
        search=page.get_by_role("textbox",name="Search assets",exact=True)
        search.wait_for(timeout=10000)
        option=page.get_by_role("option",name=title,exact=True)
        try:
            if not option.count():
                search.fill(prefix)
            option.first.wait_for(timeout=15000)
            option.first.click(timeout=15000)
            add=exact(page,"button","Add to prompt")
            if add.count():add.click(timeout=15000)
            page.get_by_role("heading",name="Select a frame image").wait_for(state="hidden",timeout=15000)
            print("Reference selected and applied",flush=True)
            return
        except PlaywrightTimeout:
            print(f"Reference not ready on picker attempt {attempt}; refreshing asset library",flush=True)
            close=exact(page,"button","Close").filter(visible=True)
            if close.count():close.first.click(timeout=10000)
            configure_generation(page)
    raise RuntimeError("Continuation reference could not be selected")

def export_shot(page, bb, session_id, seen, index):
    exact(page,"button","Download media").click(timeout=15000)
    page.get_by_role("menuitem",name="720p Original size",exact=True).click(timeout=15000)
    print(f"Requested original download for shot {index}",flush=True)
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        downloads=bb.downloads.list(session_id=session_id).downloads
        fresh=[d for d in downloads if d.id not in seen and d.size>10000]
        if fresh:
            if len(fresh)!=1:raise RuntimeError("Ambiguous original download")
            download=fresh[0]
            root=Path("flow-result")
            root.mkdir(exist_ok=True)
            target=root/f"shot-{index}.mp4"
            bb.downloads.download(download.id).write_to_file(str(target))
            seen.add(download.id)
            print(f"Collected fresh original shot {index}: {target.stat().st_size} bytes",flush=True)
            return
        time.sleep(2)
    raise RuntimeError(f"Original download for shot {index} did not arrive")

def save_end_frame(page, index, run_id):
    print(f"Preparing closing frame for shot {index}",flush=True)
    video=page.locator("video").first
    deadline=time.monotonic()+30
    while video.evaluate("(v)=>v.readyState")<2:
        if time.monotonic()>deadline:raise RuntimeError("Video preview did not load")
        time.sleep(.25)
    print("Video ready for seeking",flush=True)
    # Scrub the actual editor timeline just before the 8-second boundary.
    # Clicking the timeline updates the editor's playhead used by Save frame.
    label=page.get_by_text("08",exact=True).filter(visible=True).first
    label.click(timeout=15000)
    print("Clicked final timeline marker",flush=True)
    deadline=time.monotonic()+15
    while True:
        state=video.evaluate("(v)=>({time:v.currentTime,seeking:v.seeking})")
        if 7.5<state["time"]<8 and not state["seeking"]:break
        if time.monotonic()>deadline:raise RuntimeError("Could not seek to the closing frame")
        time.sleep(.25)
    timestamp=state["time"]
    print(f"Closing frame seek timestamp {timestamp:.3f}",flush=True)
    saved_buttons=page.get_by_role("button",name=re.compile("^Saved frame from "))
    before=set(saved_buttons.locator("img").evaluate_all("(els)=>els.map(e=>e.getAttribute(\'src\')).filter(Boolean)"))
    save=exact(page,"button","Save frame")
    save.wait_for(state="visible",timeout=15000)
    save.click(timeout=15000)
    deadline=time.monotonic()+40
    while True:
        saved=saved_buttons.first
        source=saved.locator("img").get_attribute("src",timeout=10000) if saved_buttons.count() else None
        if source and source not in before:break
        if time.monotonic()>deadline:raise RuntimeError("New saved closing-frame asset did not appear")
        time.sleep(.5)
    # The newly saved asset is the first saved-frame button in the editor strip.
    title=saved.get_attribute("aria-label") or saved.locator("img").get_attribute("alt")
    if not title or not title.startswith("Saved frame from "):raise RuntimeError("Saved continuation frame title missing")
    # Flow can assign identical descriptive names to frames from different runs.
    # Open the freshly created asset and rename it with the current run and shot.
    saved.click(timeout=15000)
    editor=page.get_by_role("textbox",name="Editable text",exact=True)
    editor.wait_for(timeout=15000)
    unique_title=f"AF-{run_id}-{index:02d}-END"
    editor.fill(unique_title)
    editor.press("Enter")
    page.get_by_role("heading",name=unique_title,exact=True).wait_for(timeout=15000)
    print(f"Saved closing frame for shot {index} at {timestamp:.3f}s as {unique_title}",flush=True)
    return unique_title,timestamp

def configure_generation(page):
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
def wait_for_new_shot(page, baseline, expected, seconds):
    tiles=page.get_by_role("img",name="Generated video thumbnail")
    deadline=time.monotonic()+seconds
    refresh_at=time.monotonic()+90
    checked=set(baseline)
    while time.monotonic()<deadline:
        source=tiles.first.get_attribute("src",timeout=10000) if tiles.count() else None
        if source and source not in checked:
            checked.add(source)
            tiles.first.click(timeout=15000)
            try:
                page.get_by_text(expected,exact=False).first.wait_for(timeout=10000)
                return True
            except PlaywrightTimeout:
                exact(page,"button","Back button to go to previous page").click()
                page.get_by_role("textbox",name="What do you want to create?").wait_for(timeout=15000)
        if time.monotonic()>=refresh_at:
            print("Refreshing project to synchronize cloud generation status",flush=True)
            page.goto(PROJECT,wait_until="domcontentloaded",timeout=45000)
            page.get_by_role("textbox",name="What do you want to create?").wait_for(timeout=15000)
            refresh_at=float("inf")
        time.sleep(4)
    return False

def has_pending_generation(page):
    pending=page.get_by_text(re.compile(r"^(Generating(?: video)?(?:\\.\\.\\.|…)?|Queued|In progress|[0-9]{1,3}%)$",re.I)).filter(visible=True)
    return pending.count()>0

def generate_shot(page,run_id,index,prompt,reference):
    expected=f"AnimeForge run {run_id} shot {index}."
    for attempt in range(1,3):
        # Use a newly loaded project and explicit Veo model settings for each submission.
        configure_generation(page)
        tiles=page.get_by_role("img",name="Generated video thumbnail")
        baseline=set(tiles.evaluate_all("(els)=>els.map(e=>e.getAttribute('src')).filter(Boolean)"))
        choose_reference(page,reference)
        field=page.get_by_role("textbox",name="What do you want to create?")
        field.fill(f"{expected} Same two original adult fighters, red-haired woman in orange and black, dark-haired man in teal, same arena, preserve screen direction, exact costumes and faces. {prompt} Start moving immediately from the exact reference pose, carry momentum forward, very fast continuous sakuga martial arts, sharp impact frames, speed lines and agile camera tracking. No idle stance, no repeated moves, no slow motion, no fade, no scene reset, no cuts within shot. 16:9 original battle sound effects only, no music or dialogue.")
        exact(page,"button","Start generation").click(timeout=15000)
        print(f"Submitted chained shot {index} (attempt {attempt})",flush=True)
        if wait_for_new_shot(page,baseline,expected,180):return
        page.goto(PROJECT,wait_until="domcontentloaded",timeout=45000)
        page.get_by_role("textbox",name="What do you want to create?").wait_for(timeout=15000)
        if wait_for_new_shot(page,baseline,expected,12):return
        if has_pending_generation(page):
            print(f"Shot {index} remains queued; waiting without resubmitting",flush=True)
            if wait_for_new_shot(page,baseline,expected,60):return
            raise RuntimeError(f"Shot {index} is still queued")
        if attempt==1:
            print(f"No completed or pending result for shot {index}; retrying once",flush=True)
    raise RuntimeError(f"Shot {index} did not finish after two attempts")

def generate(page,bb,session_id):
    page.goto(PROJECT,wait_until="domcontentloaded",timeout=45000)
    run_id=os.getenv("FLOW_RESUME_ID") or os.environ["GITHUB_RUN_ID"]
    resume_count=int(os.getenv("FLOW_RESUME_COUNT","0"))
    if resume_count not in range(5) or (resume_count and not os.getenv("FLOW_RESUME_ID")):
        raise RuntimeError("Invalid continuation recovery settings")
    seen=set()
    ends=[]
    reference="Martial artists fighting in arena"
    for index,prompt in enumerate(PROMPTS,1):
        tiles=page.get_by_role("img",name="Generated video thumbnail")
        tiles.first.wait_for(timeout=20000)
        if index<=resume_count:
            tiles.nth(resume_count-index).click(timeout=15000)
            print(f"Recovering existing shot {index}",flush=True)
        else:
            generate_shot(page,run_id,index,prompt,reference)
        page.get_by_text(f"AnimeForge run {run_id} shot {index}.",exact=False).first.wait_for(timeout=20000)
        print(f"Verified completed shot {index}",flush=True)
        # Export before saving the closing frame, as asset creation changes the project order.
        export_shot(page,bb,session_id,seen,index)
        if index<5:
            reference,timestamp=save_end_frame(page,index,run_id)
            ends.append(timestamp)
        else:
            ends.append(8.0)
        exact(page,"button","Back button to go to previous page").click()
        page.get_by_role("textbox",name="What do you want to create?").wait_for(timeout=15000)
    return ends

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
                cdp=browser.new_browser_cdp_session()
                cdp.send("Browser.setDownloadBehavior",{"behavior":"allow","downloadPath":"downloads","eventsEnabled":True})
                result=generate(page,Browserbase(api_key=KEY),session["id"])
            else:raise RuntimeError("Unknown workflow mode")
            browser.close()
        except Exception as exc:
            # CDP exceptions can contain signed connection URLs. Do not print them.
            import traceback
            frames=traceback.extract_tb(exc.__traceback__)
            print("Browser operation stopped:",type(exc).__name__,[(f.name,f.lineno) for f in frames if f.filename.endswith("flow/browser.py")],flush=True)
            # The first error line may contain a CDP URL: remove all URLs and credentials.
            if isinstance(exc,PlaywrightTimeout):pass
            else:
                msg=re.sub(r"https?://\\S+|wss?://\\S+","[url]",str(exc).splitlines()[0])
                print("Sanitized operation diagnostic:",msg.replace(KEY,"[key]").replace(CONTEXT,"[context]")[:160],flush=True)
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
        env=dict(os.environ,FLOW_LOCAL_SHOTS="1",FLOW_SHOT_ENDS=json.dumps(result))
        subprocess.run([sys.executable,"-u","flow/assemble.py"],env=env,check=True)
if __name__=="__main__":main()
