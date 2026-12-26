# GenMagic for ComfyUI

Generate **images, video, speech, music and text** from 450+ AI models inside ComfyUI, with **one API key and one pay-as-you-go balance**: Veo, Kling, Seedance, Hailuo, Wan and Runway for video; Nano Banana, GPT Image, FLUX, Seedream, Recraft and more for images; Lyria for music; Claude, GPT, Gemini, Grok, DeepSeek and Qwen for text. No GPU, no model downloads, no subscription.

[GenMagic](https://genmagic.co/?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry) runs every model through one API, so you pick a model from a dropdown instead of installing a pack per provider.

![GenMagic Image feeding GenMagic Video (image-to-video) in ComfyUI](https://raw.githubusercontent.com/yumaheymans/comfyui-genmagic/main/docs/workflow.png)

## Nodes

| Node | What it does | Output |
| --- | --- | --- |
| **GenMagic Image** | Text-to-image with any image model, 1 to 4 images. Connect `reference` to transform an image (image-to-image). | `IMAGE`, `info` |
| **GenMagic Remove Background** | One-node transparent cutout for e-commerce packshots and portraits via Recraft Remove Background. | `IMAGE`, `info` |
| **GenMagic Video** | Text-to-video with any video model (Wan 3.0, Seedance 2.5, Veo 3.1, HappyWan, Hailuo, Runway), clip length, resolution and sound. Connect `first_frame`, `last_frame`, or `reference_image` for frame-locked or character/product-consistent clips. | `VIDEO`, `info` |
| **GenMagic Speech** | Text to speech, read verbatim, optional voice. | `AUDIO`, `info` |
| **GenMagic Music** | An original track from a description (genre, mood, instruments, tempo). | `AUDIO`, `info` |
| **GenMagic Text** | Any of 360+ language models, with an optional image to read. Good for writing prompts for the other nodes. | `STRING`, `info` |

`info` says which model ran, what the generation cost and the balance left. The `VIDEO` output works with ComfyUI's own Save Video, Get Video Components and Preview nodes; `AUDIO` with Save Audio and Preview Audio.

The model dropdowns read GenMagic's live catalog, newest first, so new models appear without updating the pack. `auto` runs GenMagic's recommended default.

## Install

- **ComfyUI Manager:** search for **GenMagic** and install.
- **Comfy CLI:** `comfy node install genmagic`
- **Manually:** `git clone https://github.com/yumaheymans/comfyui-genmagic` into `ComfyUI/custom_nodes`, then restart ComfyUI. The only dependency, `requests`, already ships with ComfyUI.

Needs ComfyUI 0.3.40 or newer (for the `VIDEO` type).

## Your API key

1. Create a free GenMagic account and an API key at [genmagic.co/get-api-key](https://genmagic.co/get-api-key?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry).
2. In ComfyUI open **Settings > GenMagic > API key** and paste it. Or set the `GENMAGIC_API_KEY` environment variable before starting ComfyUI (it takes precedence, handy on a server).

The key stays in your ComfyUI settings on your machine. It is never written into a workflow or an image's metadata, so sharing a workflow never shares your key.

## Pricing

Pay as you go from your GenMagic balance, at each model's own price: an image costs from under a cent, a video clip is priced per second by resolution, text by tokens. The live prices of every model are on [genmagic.co/models](https://genmagic.co/models?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry). A video is billed only when the clip completes; a failed render costs nothing.

ComfyUI reruns a node only when one of its inputs changes, so queueing the same workflow again does not bill you again. To get a new take, change the node's `seed` (or set it to randomize). The seed is not sent to GenMagic.

## Examples

The `example_workflows` folder (shown in ComfyUI's template browser under this pack) has:

- **ecommerce_product_video_ad**: loads a product packshot, cuts out the background with GenMagic Remove Background, stages a lifestyle shot on Nano Banana 2.1, and animates a 9:16 Wan 3.0 product ad clip.
- **text_to_image**: GenMagic Text writes a prompt, GenMagic Image draws it.
- **image_to_video**: an image animated into a clip with GenMagic Video.
- **speech_and_music**: a voice line and a music track.

## Troubleshooting

- *GenMagic needs an API key*: paste it in Settings > GenMagic > API key, or set `GENMAGIC_API_KEY`.
- *Your GenMagic balance is too low*: add credits at [genmagic.co/pricing](https://genmagic.co/pricing?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry).
- *model_not_found*: the model id in a saved workflow is no longer offered. Pick another from the dropdown.
- *cannot use a last frame*: that video model takes a first frame only. Disconnect `last_frame` or choose a model that takes one.
- The dropdowns show a short built-in list when GenMagic could not be reached at startup; they refresh within ten minutes.

## Privacy

Your prompts, and any image you connect, are sent to GenMagic and to the provider of the model you chose, to make the generation. See [genmagic.co/legal/privacy](https://genmagic.co/legal/privacy).

## Support

[hello@genmagic.co](mailto:hello@genmagic.co) or an issue on this repository. API reference: [genmagic.co/developers](https://genmagic.co/developers?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry).

## License

MIT

## Visual Automation Ecosystems (Make.com, Zapier v1.0.6, n8n v0.2.0)

- **Make.com Public App & 6 Importable Blueprints (incl. spend-capped `/v1/batches`):** [genmagic-make-video-blueprints](https://github.com/founden-bot/genmagic-make-video-blueprints) | [genmagic.co/make](https://genmagic.co/make?utm_source=github&utm_medium=repo&utm_campaign=cross-eco)
- **Zapier Public App v1.0.6 (1-step `Generate Video` callback + `Start Batch` / `Find Batch`):** [Zapier Recipes](https://github.com/founden-bot/genmagic-make-video-blueprints/blob/main/zapier/README.md) | [genmagic.co/zapier](https://genmagic.co/zapier?utm_source=github&utm_medium=repo&utm_campaign=cross-eco)
- **n8n Verified Node v0.2.0 (native Batch resource):** [genmagic-n8n-video-workflows](https://github.com/founden-bot/genmagic-n8n-video-workflows) | [genmagic.co/n8n](https://genmagic.co/n8n?utm_source=github&utm_medium=repo&utm_campaign=cross-eco)
- **100-Item Batches & Annual Plans:** Pay-as-you-go supports 1-12 items per batch (credit never expires); Pro ($18/mo), Studio ($49/mo), and Team & Agency ($149/mo) monthly & annual plans unlock up to 100 items per batch with +11% to +20% bonus credit ([genmagic.co/pricing](https://genmagic.co/pricing?utm_source=github&utm_medium=repo&utm_campaign=cross-eco)).
