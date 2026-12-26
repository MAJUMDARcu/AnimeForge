# AnimeForge

[Watch Palm Strike](https://majumdarcu.github.io/AnimeForge/) · [Build history and MP4 artifacts](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/demo.yml)

An open-source, three-second combat animation demo. The renderer uses jointed 2D poses, separate attack and recovery timing, impact frames and ballistic sparks. Every build varies the particles, scenery and side assignment. The core choreography repeats. The optional AI comparison uses a separate original starting image.

![Original opening frame](opening.png)

## Cloud builds

GitHub Actions builds the software demo on main after relevant changes, on manual dispatch and daily at 02:17 UTC (07:47 India time). The hosted Ubuntu runner tests decoding and checks for 72 frames at 24 fps. GitHub Pages publishes the latest build. Download older successful builds from Actions within seven days. Runs can be delayed. GitHub disables public repository schedules after 60 days without repository activity.

Use **Actions → Build and test fight demo → Run workflow** on main for a manual test. Disable the workflow from that same page to stop scheduled builds. No laptop, Codespace or Codex subscription is required at runtime. This workflow builds the project’s own demo, not a hosted user rendering service.

## Optional AI comparison

Wan runs by default using the public Space, with no account required when anonymous quota is available. If the Space denies a request, the workflow keeps the procedural demo. Use [Test both video Spaces](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/check.yml) to test either model or both and inspect separate artifacts without replacing the published demo.

1. For authenticated use, use a personal free Hugging Face account without billing enabled. Create a [minimal token](https://huggingface.co/settings/tokens) for Space inference. Save it only as the [Actions secret HF_TOKEN](https://github.com/MAJUMDARcu/AnimeForge/settings/secrets/actions/new). Never commit the token.
2. Choose "wan" or "animegen" in scene.json. The prompt and opening.png are public. Only use artwork that can be published and submitted to the selected third-party Space.
3. Run the workflow. Check the build summary for the comparison result. When available, the second video appears below the procedural demo. The next scheduled build attempts the comparison again. A failed or skipped comparison leaves only the procedural clip on the latest page.

The comparison skips accounts unless the profile reports a non-Pro user with canPay false. It calls one public ZeroGPU Space per build and never buys credits or uses a paid inference endpoint. Free quotas, model availability and API schemas can change. Removing the secret restores anonymous Wan requests. Disable the workflow to stop scheduled requests. Do not enable paid billing. Standard public GitHub runners are used, with no paid GPU runner.

[Wan 2.2 Fast](https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster) · [AnimeGen](https://huggingface.co/spaces/aidealab/AnimeGen-I2V) · [ZeroGPU limits](https://huggingface.co/docs/hub/spaces-zerogpu)

The MIT license covers the source code. Model weights and third-party services have separate terms. The opening artwork was AI-generated for this project.
