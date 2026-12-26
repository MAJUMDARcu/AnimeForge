# AnimeForge

[Watch Palm Strike](https://majumdarcu.github.io/AnimeForge/) · [Build history and MP4 artifacts](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/demo.yml)

An open-source, three-second combat animation demo. The renderer uses jointed 2D poses, separate attack and recovery timing, impact frames and ballistic sparks. Every build varies the particles, scenery and side assignment. The core choreography repeats. The optional AI comparison uses a separate original starting image.

![Original opening frame](opening.png)

## Cloud builds

GitHub Actions builds the software demo on main after relevant changes, on manual dispatch and daily at 02:17 UTC (07:47 India time). The hosted Ubuntu runner tests decoding and checks for 72 frames at 24 fps. GitHub Pages publishes the latest build. Download older successful builds from Actions within seven days. Runs can be delayed. GitHub disables public repository schedules after 60 days without repository activity.

Use **Actions → Build and test fight demo → Run workflow** on main for a manual test. Disable the workflow from that same page to stop scheduled builds. No laptop, Codespace or Codex subscription is required at runtime. This workflow builds the project’s own demo, not a hosted user rendering service.

## Optional AI comparison

Wan runs by default using the public Space, with no account required when anonymous quota is available. If the Space denies a request, the workflow keeps the procedural demo. Use [Test both video Spaces](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/check.yml) to test either model or both and inspect separate artifacts without replacing the published demo.

The daily build calls AnimeGen with HF_TOKEN and Wan independently via its public endpoint. Both use the public opening.png and scene.json prompt. Outputs are animegen.mp4 and model.mp4. A failed model keeps the previous Pages copy when available. Check status.json and the Actions summary for individual results.

Use a personal free account without billing. Store the token only as the Actions secret HF_TOKEN. AnimeGen requires an explicit non-Pro user profile and skips accounts reporting a payment method. Free profiles can omit canPay. No paid endpoint or purchase flow is used. Disable the workflow to stop scheduled requests.

[Wan 2.2 Fast](https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster) · [AnimeGen](https://huggingface.co/spaces/aidealab/AnimeGen-I2V) · [ZeroGPU limits](https://huggingface.co/docs/hub/spaces-zerogpu)

The MIT license covers the source code. Model weights and third-party services have separate terms. The opening artwork was AI-generated for this project.

