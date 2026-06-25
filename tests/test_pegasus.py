import os

import pytest

from decipher.pegasus import _CUE_RE, _strip_fences, video_to_srt

SAMPLE_SRT = """1
00:00:00,000 --> 00:00:02,500
Hello world.

2
00:00:02,500 --> 00:00:05,000
This is Decipher.
"""


def test_strip_fences_removes_code_block():
    fenced = "```srt\n" + SAMPLE_SRT + "\n```"
    assert _strip_fences(fenced) == SAMPLE_SRT.strip()


def test_strip_fences_noop_when_plain():
    assert _strip_fences(SAMPLE_SRT) == SAMPLE_SRT.strip()


def test_cue_regex_matches_srt_timestamps():
    assert _CUE_RE.search(SAMPLE_SRT)
    assert not _CUE_RE.search("no timestamps here")


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("TWELVELABS_API_KEY", raising=False)
    with pytest.raises(ValueError, match="TWELVELABS_API_KEY"):
        video_to_srt("does-not-matter.mp4")


@pytest.mark.skipif(
    not os.environ.get("TWELVELABS_API_KEY"),
    reason="requires TWELVELABS_API_KEY for a live TwelveLabs call",
)
def test_client_constructs_with_key():
    # Confirms the SDK is installed and the key is accepted (no network call).
    from twelvelabs import TwelveLabs

    client = TwelveLabs(api_key=os.environ["TWELVELABS_API_KEY"])
    assert client is not None
