# AnimeForge

[Wan edition](https://majumdarcu.github.io/AnimeForge/wan38.mp4) · [Free Wan fight runs](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/wan.yml)

The Wan workflow uses the MAGIC_HOUR_API_KEY secret to render one 5-second 480p action with Wan 2.2. Three seconds enter the existing 38-second fight at 15.6 seconds. Free results carry a watermark. Saturday runs at 00:37 UTC skip generation below 300 credits. Manual runs require sufficient balance. Requests are capped at 150 credits with a free account, no subscription and auto reload disabled. The daily Pages build picks up the latest verified artifact. GPU capacity and credit refresh are not guaranteed.

[Open the T4 edition in Colab](https://colab.research.google.com/github/MAJUMDARcu/AnimeForge/blob/main/colab/AnimeForge.ipynb)

Run all cells in a free hosted GPU session. The notebook retrieves pinned code and the reference image from GitHub, samples the Pages archive for poses, runs LTX-Video and checks a 38-second edit. It embeds the film in the notebook. Save a copy with outputs in Drive to keep it. No tokens are required. Free sessions can disconnect. The scheduled GitHub Pages build runs separately and does not start Colab or read your Drive.

The T4 cut combines 14 generated clips with eight archive shots. The edit uses each source once. New renders can differ in motion, identity and composition. The automated checks cannot evaluate choreography.

[Watch Palm Strike](https://majumdarcu.github.io/AnimeForge/) · [Build history and MP4 artifacts](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/demo.yml)

[Watch the 60 fps sound edit](https://majumdarcu.github.io/AnimeForge/duel60.mp4) · [23-shot gallery](https://majumdarcu.github.io/AnimeForge/edit60.jpg)

[12-second combo reel](https://majumdarcu.github.io/AnimeForge/combo.mp4)

## Arc cut

The featured 38-second film uses 23 shots. The renderer checks for overlapping source ranges and very similar takes. A generated energy clash fills the 15.6–18.77s slot until the first new AI take passes automated checks. Each cut can specify a source contact time and a target time in seconds. The editor accelerates into contact, pauses briefly, then releases into the follow-through. Drawn energy volleys, sparks and stereo impacts share the same timeline. The short reel combines three excerpts and the build checks for 720 frames. The camera keys, source ranges and hit times live in master.py. OpenCV estimates motion separately inside each shot and uses a single warped contour when two interpolated contours disagree. The 60 fps file contains interpolated frames. Fast limbs can still distort, and the source takes have some changes in hair, hands and clothing.

foley.py synthesizes stereo air movement, footfalls, impacts, stone debris and energy effects from noise and transient oscillators. There is no music. The cloud build muxes 48 kHz AAC with H.264, checks for 2,280 frames and 38 seconds on both streams, then decodes both streams before publishing. The existing silent edit remains available.

[Original 24 fps silent cut](https://majumdarcu.github.io/AnimeForge/duel.mp4) · [Shot sheet](https://majumdarcu.github.io/AnimeForge/storyboard.jpg) · [Edit timeline](https://majumdarcu.github.io/AnimeForge/film.json)

## The duel

The film follows two original fighters through a palm strike, a counterattack and an energy clash. The silent edit targets 832 × 480 at 24 fps. Twelve shots run for three seconds each. A two-second cutaway from a separate CausVid render in build 9 shows the barrier expanding at 00:27. The original landing closes the film. The hosted build decodes the MP4 and requires exactly 912 frames and 38 seconds before publication.

The shot list in film.py describes intended motion. Both models receive the same character artwork. Within exchanges the renderer passes the last decoded frame to the next shot. At new exchanges it returns to the original image to reduce accumulated drift. Generative motion, anatomy and poses may vary. The storyboard shows a sample at 1.45 seconds in each edited shot.

The public duel-v1 folder holds finished shots. Subsequent builds reuse them and resume missing shots when GPU service is available. After all 13 are complete the finished cut persists while the short model comparisons refresh. To produce a different sequence change the prompts in film.py and use a new folder version. When at least six shots are available but some are missing, the page labels the temporary retimed version as a slow-motion preview.

## Three-second studies

The separate procedural demo is rendered from code. The renderer uses jointed 2D poses, separate attack and recovery timing, impact frames and ballistic sparks. Every build varies the particles, scenery and side assignment. The core choreography repeats. The optional AI comparison uses a separate original starting image.

![Original opening frame](opening.png)

## Cloud builds

GitHub Actions builds the software demo on main after relevant changes, on manual dispatch and daily at 02:17 UTC (07:47 India time). The hosted Ubuntu runner tests decoding and checks for 72 frames at 24 fps. GitHub Pages publishes the latest build. Download older successful builds from Actions within seven days. Runs can be delayed. GitHub disables public repository schedules after 60 days without repository activity.

Use **Actions → Build and test fight demo → Run workflow** on main for a manual test. Disable the workflow from that same page to stop scheduled builds. No laptop, Codespace or Codex subscription is required at runtime. This workflow builds the project’s own demo, not a hosted user rendering service.

Scheduled and manual builds try four Wan or CausVid variations, prioritizing missing actions before routine demos. A reported free quota limit stops variation requests until a later run. The first frame is compared to opening.png and clips are checked for motion and near duplicates. These tests cannot confirm anatomy, identity throughout, or whether an action follows the prompt. Accepted takes are linked on the homepage and sampled in stunts.jpg. See [variation status](https://majumdarcu.github.io/AnimeForge/variations.json). Push builds only restore cached variations.

## Optional AI comparison

Wan runs by default using the public Space, with no account required when anonymous quota is available. If the Space denies a request, the workflow keeps the procedural demo. Use [Test both video Spaces](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/check.yml) to test either model or both and inspect separate artifacts without replacing the published demo.

The daily build renders Wan 2.1 14B with CausVid (causvid.mp4) and Wan 2.2 (model.mp4) using the same opening.png and scene.json prompt. The short demos use public ZeroGPU quotas without credentials. Missing film shots can use the free non-Pro HF_TOKEN account. No paid inference endpoint is configured. Each clip is trimmed to three seconds. When a render fails, the previous published clip is retained if available. See status.json for per-model results.

[Wan 2.2 Fast](https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster) · [Wan 2.1 CausVid](https://huggingface.co/spaces/ysharma/wan2-1-fast) · [ZeroGPU limits](https://huggingface.co/docs/hub/spaces-zerogpu)

The MIT license covers the source code. Model weights and third-party services have separate terms. The opening artwork was AI-generated for this project.

