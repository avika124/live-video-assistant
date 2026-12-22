"""A vision-language model run in this process with Hugging Face Transformers.

Frames are handed to the model the way it was trained to receive video: as one
pre-sampled clip with a timestamp per frame. Models whose processor has no video support
get the frames as separate images instead.

A frame can also be encoded ahead of the question (:meth:`TransformersModel.encode`): its
picture goes through the vision encoder once, when it arrives, and the result is what a
later question uses. The language model then sees exactly what it would have seen from
the picture; only the moment the vision work is done moves.

Needs the ``hf`` extra: ``pip install "live-video-assistant[hf]"``.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Any

from lva.models.base import EncodedFrame, Generation
from lva.video import Frame

# Frame times are passed to the processor as frame numbers of a nominal 100 fps clip, which
# keeps them exact to a hundredth of a second.
_NOMINAL_FPS = 100.0


class TransformersModel:
    def __init__(
        self,
        model_id: str,
        *,
        revision: str | None = None,
        device: str = "auto",
        dtype: str = "auto",
        frames_as: str = "auto",
    ) -> None:
        import torch
        import transformers
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self._torch = torch
        self.model_id = model_id
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = device
        if dtype == "auto":
            dtype = "float16" if self.device.startswith("cuda") else "float32"
        self.dtype_name = dtype
        self._dtype = getattr(torch, dtype)

        self.processor = AutoProcessor.from_pretrained(model_id, revision=revision)
        self.model: Any = AutoModelForImageTextToText.from_pretrained(
            model_id, revision=revision, dtype=self._dtype
        )
        self.model.to(self.device).eval()

        self._video_settings_fixed = _fix_video_settings(self.processor, self.model.config)
        has_video = getattr(self.processor, "video_processor", None) is not None
        if frames_as == "auto":
            frames_as = "video" if has_video else "images"
        if frames_as not in ("video", "images"):
            raise ValueError("frames_as must be 'auto', 'video' or 'images'")
        if frames_as == "video" and not has_video:
            raise ValueError(f"{model_id} has no video processor; use frames_as='images'")
        self.frames_as = frames_as
        self.revision = revision or _cached_revision(model_id)
        self._versions = {"torch": torch.__version__, "transformers": transformers.__version__}
        self._warm = False
        self._image_token_id = getattr(self.processor, "image_token_id", None)
        self._tokens_per_frame: int | None = None  # learned from the first encoded frame
        self._stand_in: Any = None  # a tiny picture used to lay out prompts for encoded frames

    # -- generation -----------------------------------------------------------------

    def _inputs(self, frames: Sequence[Frame], prompt: str, *, layout_only: bool = False) -> Any:
        """Model inputs for a prompt about some frames.

        With ``layout_only`` the pictures are not resized: the token layout of the prompt
        comes out the same, at a fraction of the cost, and the pixels are not usable.
        """
        content: list[dict[str, Any]] = []
        media: dict[str, Any] = {}
        images = [frame.image for frame in frames]
        if frames and self.frames_as == "video":
            from transformers.video_utils import VideoMetadata

            last = max(frame.t for frame in frames)
            metadata = VideoMetadata(
                total_num_frames=round(last * _NOMINAL_FPS) + 1,
                fps=_NOMINAL_FPS,
                duration=last,
                frames_indices=[round(frame.t * _NOMINAL_FPS) for frame in frames],
            )
            content.append({"type": "video"})
            media = {"videos": [images], "video_metadata": [metadata], "do_sample_frames": False}
            if layout_only:
                media["do_resize"] = False
        elif frames:
            content.extend({"type": "image"} for _ in frames)
            media = {"images": [images]}
        content.append({"type": "text", "text": prompt})
        text = self.processor.apply_chat_template(
            [{"role": "user", "content": content}], add_generation_prompt=True, tokenize=False
        )
        inputs = self.processor(text=text, return_tensors="pt", **media)
        return inputs.to(self.device, dtype=self._dtype)

    def generate(
        self, frames: Sequence[Frame | EncodedFrame], prompt: str, max_new_tokens: int = 16
    ) -> Generation:
        return self._generate(frames, prompt, max_new_tokens)[0]

    def _generate(
        self, frames: Sequence[Frame | EncodedFrame], prompt: str, max_new_tokens: int
    ) -> tuple[Generation, Any]:
        """The answer, and the scores of its first token (for :meth:`verify_encoding`)."""
        torch = self._torch
        encoded = [frame for frame in frames if isinstance(frame, EncodedFrame)]
        if encoded and len(encoded) != len(frames):
            raise ValueError("pass either pictures or encoded frames, not a mix")
        on_gpu = self.device.startswith("cuda")
        if on_gpu:
            torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        if encoded:
            inputs = self._inputs(self._stand_ins(encoded), prompt, layout_only=True)
            with torch.inference_mode():
                call = self._with_features(inputs, encoded)
        else:
            inputs = self._inputs(frames, prompt)  # type: ignore[arg-type]
            call = dict(inputs)
        prepared = time.perf_counter()
        with torch.inference_mode():
            output = self.model.generate(
                **call,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                output_scores=True,
                return_dict_in_generate=True,
            )
        if on_gpu:
            torch.cuda.synchronize()
        finished = time.perf_counter()

        # Half precision can overflow inside a model. Greedy decoding would then still
        # return some token, and the run would fill up with nonsense that looks like answers.
        if output.scores and bool(torch.isnan(output.scores[0]).any()):
            others = [name for name in ("bfloat16", "float32") if name != self.dtype_name]
            raise FloatingPointError(
                f"{self.model_id} produced NaN scores in {self.dtype_name}; "
                f"run it with --dtype {' or --dtype '.join(others)}"
            )
        prompt_tokens = int(inputs["input_ids"].shape[1])
        # Started from embeddings, the output holds only the new tokens; started from token
        # ids, it repeats the prompt first.
        new_tokens = output.sequences[0] if encoded else output.sequences[0, prompt_tokens:]
        text = self.processor.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        visual = None
        if self._image_token_id is not None:
            visual = int((inputs["input_ids"] == self._image_token_id).sum())
        generation = Generation(
            text=text,
            seconds=finished - started,
            prompt_tokens=prompt_tokens,
            completion_tokens=int(new_tokens.shape[0]),
            visual_tokens=visual,
            gpu_peak_bytes=int(torch.cuda.max_memory_allocated()) if on_gpu else None,
            extra={"prepare_s": prepared - started, "forward_s": finished - prepared},
        )
        return generation, (output.scores[0] if output.scores else None)

    # -- frames encoded ahead of the question ------------------------------------------

    @property
    def can_encode(self) -> bool:
        """Whether :meth:`encode` works: frames go in as a video, one view per frame."""
        return (
            self.frames_as == "video"
            and self._image_token_id is not None
            and hasattr(self.model, "get_image_features")
        )

    def encode(self, frame: Frame) -> EncodedFrame:
        """Run one frame through the vision encoder and keep what the language model reads."""
        if not self.can_encode:
            raise ValueError(f"{self.model_id} cannot encode frames ahead of the question")
        torch = self._torch
        inputs = self._inputs([frame], "")
        with torch.inference_mode():
            output = self.model.get_image_features(
                pixel_values=inputs["pixel_values"],
                pixel_attention_mask=inputs.get("pixel_attention_mask"),
            )
            # Library versions differ: the features come as a tensor, or inside an object,
            # possibly as one tensor per video.
            features = getattr(output, "pooler_output", output)
            if isinstance(features, (list, tuple)):
                features = torch.cat(list(features), dim=0)
            features = features.reshape(-1, features.shape[-1]).to(self._dtype).clone()
        expected = int((inputs["input_ids"] == self._image_token_id).sum())
        if int(features.shape[0]) != expected:
            raise RuntimeError(
                f"the vision encoder gave {features.shape[0]} tokens for a frame, "
                f"the prompt has room for {expected}"
            )
        self._tokens_per_frame = expected
        size = int(features.numel() * features.element_size())
        return EncodedFrame(t=frame.t, features=features, nbytes=size)

    def _stand_ins(self, frames: Sequence[EncodedFrame]) -> list[Frame]:
        """Tiny pictures at the frames' times: enough for the processor to lay out the prompt."""
        if self._stand_in is None:
            from PIL import Image

            self._stand_in = Image.new("RGB", (32, 32), "gray")
        return [Frame(t=frame.t, image=self._stand_in) for frame in frames]

    def _with_features(self, inputs: Any, frames: Sequence[EncodedFrame]) -> dict[str, Any]:
        """The prompt as embeddings, with each frame's stored features in its place."""
        torch = self._torch
        ids = inputs["input_ids"]
        embeddings = self.model.get_input_embeddings()(ids).clone()
        places = ids == self._image_token_id
        rows = torch.cat([frame.features for frame in frames], dim=0)
        if int(places.sum()) != rows.shape[0]:
            raise RuntimeError(
                f"the prompt has room for {int(places.sum())} visual tokens, "
                f"the encoded frames hold {rows.shape[0]}"
            )
        embeddings[places] = rows.to(device=embeddings.device, dtype=embeddings.dtype)
        return {"inputs_embeds": embeddings, "attention_mask": inputs["attention_mask"]}

    def verify_encoding(self, tolerance: float = 0.5) -> float:
        """Check that encoded frames give the same answer as pictures; return the difference.

        Three synthetic frames are answered both ways. The scores of the first answer token
        must agree within ``tolerance`` and pick the same token. Encoding frames one at a
        time instead of together changes results only by rounding; a larger difference
        means this model or library version does not fit the method, and a run would
        produce numbers that mean something else.
        """
        from PIL import Image, ImageDraw

        frames = []
        for n, colour in enumerate(("navy", "darkgreen", "maroon")):
            image = Image.new("RGB", (320, 240), colour)
            draw = ImageDraw.Draw(image)
            draw.rectangle([40 + 60 * n, 50, 120 + 60 * n, 170], fill="white")
            draw.ellipse([200 - 50 * n, 30 + 40 * n, 280 - 50 * n, 110 + 40 * n], fill="orange")
            frames.append(Frame(t=float(n), image=image))
        prompt = "What changes between the frames? Answer in a few words."
        encoded = [self.encode(frame) for frame in frames]
        real = self._inputs(frames, prompt)["input_ids"]
        laid_out = self._inputs(self._stand_ins(encoded), prompt, layout_only=True)["input_ids"]
        if real.shape != laid_out.shape or not bool((real == laid_out).all()):
            raise RuntimeError(
                f"the prompt for encoded frames is laid out differently for {self.model_id}"
            )
        _, first = self._generate(frames, prompt, 4)
        _, second = self._generate(encoded, prompt, 4)
        finite = self._torch.isfinite(first) & self._torch.isfinite(second)
        difference = float((first[finite] - second[finite]).abs().max())
        same_pick = int(first.argmax()) == int(second.argmax())
        if difference > tolerance or not same_pick:
            raise RuntimeError(
                f"encoded frames do not reproduce pictures for {self.model_id}: first-token "
                f"scores differ by {difference:.3f} (allowed {tolerance}), same token: {same_pick}"
            )
        return difference

    def warm_up(self) -> None:
        """Run one throwaway answer so first-use set-up cost is not charged to a question."""
        if self._warm:
            return
        from PIL import Image

        frame = Frame(t=0.0, image=Image.new("RGB", (64, 64), "gray"))
        self.generate([frame], "Say OK.", max_new_tokens=2)
        self._warm = True

    def describe(self) -> dict[str, Any]:
        info: dict[str, Any] = {
            "kind": "transformers",
            "model_id": self.model_id,
            "revision": self.revision,
            "dtype": self.dtype_name,
            "device": self.device,
            "frames_as": self.frames_as,
            **self._versions,
        }
        if self._video_settings_fixed:
            info["video_settings_fixed"] = self._video_settings_fixed
        if self.device.startswith("cuda"):
            info["gpu"] = self._torch.cuda.get_device_name(0)
        return info


def _fix_video_settings(processor: Any, config: Any) -> dict[str, Any] | None:
    """Prepare video frames like images when the published video size cannot fit the model.

    InternVL3.5's published settings resize video frames to 384 x 384, while its vision
    encoder is built for 448 x 448, the size its image settings and its authors' own video
    example use. The model then fails on every frame. The image settings (size and colour
    normalisation) are used for video only when they match the encoder and the video ones
    do not. Returns what was set, or None when nothing had to change.
    """
    video = getattr(processor, "video_processor", None)
    image = getattr(processor, "image_processor", None)
    expected = getattr(getattr(config, "vision_config", None), "image_size", None)
    if video is None or image is None or expected is None:
        return None
    height, width = (expected, expected) if isinstance(expected, int) else expected

    def sides(size: Any) -> tuple[Any, Any]:
        get = size.get if isinstance(size, dict) else lambda key: getattr(size, key, None)
        return get("height"), get("width")

    video_sides = sides(video.size)
    # Sizes given another way (such as a longest edge) are not fixed sizes: leave them alone.
    if None in video_sides or video_sides == (height, width):
        return None
    if sides(image.size) != (height, width):
        return None
    for name in ("size", "image_mean", "image_std"):
        setattr(video, name, getattr(image, name))
    return {
        "size": [height, width],
        "image_mean": list(image.image_mean),
        "image_std": list(image.image_std),
    }


def _cached_revision(model_id: str) -> str | None:
    """The commit of the model files in the local cache, so a run records exactly what it used."""
    try:
        from huggingface_hub import try_to_load_from_cache

        path = try_to_load_from_cache(model_id, "config.json")
    except Exception:
        return None
    if not isinstance(path, str):
        return None
    parts = path.replace("\\", "/").split("/")
    return parts[parts.index("snapshots") + 1] if "snapshots" in parts else None
