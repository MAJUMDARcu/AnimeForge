# AnimeForge user manual

## Prerequisites

- A GitHub account with permission to create repositories and run Actions.
- Your own eligible Google Flow account and enough included credits for five Veo 3.1 Lite requests. Use a separate account from the project maintainer's account. No subscription purchase is required by AnimeForge.
- Your own Browserbase account with available browser time, an API key and a persistent context. Select its free plan and keep paid services disabled.
- An original reference picture of the characters you want to use. Keep the intended content within the providers' terms and use images you have permission to use.

You will use a browser for the initial account setup. Rendering is performed by the cloud runner.

## 1. Create an independent repository

Open [Use this template](https://github.com/MAJUMDARcu/AnimeForge/generate), select your own account, enter a repository name, and create it. A public repository can expose Actions artifacts, logs and generated media. Choose a private repository for private creative work and check your GitHub Actions allowance. The template includes code and workflow files only; secrets and previous Actions runs do not transfer.

Open the new repository's **Actions** tab. If GitHub asks you to enable workflows, enable them for your copy. The main workflow is **Cloud Flow browser**. Experimental/demo workflows are documented separately and are optional.

## 2. Prepare Flow

1. Sign in to [Google Flow](https://flow.google.com/) with your own Google account.
2. Create a project. Open it and copy its project URL from the browser address bar. It has the form `https://flow.google.com/project/YOUR-PROJECT-ID` or `https://flow.google.com/u/0/project/YOUR-PROJECT-ID`. The automation requires an HTTPS Flow project URL, with no query parameters.
3. Upload your own starting reference image to that project. Give it a short, unique name such as `My duel reference`. Record the exact displayed asset title. The default sample choreography expects two original adult fighters.
4. Review your [Flow credits](https://support.google.com/flow/answer/16526234) and make sure the Veo 3.1 Lite, 720p, eight-second, single-output Frames mode is available at 10 credits per request. Review any existing paid credit configuration.

## 3. Prepare your cloud browser

Create or sign in to [Browserbase](https://www.browserbase.com/). Choose a free organization and project, open its dashboard, create an encrypted persistent context, and copy its ID. Use the dashboard's API key control to copy the API key for that project. See [Browserbase context documentation](https://docs.browserbase.com/platform/browser/core-features/contexts) and [plan limits](https://docs.browserbase.com/account/billing/plans).

Use a dedicated context for AnimeForge. A persistent context stores your authenticated browser state; treat access to it as account access. Never publish your key, cookies, passwords or live-session connection URLs.

## 4. Add three encrypted secrets

In **your** GitHub repository, open **Settings → Secrets and variables → Actions → Secrets → New repository secret**.

| Name | Value |
| --- | --- |
| `BROWSERBASE_API_KEY` | Your Browserbase project API key |
| `BROWSERBASE_CONTEXT_ID` | Your own encrypted persistent context ID |
| `FLOW_PROFILE` | The JSON object shown below, filled with your own account and project |

Illustrative secret value (replace all example values):

```json
{
  "project_url": "https://flow.google.com/project/00000000-0000-0000-0000-000000000000",
  "account_email": "your-address@example.com",
  "reference_title": "My duel reference"
}
```

Keep this JSON in GitHub Secrets. The workflow never prints its value. Do not put it in any committed file. See [GitHub encrypted secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets).

## 5. Validate and connect

Open **Actions → Cloud Flow browser → Run workflow** on your default branch.

- Select **validate** and run. This checks credentials are present, the profile and shot configuration are valid, and the budget is within bounds. It makes no browser or generation calls.
- Select **login** and run. Open the running job's **Run Browserbase session** log. Open the Browserbase session dashboard URL printed there. In its live view, complete Google's ordinary sign-in with your own account and follow any security checks yourself. The login window lasts up to 12 minutes; close the live viewer once the job verifies your account and saves the context.
- Select **verify** to check your saved login, 10-credit Veo setting, image reference and optional prompt in the live cloud browser without submitting a video. This consumes a small amount of browser time but no Flow generation credits.
- Select **generate**, leave both recovery fields empty/default, and run. You can add a fight direction such as “a rooftop duel with rapid evasions and a spinning kick.” Do not put credentials in the prompt field.

If Google or Browserbase asks you to reauthenticate, repeat **login** yourself. AnimeForge does not solve CAPTCHAs or bypass authentication.

## 6. Download and automate

The generation job starts five sequential eight-second shots, uses uniquely named saved closing frames for the following shots, downloads each original, and assembles a 38-second film. It uses optical-flow-based motion-compensated interpolation to output 60 FPS and runs on GitHub-hosted Ubuntu. The successful run's summary has a **Veo-38** artifact. Download it from the run's Artifacts section and unzip it. `veo38.mp4` is the film; `veo38.jpg` is its contact sheet. The five original clips are included. Keep a copy of videos you want to retain before the artifact expires (14 days).

Your weekly workflow runs Saturdays at 01:11 UTC once your profile is configured and schedules are enabled. You can change the cron in `.github/workflows/flow-browser.yml` or disable the workflow in Actions. GitHub may delay schedules or disable them after repository inactivity. Generation stops when provider access, balance, budget, or a validation check fails.

For an optional public gallery, enable **Settings → Pages → Source: GitHub Actions**, then create an Actions repository variable `FLOW_PUBLISH_PAGES` with the value `true`. On the next successful generation the public gallery publishes the new film. The default output is an Actions artifact. Only enable Pages if you want the public to view your videos. The upstream demo site uses its own separate publication workflow.

## 7. Customize choreography

Open `flow/fight.json` in your copy and use GitHub's file editor.

| Key | Purpose |
| --- | --- |
| `title` | Your project title |
| `character_description` | Character appearances, setting and continuity details |
| `style` | Direction for the speed, camera and animation style |
| `shots` | Exactly five sequential descriptions |
| `max_credits` | 50 through 100, in increments of 10. Default 60. Request budget includes retries. |

Choose a different image by uploading it to Flow, renaming it uniquely and updating the secret's `reference_title`. Finish each shot with motion that naturally flows into the next. Keep screen directions, uniforms and the location stable. Save the configuration and rerun **validate**. The optional **fight_prompt** input adds direction to all five shots for one run; scheduled runs read the committed file.

A complete generation normally requests 50 included Flow credits. A free account may have 50 credits per day and no extra credit for a retry; the workflow checks available credits and halts if there are insufficient credits. Browserbase has a separate free monthly quota. The browser session closes before the longer interpolation stage. Do not enable paid overages or auto-reload for a zero-additional-cost configuration. See the provider's [current credit information](https://support.google.com/flow/answer/16526234) and [browser limits](https://docs.browserbase.com/account/billing/plans). No free quota or uninterrupted availability is guaranteed.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Configuration error | Check secret names, JSON syntax, project URL and exact asset title. Run **validate** again. |
| Account menu or login timeout | Verify that Google Flow is supported for your account, region and plan. Run **login** in your own Browserbase context. |
| Insufficient credits or price changed | Wait for included credits or confirm the model's current price. The pipeline deliberately stops if the verified 10-credit setting is unavailable. |
| Saved reference missing | Ensure the initial project reference is present and uniquely titled. The workflow refreshes newly saved assets automatically. |
| Generation timeout | Check the Actions log and Google Flow project for completed/pending results; the run retries a missing generation once within its configured cap. |
| Boundary continuity failed | The source closing pose and next opening pose differed too much. Use clearer shot descriptions and a fresh run. |
| Browserbase limit | Wait for the next quota reset. A laptop running locally will not increase a cloud browser's free allowance. |
| Cannot find output | Only a successful generation publishes **Veo-38**. Validation/login runs create no video. Download artifacts before expiration. |

Recovery is optional and intended for an interrupted run whose completed shots are the newest videos in the same project. Set `resume_id` to the previous GitHub run ID and `resume_count` to the number of completed original shots (0–4). Keep the other prompts unchanged. The workflow checks each recovered shot's exact generation prompt. Leave both fields at their defaults for a new film.

For bug reports, include the mode, provider error (redacted), relevant run ID, and expected/observed behavior. Never share secrets or private URLs.
