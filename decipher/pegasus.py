"""TwelveLabs Pegasus transcription backend (optional).

Pegasus is a video understanding model that reads the *video* directly, so it
can transcribe speech with on-screen context (speaker names, overlaid text,
non-speech cues) that an audio-only model never sees. This module is an opt-in
alternative to the default Whisper backend; nothing here runs unless you pass
``--backend pegasus``.

Requires the ``twelvelabs`` package (``pip install decipher[pegasus]``) and a
``TWELVELABS_API_KEY`` environment variable. Grab a free key at
https://twelvelabs.io.
"""

import os
import re
import time

# Ask Pegasus to return ready-to-use SRT so we don't have to re-time anything.
_SRT_PROMPT = (
    "Transcribe all spoken words in this video into SubRip (SRT) subtitles. "
    "Output ONLY the SRT: numbered cues, each with a "
    "'HH:MM:SS,mmm --> HH:MM:SS,mmm' timestamp line followed by the spoken "
    "text. Use real timestamps from the video, keep cues short (one or two "
    "lines), do not add commentary, headings or code fences."
)

_FENCE_RE = re.compile(r"^\s*```[a-zA-Z]*\s*|\s*```\s*$")
_CUE_RE = re.compile(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}")


def _strip_fences(text):
    """Remove ``` code fences Pegasus sometimes wraps the SRT in."""
    return _FENCE_RE.sub("", text).strip()


def video_to_srt(
    video_file,
    model="pegasus1.5",
    api_key=None,
    poll_interval=5,
    timeout=900,
):
    """Transcribe a video to SRT text using TwelveLabs Pegasus.

    The video is uploaded as a TwelveLabs asset, then analysed with a prompt
    that asks Pegasus for SRT-formatted output. Returns the SRT string.
    """
    try:
        from twelvelabs import TwelveLabs
    except ImportError as e:  # pragma: no cover - import-guard
        raise ImportError(
            "The pegasus backend needs the 'twelvelabs' package. "
            "Install it with: pip install decipher[pegasus]"
        ) from e

    api_key = api_key or os.environ.get("TWELVELABS_API_KEY")
    if not api_key:
        raise ValueError(
            "TWELVELABS_API_KEY is not set. Get a free key at https://twelvelabs.io"
        )

    client = TwelveLabs(api_key=api_key)

    print("Uploading video to TwelveLabs ...")
    with open(video_file, "rb") as f:
        asset = client.assets.create(method="direct", file=f)

    # Wait for the asset to finish processing before analysing it.
    deadline = time.monotonic() + timeout
    status = asset.status
    while status not in ("ready", "failed"):
        if time.monotonic() > deadline:
            raise TimeoutError(
                f"Asset {asset.id} not ready after {timeout}s (status={status})"
            )
        time.sleep(poll_interval)
        status = client.assets.retrieve(asset.id).status
    if status == "failed":
        raise RuntimeError(f"TwelveLabs failed to process asset {asset.id}")

    print(f"Transcribing with TwelveLabs {model} ...")
    result = client.analyze(
        model_name=model,
        video={"type": "asset_id", "asset_id": asset.id},
        prompt=_SRT_PROMPT,
        max_tokens=2048,
    )

    srt_text = _strip_fences(result.data or "")
    if not _CUE_RE.search(srt_text):
        raise RuntimeError(
            "Pegasus did not return SRT-formatted subtitles. Raw output:\n"
            + srt_text[:500]
        )
    return srt_text
