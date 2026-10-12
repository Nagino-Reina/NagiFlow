from pathlib import Path
import xml.etree.ElementTree as ET

from nagiflow_d1.composition import Composition, preview_dimensions
from nagiflow_d1.adapters.mlt.compiler import compile_mlt


def test_sequential_clips_share_a_track_without_flattening_overlaps(tmp_path):
    composition = Composition.model_validate(
        {
            "width": 1920,
            "height": 1080,
            "duration": 5,
            "layers": [
                {"asset_id": "a", "kind": "video", "duration": 2},
                {"asset_id": "b", "kind": "video", "start": 3, "duration": 2},
                {"asset_id": "c", "kind": "image", "start": 1, "duration": 3},
                {"asset_id": "d", "kind": "image", "start": 2, "duration": 1},
                {"asset_id": "e", "kind": "audio", "duration": 5},
            ],
            "captions": [{"text": "字幕", "start": 0, "duration": 5, "size": 48}],
        }
    )
    assert preview_dimensions(composition, "proxy") == (640, 360)
    assert preview_dimensions(composition, "full") == (1920, 1080)
    xml = tmp_path / "composition.mlt"
    compile_mlt(
        composition,
        {key: Path(f"{key}.mkv") for key in "abcde"},
        xml,
        preview_size=(640, 360),
    )
    root = ET.parse(xml).getroot()
    sequence = root.find("playlist[@id='layer0']")
    assert [
        item.attrib.get("producer", item.attrib.get("length")) for item in sequence
    ] == [
        "source0",
        "1",
        "source1",
    ]
    tractor = root.find("tractor[@id='main']")
    assert [track.attrib["producer"] for track in tractor.findall("track")] == [
        "base",
        "layer0",
        "layer1",
        "layer2",
        "layer3",
    ]
    assert root.find("profile").attrib["width"] == "640"
    caption_size = tractor.find("filter/property[@name='size']")
    assert caption_size.text == "16"
    assert (
        root.find("producer[@id='source2']/property[@name='mlt_service']").text
        == "qimage"
    )
    assert (
        root.find("producer[@id='source0']/property[@name='mlt_service']").text
        == "avformat"
    )


def test_repeated_unfiltered_video_trim_reuses_one_producer(tmp_path):
    composition = Composition.model_validate(
        {
            "duration": 4,
            "layers": [
                {"asset_id": "a", "kind": "video", "duration": 2},
                {"asset_id": "a", "kind": "video", "start": 2, "duration": 2},
            ],
        }
    )
    xml = tmp_path / "composition.mlt"
    compile_mlt(composition, {"a": Path("a.mkv")}, xml)
    root = ET.parse(xml).getroot()
    assert [
        item.attrib["producer"] for item in root.find("playlist[@id='layer0']")
    ] == [
        "source0",
        "source0",
    ]
    assert len(root.findall("producer")) == 2  # background plus one video decoder
