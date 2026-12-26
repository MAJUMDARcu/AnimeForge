# AnimeForge

[Watch Palm Strike](https://majumdarcu.github.io/AnimeForge/) · [Build history and MP4 artifacts](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/demo.yml)

An open-source, three-second combat animation demo. The renderer uses jointed 2D poses, separate attack and recovery timing, impact frames and ballistic sparks. Every build varies the particles, scenery and side assignment. The core choreography repeats. The optional AI comparison uses a separate original starting image.

![Original opening frame](opening.png)

## Cloud builds

GitHub Actions builds the software demo on main after relevant changes, on manual dispatch and daily at 02:17 UTC (07:47 India time). The hosted Ubuntu runner tests decoding and checks for 72 frames at 24 fps. GitHub Pages publishes the latest build. Download older successful builds from Actions within seven days. Runs can be delayed. GitHub disables public repository schedules after 60 days without repository activity.

Use **Actions → Build and test fight demo → Run workflow** on main for a manual test. Disable the workflow from that same page to stop scheduled builds. No laptop, Codespace or Codex subscription is required at runtime. This workflow builds the project’s own demo, not a hosted user rendering service.

## Optional AI comparison

Wan runs by default using the public Space, with no account required when anonymous quota is available. If the Space denies a request, the workflow keeps the procedural demo. Use [Test both video Spaces](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/check.yml) to test either model or both and inspect separate artifacts without replacing the published demo.

The daily build renders Wan 2.1 14B with CausVid (causvid.mp4) and Wan 2.2 (model.mp4) using the same opening.png and scene.json prompt. Both use public ZeroGPU quotas without credentials. Each clip is trimmed to three seconds. When a render fails, the previous published clip is retained if available. See status.json for per-model results.

[Wan 2.2 Fast](https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster) · [Wan 2.1 CausVid](https://huggingface.co/spaces/ysharma/wan2-1-fast) · [ZeroGPU limits](https://huggingface.co/docs/hub/spaces-zerogpu)

The MIT license covers the source code. Model weights and third-party services have separate terms. The opening artwork was AI-generated for this project.

