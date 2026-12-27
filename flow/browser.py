"""Use an encrypted Browserbase context with normal Google sign-in."""
import os, time, json, subprocess, sys
import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from urllib.parse import urlparse

KEY=os.environ["BROWSERBASE_API_KEY"]
CONTEXT=os.environ["BROWSERBASE_CONTEXT_ID"]
MODE=os.getenv("FLOW_MODE","login")
PROJECT="https://flow.google.com/project/b9c0b110-5dee-4a95-8338-96d01c86ad20"
PROMPTS=[
    "A fast boxing jab-cross, wrist parry and palm counter. She slides backwards.",
    "A low spinning sweep, evasive vault and high roundhouse kick blocked by a forearm.",
    "Aerial clash above broken pillars, jumping knee and midair guard, then distinct landings.",
    "Three cyan lightning projectiles, zigzag dodge, low slide and fiery deflection.",
    "A fiery uppercut hits a cyan energy barrier; explosive shockwave, separate landings and sunset dust.",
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
    if int(matches[0].replace(",",""))<50:
        raise RuntimeError("Insufficient included Flow credits")
    close=page.get_by_role("button",name=re.compile("Close account panel|^Close$",re.I))
    if close.count():close.first.click(timeout=10000)
    else:page.keyboard.press("Escape")
    print("Verified intended Google account and sufficient Flow credits",flush=True)
def choose_reference(page):
    exact(page,"button","Start").click(timeout=15000)
    page.get_by_text("Martial artists fighting in arena",exact=True).last.click(timeout=15000)
def generate(page):
    page.goto(PROJECT,wait_until="domcontentloaded",timeout=45000)
    # Flow now defaults to its Agent panel. Close it and switch to the standard composer.
    agent_settings=page.get_by_role("button",name="Agent settings",exact=True)
    if agent_settings.count():
        close_agent=exact(page,"button","Close").filter(visible=True)
        if close_agent.count():close_agent.first.click(timeout=15000)
        toggle=exact(page,"button","Flow Agent")
        if toggle.count() and toggle.first.get_attribute("aria-pressed")=="true":
            toggle.first.click(timeout=15000)
    check_account(page)
    print("Opening generation settings",flush=True)
    # Existing project contains the shared portrait and uses Frames, Veo Lite, 720p, x1.
    exact(page,"button","Settings trigger").click(timeout=15000)
    print("Opened settings",flush=True)
    page.get_by_role("radio",name="Video",exact=True).click()
    page.get_by_role("radio",name="Frames",exact=True).click()
    page.get_by_role("radio",name="x1",exact=True).click()
    page.get_by_role("button",name="Select model family").click()
    page.get_by_text("Veo 3.1 - Lite",exact=True).last.click()
    # Refuse any generation if the UI does not show the known 10-credit cost.
    page.get_by_role("link",name="10 credits",exact=True).wait_for(timeout=10000)
    exact(page,"button","Settings trigger").click()
    run_id=os.getenv("FLOW_RESUME_ID") or os.environ["GITHUB_RUN_ID"]
    start_index=int(os.getenv("FLOW_RESUME_FROM","1"))
    baseline=page.get_by_role("img",name="Generated video thumbnail").count()
    for index in range(start_index,6):
        prompt=PROMPTS[index-1]
        # Flow limits concurrent generations. Wait for the first four before the fifth.
        if index==5 and start_index==1:
            deadline=time.monotonic()+240
            while page.get_by_role("img",name="Generated video thumbnail").count()<baseline+4:
                if time.monotonic()>deadline:raise RuntimeError("First four shots did not finish")
                time.sleep(5)
        choose_reference(page)
        field=page.get_by_role("textbox",name="What do you want to create?")
        field.fill(f"AnimeForge run {run_id} shot {index}. Exact same two adult anime fighters and costumes from reference. {prompt} Rapid precise action, cinematic hand-drawn cel animation, 16:9, original sound effects only, no music or dialogue.")
        exact(page,"button","Start generation").click(timeout=15000)
        print(f"Submitted shot {index}",flush=True)
    # A completed tile must be identified by its submitted prompt before export.
    # Flow may replace the prompt with its generated title; use editor history for identity.
    root=page.get_by_role("img",name="Generated video thumbnail")
    deadline=time.monotonic()+300
    while time.monotonic()<deadline:
        if root.count()>=baseline+6-start_index:break
        time.sleep(5)
    else:raise RuntimeError("Five fresh video tiles did not complete")
    urls=[]
    for index in range(1,6):
        # Newest first in Flow's default sort. Confirm actual prompt in editor.
        page.get_by_role("img",name="Generated video thumbnail").nth(5-index).click(timeout=15000)
        page.get_by_text(f"AnimeForge run {run_id} shot {index}.",exact=False).first.wait_for(timeout=20000)
        print(f"Verified completed shot {index}",flush=True)
        direct_share=exact(page,"button","Share").filter(visible=True)
        if direct_share.count():
            direct_share.first.click(timeout=15000)
        else:
            page.get_by_role("button",name="More options",exact=True).click()
            page.get_by_text("Share media",exact=True).click()
        print(f"Opened export for shot {index}",flush=True)
        switch=page.get_by_role("switch",name="Include inputs")
        if switch.get_attribute("aria-checked")=="true":switch.click()
        print(f"Excluded input assets for shot {index}",flush=True)
        page.context.grant_permissions(["clipboard-read","clipboard-write"],origin="https://flow.google.com")
        exact(page,"button","Copy link").click()
        page.get_by_role("button",name="Copy link",exact=True).wait_for(state="hidden",timeout=30000)
        page.get_by_role("button",name="Back button to go to previous page").wait_for(state="visible",timeout=30000)
        share=page.evaluate("navigator.clipboard.readText()")
        if not share.startswith("https://flow.google.com/shared/video/"):raise RuntimeError("Flow share export unavailable")
        public=page.context.new_page()
        public.goto(share,wait_until="domcontentloaded",timeout=30000)
        public.locator("video").wait_for(state="attached",timeout=30000)
        public.wait_for_function("document.querySelector('video')?.currentSrc?.startsWith('https://flow-content.google/')",timeout=30000)
        url=public.locator("video").evaluate("(v)=>v.currentSrc")
        if urlparse(url).hostname!="flow-content.google" or url in urls:raise RuntimeError("Invalid or duplicate Flow export")
        urls.append(url)
        public.close()
        print(f"Collected fresh export for shot {index}",flush=True)
        exact(page,"button","Back button to go to previous page").click()
    env=dict(os.environ,FLOW_CLIP_URLS=json.dumps(urls))
    subprocess.run([sys.executable,"-u","flow/assemble.py"],env=env,check=True)
def main():
    session=open_session()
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
                generate(page)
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
if __name__=="__main__":main()
