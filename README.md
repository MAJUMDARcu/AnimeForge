# AnimeForge

**Generate your own animated fight in the cloud.** AnimeForge chains five Google Flow Veo shots from a shared character reference, stitches matched closing poses, interpolates to 60 FPS, adds original stereo battle effects, and validates a 38-second MP4. GitHub Actions does the work while your computer is off.

[![Use this template](https://img.shields.io/badge/Use_this_template-238636?style=for-the-badge)](https://github.com/MAJUMDARcu/AnimeForge/generate)
[![User guide](https://img.shields.io/badge/Read_the_manual-252b38?style=for-the-badge)](docs/USER_GUIDE.md)
[![Watch demo](https://img.shields.io/badge/Watch_the_fight-e55932?style=for-the-badge)](https://majumdarcu.github.io/AnimeForge/veo38.mp4)

[![Five-shot preview](https://majumdarcu.github.io/AnimeForge/veo38.jpg)](https://majumdarcu.github.io/AnimeForge/veo38.mp4)

## Get started

1. Click **Use this template** and create your own repository. Choose private if you want your outputs and logs to be private.
2. Prepare your own Google Flow project with an uploaded character image, and create a free Browserbase account and persistent context.
3. Follow the [user manual](docs/USER_GUIDE.md) to add three GitHub Actions secrets. Run **Cloud Flow browser → validate**, then **login** once to authorize your own cloud browser. Choose **verify** for a no-generation connection check.
4. Choose **generate** to create a film. The completed run includes a **Veo-38** artifact with the downloadable video, preview and five original clips.

No local installation, Codex subscription or continuously running laptop is required. Account creation, initial authorization and provider terms acceptance must be completed by each user. Once authenticated, weekly Saturday generation uses the configured account. GitHub schedules can be delayed, disabled after inactivity, or stopped by the user.

## Make it your fight

- Edit [flow/fight.json](flow/fight.json) for the characters, art style, five sequential battle techniques and credit cap.
- Set your own reference image title in the private `FLOW_PROFILE` secret.
- Enter optional creative direction in the workflow's **fight_prompt** field for a single run.
- Enable optional GitHub Pages publishing in your own repository if you want a public video gallery.

## What the workflow verifies

| Output | Validation |
| --- | --- |
| Length | 38 seconds |
| Resolution | 1280 × 720 |
| Frame rate | 60 FPS, motion-compensated interpolation |
| Sources | Five different original Veo clips |
| Continuity | Four uniquely named closing frames; matched source-frame difference checked |
| Audio | Original synthesized stereo effects |

[Successful from-scratch cloud run](https://github.com/MAJUMDARcu/AnimeForge/actions/runs/52245995245). Veo can still change costume details, anatomy, or motion inside a shot; interpolation can introduce motion artifacts.

## Included-credit generation

AnimeForge's source is MIT-licensed. Veo and Browserbase are external services with their own access, terms, quotas and pricing. The default workflow checks for the intended Google account, the current Veo Lite 10-credit price and sufficient available credits before generation. Five successful requests normally cost 50 included credits; the default cap is 60 requested credits (one retry). It never requests a paid upgrade or purchases credits. Use only accounts where paid overages, auto-reload and billing are disabled if zero additional cost is required. A free user may receive 50 daily Flow credits in eligible locations, and Browserbase's free browser-time allowance is limited. Exhausted quota, changes to provider interfaces, and authentication expiry can stop a run. See [Flow credits](https://support.google.com/flow/answer/16526234) and [Browserbase plans](https://docs.browserbase.com/account/billing/plans).

## Contribute

[User manual](docs/USER_GUIDE.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT License](LICENSE) · [Experimental renderers and demo archive](docs/legacy.md)

If AnimeForge helped you, consider starring the repository and sharing your original fights.
