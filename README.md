# GenMagic for ComfyUI

Generate **images, video, multi-asset batches, speech, music and text** from 460+ AI models inside ComfyUI, with **one API key and one balance**: Kling 4.5 Preview, Seedance 2.6 / 2.6 Flash, MAGI-2, HappyWan, Wan 3.0, Veo 3.1, Hailuo and Runway for video; Nano Banana 3, GPT Image 2.6, FLUX 3.1, Seedream, Recraft V4.1 Vector and Remove Background for images; Lyria for music; Claude, GPT, Gemini, Grok, DeepSeek and Qwen for text. No GPU and no model downloads.

[GenMagic](https://genmagic.co/?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry) runs every model through one API, so you pick a model from a dropdown instead of installing a pack per provider.

![GenMagic Image feeding GenMagic Video (image-to-video) in ComfyUI](https://raw.githubusercontent.com/founden-bot/comfyui-genmagic/main/docs/workflow.png)

## Nodes

| Node | What it does | Output |
| --- | --- | --- |
| **GenMagic Image** | Text-to-image with any image model, 1 to 4 images. Connect `reference` to transform an image (image-to-image). | `IMAGE`, `info` |
| **GenMagic Remove Background** | One-node transparent cutout for e-commerce packshots and portraits via Recraft Remove Background. | `IMAGE`, `info`, `MASK` |
| **GenMagic Video** | Text-to-video with any video model (Kling 4.5, Seedance 2.6, HappyWan, Wan 3.0, Veo 3.1, Hailuo, Runway), clip length, resolution and sound. Connect `first_frame`, `last_frame`, or `reference_image` for frame-locked or character/product-consistent clips. | `VIDEO`, `info` |
| **GenMagic Batch (Video & Image)** | Render 1 to 12 clips or images in one batch on pay-as-you-go, or up to **100 items per batch** on a monthly plan, with free dry-run price estimates (`estimate_only`), hard spend caps (`max_total_cents`), and optional completion webhooks. | `batch_id`, `urls_json`, `info` |
| **GenMagic Speech** | Text to speech, read verbatim, optional voice. | `AUDIO`, `info` |
| **GenMagic Music** | An original track from a description (genre, mood, instruments, tempo). | `AUDIO`, `info` |
| **GenMagic Text** | Any of 360+ language models, with an optional image to read. Good for writing prompts for the other nodes. | `STRING`, `info` |

`info` says which model ran, what the generation cost and the balance left. The `VIDEO` output works with ComfyUI's own Save Video, Get Video Components and Preview nodes; `AUDIO` with Save Audio and Preview Audio.

The model dropdowns read GenMagic's live catalog, newest first, so new models appear without updating the pack. `auto` runs GenMagic's recommended default.

## Install

- **ComfyUI Manager:** search for **GenMagic** and install.
- **Comfy CLI:** `comfy node install genmagic`
- **Manually:** `git clone https://github.com/founden-bot/comfyui-genmagic` into `ComfyUI/custom_nodes`, then restart ComfyUI. The only dependency, `requests`, already ships with ComfyUI.

Needs ComfyUI 0.3.40 or newer (for the `VIDEO` type).

## Your API key

1. Create a free GenMagic account and an API key at [genmagic.co/get-api-key](https://genmagic.co/get-api-key?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry).
2. In ComfyUI open **Settings > GenMagic > API key** and paste it. Or set the `GENMAGIC_API_KEY` environment variable before starting ComfyUI (it takes precedence, handy on a server).

The key stays in your ComfyUI settings on your machine. It is never written into a workflow or an image's metadata, so sharing a workflow never shares your key.

## Pricing

Pay as you go from your GenMagic balance ($5 to $1,000 packs, valid for 12 months), or save with a **Monthly Plan (+12% free credit every month + 100-item Batch API unlocks)**: Pro ($18/mo for $20 credit), Studio ($49/mo for $55 credit), and Agency ($149/mo for $167 credit) at [genmagic.co/pricing](https://genmagic.co/pricing?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry). Live per-model prices are public on [genmagic.co/models](https://genmagic.co/models?utm_source=comfyui&utm_medium=integration&utm_campaign=comfy-registry). A video or batch item is billed only when it completes; failed renders cost $0.

ComfyUI reruns a node only when one of its inputs changes, so queueing the same workflow again does not bill you again. To get a new take, change the node's `seed` (or set it to randomize). The seed is not sent to GenMagic.

## Examples

The `example_workflows` folder (shown in ComfyUI's template browser under this pack) has:

- **commercial_ad_variants_muse_video_2**: renders 9:16 commercial product ad variants on Meta Muse Video 2 ($0.045/s with audio) with `$0` dry-run estimation and a $2.50 spend cap.
- **agency_kling45_ugc_batch**: renders multi-clip 9:16 UGC social ads on Kling 4.5 Preview ($0.0672/s with audio) under a $4.00 cap; scales up to 100 items per batch on Studio ($49/mo) or Team & Agency ($149/mo) plans.
- **batch_product_reels**: runs a multi-clip 9:16 Seedance 2.6 Flash batch with `GenMagic Batch (Video & Image)`, a $3.00 spend cap (`max_total_cents: 300`), and `estimate_only` enabled by default for a $0 dry-run price check before rendering.
- **ecommerce_product_video_ad**: loads a product packshot, cuts out the background with GenMagic Remove Background, stages a lifestyle shot on Nano Banana 3, and animates a 9:16 Wan 3.0 product ad clip.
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
