# Flow edition
Five original Veo 3.1 Lite 720p shots share a generated character reference. The assembly workflow accepts a JSON array of five current public media delivery URLs via the FLOW_CLIP_URLS repository secret. It trims each shot to 7.6 seconds, preserves the image and watermark, and adds synthesized stereo combat effects. The source clips are generated in Flow's interface. The workflow assembles them on GitHub's hosted runner. Media URLs may expire. No paid API is used.

[Flow project](https://flow.google.com/u/1/project/b9c0b110-5dee-4a95-8338-96d01c86ad20)

## Cloud browser generation
The `Cloud Flow browser` workflow launches a Browserbase session using the encrypted context stored by the provider. The login mode permits normal interactive Google sign-in. Generation mode checks the intended account and a minimum of 50 included credits. It generates five 8-second Veo Lite shots from the shared character reference, waiting for the first four before submitting the fifth. The workflow is scheduled weekly and publishes via the existing Pages build. Session expiration, quota exhaustion or changes to Flow can stop a run. The end-to-end cloud test used a four-shot batch, a fifth-shot recovery, and an export-only retry because Flow changed its UI and the runner lacked FFmpeg. The final assembly succeeded.
