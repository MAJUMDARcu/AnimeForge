# Unattended GPU render

[GitHub Actions](https://github.com/MAJUMDARcu/AnimeForge/actions/workflows/kaggle.yml) requests a private Kaggle T4 job daily at 03:43 UTC until a scheduled run succeeds, then on Saturdays and on manual dispatch from main. Pushes test the package without spending GPU quota. A free GPU allocation, internet access and the KAGGLE_API_TOKEN and KAGGLE_USERNAME repository secrets are required. Quota or verification restrictions may prevent submission. No paid fallback is configured.

The job downloads the pinned commit and model weights, runs LTX, edits 38 seconds, and returns a film, contact sheet and GPU record. GitHub checks the run ID, commit, frame count, sound and decoding before saving an artifact for 14 days. Artifacts in this public repository can be downloaded by signed-in readers. The synthetic test alone does not prove the GPU ran. The existing Pages release is independent.
