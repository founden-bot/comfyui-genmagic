"""GenMagic's ComfyUI nodes: images, video, speech, music and text from 450+ models.

Every node calls GenMagic's REST API with the user's own API key and draws on their
GenMagic balance. A node whose inputs did not change is not run again by ComfyUI, so it is
not billed again: change the seed (or set it to randomize) for a new take.
"""

from __future__ import annotations

import json
import time
from typing import Any

from . import catalog
from .client import GenMagicClient, GenMagicError
from .media import audio_from_bytes, bytes_to_tensor, cutout_from_bytes, image_data_url, stack_images, video_from_bytes

CATEGORY = "GenMagic"
VIDEO_WAIT_SECONDS = 15 * 60
VIDEO_POLL_SECONDS = 5
BATCH_WAIT_SECONDS = 30 * 60
BATCH_POLL_SECONDS = 10


def _model_input(kind: str, tooltip: str) -> tuple:
    return (catalog.choices(kind), {"default": catalog.AUTO, "tooltip": tooltip})


def _seed_input() -> tuple:
    return (
        "INT",
        {
            "default": 0,
            "min": 0,
            "max": 2**31 - 1,
            "control_after_generate": "fixed",
            "tooltip": "Not sent to GenMagic. ComfyUI reruns a node only when an input changes, so change this "
            "(or set it to randomize) for a new take; an unchanged node is not billed twice.",
        },
    )


def _prompt_input(tooltip: str, default: str = "") -> tuple:
    return ("STRING", {"multiline": True, "default": default, "tooltip": tooltip})


def _require(text: str, label: str) -> str:
    text = (text or "").strip()
    if not text:
        raise ValueError(f"{label} is empty.")
    return text


def _interrupted() -> None:
    try:
        import comfy.model_management

        comfy.model_management.throw_exception_if_processing_interrupted()
    except ImportError:
        pass


class _GenMagicNode:
    CATEGORY = CATEGORY

    @classmethod
    def VALIDATE_INPUTS(cls, model):  # noqa: N802 (ComfyUI's hook name)
        # Naming `model` here skips ComfyUI's list check for it, so a workflow saved with a
        # model added or retired since still runs, and GenMagic answers for that id itself.
        return True


class GenMagicImage(_GenMagicNode):
    DESCRIPTION = (
        "Generate images with any of GenMagic's image models (Nano Banana, GPT Image, FLUX, Seedream, Recraft "
        "and more), or transform a reference image. Billed per image to your GenMagic balance."
    )
    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("images", "info")
    OUTPUT_TOOLTIPS = ("The generated images as one batch.", "The model that ran, the cost and the balance left.")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "prompt": _prompt_input("What to create, or the edit to make when a reference image is connected."),
                "model": _model_input("image", "An image model by id, newest first. auto runs GenMagic's recommended default."),
                "size": (["auto", "1024x1024", "1792x1024", "1024x1792"], {"default": "auto", "tooltip": "Square, wide or tall."}),
                "batch_size": ("INT", {"default": 1, "min": 1, "max": 4, "tooltip": "How many images to make (each one is billed)."}),
                "seed": _seed_input(),
            },
            "optional": {
                "reference": ("IMAGE", {"tooltip": "Optional image to transform (image-to-image); the first of a batch is used."}),
            },
        }

    def generate(self, prompt, model, size, batch_size, seed, reference=None):
        body: dict[str, Any] = {"prompt": _require(prompt, "The prompt"), "n": int(batch_size)}
        if chosen := catalog.chosen(model):
            body["model"] = chosen
        if size != "auto":
            body["size"] = size
        if reference is not None:
            body["image"] = image_data_url(reference)
        client = GenMagicClient()
        result, metering = client.image(body)
        images = []
        for item in result.get("data") or []:
            source = item.get("url") or (f"data:image/png;base64,{item['b64_json']}" if item.get("b64_json") else "")
            if source:
                images.append(bytes_to_tensor(client.fetch_media(source)))
        if not images:
            raise GenMagicError(502, "no_image", "GenMagic returned no image")
        return (stack_images(images), metering.describe(result.get("model") or chosen or catalog.AUTO))


class GenMagicVideo(_GenMagicNode):
    DESCRIPTION = (
        "Generate a video clip with any of GenMagic's video models (Veo, Kling, Seedance, Hailuo, Wan, Runway and "
        "more) from a prompt, or animate an image by connecting a first frame. Billed once, when the clip is ready."
    )
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "info")
    OUTPUT_TOOLTIPS = ("The finished clip.", "The model that ran, the cost and the balance left.")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "prompt": _prompt_input("What happens in the clip. With a first frame, describe the motion."),
                "model": _model_input("video", "A video model by id, newest first. auto runs GenMagic's default."),
                "aspect_ratio": (["16:9", "9:16", "1:1"], {"default": "16:9"}),
                "duration": (
                    "INT",
                    {"default": 0, "min": 0, "max": 30, "tooltip": "Clip length in seconds, one the model supports. 0 = the model's default. The price scales with it."},
                ),
                "resolution": (["auto", "480p", "720p", "1080p"], {"default": "auto", "tooltip": "auto = the model's default. The price scales with it."}),
                "sound": (["model default", "on", "off"], {"default": "model default", "tooltip": "Sound, on models that make it (it can roughly double the price)."}),
                "seed": _seed_input(),
            },
            "optional": {
                "first_frame": ("IMAGE", {"tooltip": "Optional image the clip opens on (image-to-video)."}),
                "last_frame": ("IMAGE", {"tooltip": "Optional image the clip ends on, for models that take one."}),
                "reference_image": ("IMAGE", {"tooltip": "Optional character or product reference image (for Wan 3.0, Seedance 2.5, Veo 3.1)."}),
            },
        }

    def generate(self, prompt, model, aspect_ratio, duration, resolution, sound, seed, first_frame=None, last_frame=None, reference_image=None):
        body: dict[str, Any] = {"prompt": _require(prompt, "The prompt"), "aspect_ratio": aspect_ratio}
        chosen = catalog.chosen(model)
        if chosen:
            body["model"] = chosen
        if int(duration) > 0:
            body["duration"] = int(duration)
        if resolution != "auto":
            body["resolution"] = resolution
        if sound != "model default":
            body["generate_audio"] = sound == "on"
        frames = {"first_frame": first_frame, "last_frame": last_frame}
        if chosen:
            takes = ((catalog.entry(chosen) or {}).get("capabilities") or {}).get("frame_images")
            for frame, image in frames.items():
                if image is not None and isinstance(takes, list) and frame not in takes:
                    raise ValueError(f"{chosen} cannot use a {frame.replace('_', ' ')}. Pick a model that takes one, or disconnect it.")
        if first_frame is not None:
            body["image"] = image_data_url(first_frame)
        if last_frame is not None:
            body["last_frame"] = image_data_url(last_frame)
        if reference_image is not None:
            body["references"] = [image_data_url(reference_image)]

        client = GenMagicClient()
        job = client.create_video(body)
        job_id = str(job.get("id") or "")
        if not job_id:
            raise GenMagicError(502, "no_job", "GenMagic did not return a video job id")
        try:
            import comfy.utils

            progress = comfy.utils.ProgressBar(VIDEO_WAIT_SECONDS)
        except ImportError:
            progress = None
        started = time.monotonic()
        metering = None
        while job.get("status") not in ("completed", "failed"):
            elapsed = time.monotonic() - started
            if elapsed > VIDEO_WAIT_SECONDS:
                raise GenMagicError(
                    504,
                    "timeout",
                    f"The clip was not ready after {VIDEO_WAIT_SECONDS // 60} minutes (job {job_id}). It is billed only if it completes.",
                )
            for _ in range(VIDEO_POLL_SECONDS):
                _interrupted()
                time.sleep(1)
            if progress:
                progress.update_absolute(min(int(time.monotonic() - started), VIDEO_WAIT_SECONDS - 1), VIDEO_WAIT_SECONDS)
            job, metering = client.get_video(job_id)
        if job.get("status") == "failed":
            raise GenMagicError(502, "video_failed", f"{job.get('error') or 'The render failed'}. Nothing was billed for it.")
        if progress:
            progress.update_absolute(VIDEO_WAIT_SECONDS, VIDEO_WAIT_SECONDS)
        url = str(job.get("url") or "")
        if not url:
            raise GenMagicError(502, "no_video", "GenMagic finished the job but returned no clip")
        info = (metering.describe(job.get("model")) if metering else f"model: {job.get('model')}") + f", job: {job_id}"
        return (video_from_bytes(client.fetch_media(url)), info)


class GenMagicSpeech(_GenMagicNode):
    DESCRIPTION = "Turn text into spoken audio with GenMagic's speech models. The text is read verbatim."
    RETURN_TYPES = ("AUDIO", "STRING")
    RETURN_NAMES = ("audio", "info")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "text": _prompt_input("The words to speak."),
                "model": _model_input("speech", "A speech model by id. auto runs GenMagic's default."),
                "voice": ("STRING", {"default": "", "tooltip": "Optional voice name (for example alloy). Empty = a neutral default voice."}),
                "seed": _seed_input(),
            }
        }

    def generate(self, text, model, voice, seed):
        body: dict[str, Any] = {"input": _require(text, "The text")}
        if chosen := catalog.chosen(model):
            body["model"] = chosen
        if voice.strip():
            body["voice"] = voice.strip()
        data, metering = GenMagicClient().speech(body)
        return (audio_from_bytes(data), metering.describe(chosen))


class GenMagicMusic(_GenMagicNode):
    DESCRIPTION = "Generate an original music track from a description (genre, mood, instruments, tempo) with GenMagic's music models."
    RETURN_TYPES = ("AUDIO", "STRING")
    RETURN_NAMES = ("audio", "info")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "prompt": _prompt_input("Genre, mood, instruments and tempo."),
                "model": _model_input("music", "A music model by id. auto runs GenMagic's default."),
                "seed": _seed_input(),
            }
        }

    def generate(self, prompt, model, seed):
        body: dict[str, Any] = {"prompt": _require(prompt, "The prompt")}
        if chosen := catalog.chosen(model):
            body["model"] = chosen
        data, metering = GenMagicClient().music(body)
        return (audio_from_bytes(data), metering.describe(chosen))


class GenMagicText(_GenMagicNode):
    DESCRIPTION = (
        "Write text with any of GenMagic's 360+ language models (Claude, GPT, Gemini, Grok, DeepSeek, Qwen and more): "
        "a prompt for another node, a caption, a script. Connect an image for the model to look at."
    )
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "info")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "prompt": _prompt_input("What to write."),
                "model": _model_input("text", "A language model by id, newest first. auto runs GenMagic's default."),
                "system": ("STRING", {"multiline": True, "default": "", "tooltip": "Optional instructions, for example 'Answer with one image prompt only.'"}),
                "seed": _seed_input(),
            },
            "optional": {
                "image": ("IMAGE", {"tooltip": "Optional image for the model to read (use a model that sees images)."}),
            },
        }

    def generate(self, prompt, model, system, seed, image=None):
        body: dict[str, Any] = {"prompt": _require(prompt, "The prompt")}
        if chosen := catalog.chosen(model):
            body["model"] = chosen
        if system.strip():
            body["system"] = system.strip()
        if image is not None:
            data_url = image_data_url(image)
            body["attachments"] = [{"name": "image.png" if data_url.startswith("data:image/png") else "image.jpg", "mime": data_url[5:].split(";")[0], "dataUrl": data_url}]
        result, metering = GenMagicClient().text(body)
        text = str(result.get("text") or "").strip()
        if not text:
            raise GenMagicError(502, "no_text", "GenMagic returned no text")
        return (text, metering.describe(result.get("model") or chosen))


class GenMagicRemoveBackground(_GenMagicNode):
    DESCRIPTION = (
        "Remove the background from a product photo or portrait using Recraft Remove Background via GenMagic. "
        "Returns a transparent cutout for e-commerce packshots, thumbnails and compositing, and its mask."
    )
    RETURN_TYPES = ("IMAGE", "STRING", "MASK")
    RETURN_NAMES = ("image", "info", "mask")
    OUTPUT_TOOLTIPS = (
        "The cutout with its transparency: Save Image writes a transparent PNG.",
        "The model that ran, the cost and the balance left.",
        "White where the subject is, for placing it over another picture.",
    )
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "image": ("IMAGE", {"tooltip": "Product photo or portrait to cut out."}),
                "seed": _seed_input(),
            }
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):  # noqa: N802
        return True

    def generate(self, image, seed):
        body: dict[str, Any] = {"model": "recraft/remove-background", "image": image_data_url(image)}
        client = GenMagicClient()
        result, metering = client.image_edit(body)
        for item in result.get("data") or []:
            source = item.get("url") or (f"data:image/png;base64,{item['b64_json']}" if item.get("b64_json") else "")
            if source:
                cutout, mask = cutout_from_bytes(client.fetch_media(source))
                return (cutout, metering.describe(result.get("model") or "recraft/remove-background"), mask)
        raise GenMagicError(502, "no_image", "GenMagic returned no cutout image")


class GenMagicBatch(_GenMagicNode):
    DESCRIPTION = (
        "Run a multi-asset video or image batch through GenMagic's Batch API (1 to 12 items on pay-as-you-go, "
        "up to 100 items on monthly plans) with free dry-run price estimates and a hard spend cap. Enter one prompt per line."
    )
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("batch_id", "urls_json", "info")
    OUTPUT_TOOLTIPS = (
        "The GenMagic batch id (or 'estimate' when estimate_only is enabled).",
        "JSON array of item results and media URLs (or the dry-run estimate JSON).",
        "Summary of item counts, estimated or billed cost, status, and balance.",
    )
    FUNCTION = "run_batch"

    @classmethod
    def INPUT_TYPES(cls):  # noqa: N802
        return {
            "required": {
                "prompts": _prompt_input(
                    "One prompt per line. Blank lines are skipped. Up to 12 on pay-as-you-go or 100 on monthly plans.",
                    default="Macro espresso crema pouring into a glass, sunlit cafe\nCold brew swirling with ice cubes, dark marble studio",
                ),
                "asset_type": (["video", "image"], {"default": "video", "tooltip": "Generate video clips or images."}),
                "model": (
                    "STRING",
                    {
                        "default": "auto",
                        "tooltip": "GenMagic model id (e.g. bytedance/seedance-2.6-flash, kwaivgi/kling-v4.5-preview, meta/muse-video-2, google/gemini-nano-banana-3). auto = GenMagic default.",
                    },
                ),
                "aspect_ratio": (["9:16", "16:9", "1:1"], {"default": "9:16"}),
                "duration": (
                    "INT",
                    {"default": 5, "min": 0, "max": 30, "tooltip": "Clip length in seconds (video only). 0 = model default."},
                ),
                "resolution": (["auto", "480p", "720p", "1080p"], {"default": "auto"}),
                "sound": (["model default", "on", "off"], {"default": "model default", "tooltip": "Sound for video models that support audio."}),
                "max_total_cents": (
                    "INT",
                    {"default": 0, "min": 0, "max": 1_000_000, "tooltip": "Hard spend cap in US cents (0 = no cap). Refuses cleanly before starting if above cap."},
                ),
                "estimate_only": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Free dry-run price check: returns estimated total and balance coverage without starting or charging anything."},
                ),
                "wait_for_completion": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Poll until the batch finishes and output every completed asset URL. Off returns immediately with the batch_id."},
                ),
                "seed": _seed_input(),
            },
            "optional": {
                "name": ("STRING", {"default": "", "tooltip": "Optional label for this batch in your GenMagic dashboard."}),
                "style": ("STRING", {"multiline": True, "default": "", "tooltip": "Optional shared style note applied to every item."}),
                "webhook_url": ("STRING", {"default": "", "tooltip": "Optional public HTTPS URL notified once when the batch finishes."}),
            },
        }

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs):  # noqa: N802
        return True

    def run_batch(
        self,
        prompts,
        asset_type,
        model,
        aspect_ratio,
        duration,
        resolution,
        sound,
        max_total_cents,
        estimate_only,
        wait_for_completion,
        seed,
        name="",
        style="",
        webhook_url="",
    ):
        items = [line.strip() for line in (prompts or "").splitlines() if line.strip()]
        if not items:
            raise ValueError("Prompts list is empty. Enter at least one prompt (one per line).")

        body: dict[str, Any] = {
            "type": asset_type,
            "items": items,
            "aspect_ratio": aspect_ratio,
        }
        chosen = catalog.chosen(model)
        if chosen:
            body["model"] = chosen
        if asset_type == "video":
            if int(duration) > 0:
                body["duration"] = int(duration)
            if resolution != "auto":
                body["resolution"] = resolution
            if sound != "model default":
                body["generate_audio"] = sound == "on"
        if int(max_total_cents) > 0:
            body["max_total_cents"] = int(max_total_cents)
        if estimate_only:
            body["estimate_only"] = True
        if (name or "").strip():
            body["name"] = name.strip()
        if (style or "").strip():
            body["style"] = style.strip()
        if (webhook_url or "").strip():
            body["webhook_url"] = webhook_url.strip()

        client = GenMagicClient()
        res = client.create_batch(body)

        if estimate_only:
            est_cents = float(res.get("estimated_total_cents") or 0)
            parts = [
                f"estimate: {res.get('items', len(items))} {res.get('type', asset_type)} items",
                f"model: {res.get('model') or chosen or catalog.AUTO}",
                f"est_cost: ${est_cents / 100:.2f}",
                f"limit: {res.get('max_items', 12)}",
            ]
            if res.get("balance_cents") is not None:
                parts.append(f"balance: ${float(res['balance_cents']) / 100:.2f}")
            if res.get("covered") is not None:
                parts.append(f"covered: {'yes' if res['covered'] else 'no'}")
            return ("estimate", json.dumps(res, indent=2), ", ".join(parts))

        batch_id = str(res.get("id") or "")
        if not batch_id:
            raise GenMagicError(502, "no_batch", "GenMagic did not return a batch id")

        if wait_for_completion:
            try:
                import comfy.utils

                progress = comfy.utils.ProgressBar(len(items))
            except ImportError:
                progress = None
            started = time.monotonic()
            terminal = {"completed", "cancelled", "waiting_for_credit", "waiting_for_account"}
            while res.get("status") not in terminal:
                if time.monotonic() - started > BATCH_WAIT_SECONDS:
                    raise GenMagicError(
                        504,
                        "timeout",
                        f"Batch {batch_id} was still running after {BATCH_WAIT_SECONDS // 60} minutes. Check it at https://genmagic.co/batches or poll GET /api/v1/batches/{batch_id}.",
                    )
                for _ in range(BATCH_POLL_SECONDS):
                    _interrupted()
                    time.sleep(1)
                res = client.get_batch(batch_id)
                if progress:
                    counts = res.get("counts") or {}
                    done = int(counts.get("completed") or 0) + int(counts.get("failed") or 0)
                    progress.update_absolute(min(done, len(items)), len(items))

        counts = res.get("counts") or {}
        cost_cents = res.get("cost_cents")
        est_cents = res.get("estimated_total_cents")
        parts = [
            f"batch: {batch_id}",
            f"status: {res.get('status') or 'in_progress'}",
            f"model: {res.get('model') or chosen or catalog.AUTO}",
            f"done: {counts.get('completed', 0)}/{counts.get('total', len(items))}",
        ]
        if cost_cents is not None and float(cost_cents) > 0:
            parts.append(f"cost: ${float(cost_cents) / 100:.2f}")
        elif est_cents is not None:
            parts.append(f"est_cost: ${float(est_cents) / 100:.2f}")
        payload = res.get("items") if isinstance(res.get("items"), list) else res
        return (batch_id, json.dumps(payload, indent=2), ", ".join(parts))


NODE_CLASS_MAPPINGS = {
    "GenMagicImage": GenMagicImage,
    "GenMagicRemoveBackground": GenMagicRemoveBackground,
    "GenMagicVideo": GenMagicVideo,
    "GenMagicBatch": GenMagicBatch,
    "GenMagicSpeech": GenMagicSpeech,
    "GenMagicMusic": GenMagicMusic,
    "GenMagicText": GenMagicText,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "GenMagicImage": "GenMagic Image",
    "GenMagicRemoveBackground": "GenMagic Remove Background",
    "GenMagicVideo": "GenMagic Video",
    "GenMagicBatch": "GenMagic Batch (Video & Image)",
    "GenMagicSpeech": "GenMagic Speech",
    "GenMagicMusic": "GenMagic Music",
    "GenMagicText": "GenMagic Text",
}
