"""MLT XML translation for the canonical fixed composition."""

from pathlib import Path
import xml.etree.ElementTree as ET

from ...contracts.composition import Composition, Layer


def prop(element: ET.Element, key: str, value: object) -> None:
    ET.SubElement(element, "property", name=key).text = str(value)


def compile_mlt(
    composition: Composition,
    sources: dict[str, Path],
    output: Path,
    *,
    preview_size: tuple[int, int] | None = None,
) -> None:
    """Compile half-open frame ranges into MLT inclusive endpoints.

    Asset locators come only from the core, never caller-supplied engine XML.
    Layers are ordered bottom-to-top; audio-only layers are mixed explicitly.
    """
    width, height = preview_size or (composition.width, composition.height)
    if (
        width < 16
        or height < 16
        or width > composition.width
        or height > composition.height
        or width % 2
        or height % 2
    ):
        raise ValueError("Invalid preview dimensions")
    root = ET.Element("mlt", producer="main")
    ET.SubElement(
        root,
        "profile",
        description="NagiFlow D1 SDR",
        width=str(width),
        height=str(height),
        frame_rate_num="30",
        frame_rate_den="1",
        progressive="1",
        sample_aspect_num="1",
        sample_aspect_den="1",
        display_aspect_num=str(composition.width),
        display_aspect_den=str(composition.height),
        colorspace="709",
    )
    background = ET.SubElement(root, "producer", id="background")
    prop(background, "mlt_service", "color")
    prop(background, "resource", "black")
    base = ET.SubElement(root, "playlist", id="base")
    ET.SubElement(
        base,
        "entry",
        producer="background",
        **{"in": "0", "out": str(composition.duration - 1)},
    )
    producer_ids = []
    shared_video = {}
    for index, layer in enumerate(composition.layers):
        # Repeated unfiltered uses of one video trim share one producer. A
        # reference sequence can contain hundreds of identical clip entries;
        # reopening that many decoders on each scrub needlessly dominates seek.
        key = None
        if (
            layer.kind == "video"
            and not layer.gain_db
            and layer.opacity == 1
            and not layer.fade_in
            and not layer.fade_out
        ):
            key = (layer.asset_id, layer.source_in, layer.duration)
        if key is not None and key in shared_video:
            producer_ids.append(shared_video[key])
            continue
        producer_id = f"source{index}"
        producer_ids.append(producer_id)
        if key is not None:
            shared_video[key] = producer_id
        producer = ET.SubElement(root, "producer", id=producer_id)
        prop(producer, "mlt_service", "qimage" if layer.kind == "image" else "avformat")
        prop(producer, "resource", sources[layer.asset_id].resolve().as_posix())
        if layer.kind != "audio":
            prop(producer, "audio_index", -1)
        else:
            prop(producer, "video_index", -1)
        if layer.kind == "image":
            prop(producer, "ttl", composition.duration)
            prop(producer, "eof", "pause")
        if layer.gain_db or layer.opacity != 1 or layer.fade_in or layer.fade_out:
            effect = ET.SubElement(
                producer,
                "filter",
                **{
                    "in": str(layer.source_in),
                    "out": str(layer.source_in + layer.duration - 1),
                },
            )
            audio = layer.kind == "audio"
            prop(effect, "mlt_service", "volume" if audio else "brightness")
            high, low = (layer.gain_db, -100.0) if audio else (layer.opacity, 0.0)
            points = {
                0: low if layer.fade_in else high,
                layer.duration - 1: low if layer.fade_out else high,
            }
            if layer.fade_in:
                points[layer.fade_in - 1] = high
            if layer.fade_out:
                points[layer.duration - layer.fade_out] = high
            curve = ";".join(
                f"{frame}={value}" for frame, value in sorted(points.items())
            )
            prop(effect, "level" if audio else "alpha", curve)
            if not audio:
                prop(effect, "level", 1)
    # Consecutive non-overlapping clips of one kind occupy one MLT playlist.
    # Separate tracks for every clip force the compositor to process many empty
    # tracks at every frame, even when only one clip is visible.
    groups: list[list[tuple[int, Layer]]] = []
    for index, layer in enumerate(composition.layers):
        if (
            groups
            and groups[-1][-1][1].kind == layer.kind
            and groups[-1][-1][1].start + groups[-1][-1][1].duration <= layer.start
        ):
            groups[-1].append((index, layer))
        else:
            groups.append([(index, layer)])
    for group_index, group in enumerate(groups):
        playlist = ET.SubElement(root, "playlist", id=f"layer{group_index}")
        cursor = 0
        for source_index, layer in group:
            if layer.start > cursor:
                ET.SubElement(playlist, "blank", length=str(layer.start - cursor))
            ET.SubElement(
                playlist,
                "entry",
                producer=producer_ids[source_index],
                **{
                    "in": str(layer.source_in),
                    "out": str(layer.source_in + layer.duration - 1),
                },
            )
            cursor = layer.start + layer.duration
    tractor = ET.SubElement(
        root, "tractor", id="main", **{"in": "0", "out": str(composition.duration - 1)}
    )
    prop(tractor, "eof", "pause")
    ET.SubElement(tractor, "track", producer="base")
    for index, group in enumerate(groups):
        track = index + 1
        kind = group[0][1].kind
        ET.SubElement(
            tractor,
            "track",
            producer=f"layer{index}",
            hide="video" if kind == "audio" else "audio",
        )
        transition = ET.SubElement(
            tractor, "transition", **{"in": "0", "out": str(composition.duration - 1)}
        )
        prop(
            transition,
            "mlt_service",
            "mix" if kind == "audio" else "frei0r.cairoblend",
        )
        prop(transition, "a_track", 0)
        prop(transition, "b_track", track)
        if kind == "audio":
            prop(transition, "always_active", 1)
            prop(transition, "sum", 1)
    for caption in composition.captions:
        effect = ET.SubElement(
            tractor,
            "filter",
            **{
                "in": str(caption.start),
                "out": str(caption.start + caption.duration - 1),
            },
        )
        for key, value in {
            "mlt_service": "qtext",
            "argument": caption.text,
            "family": caption.family,
            "size": max(8, round(caption.size * height / composition.height)),
            "geometry": "0%/68%:100%x30%:100",
            "halign": "center",
            "valign": "middle",
            "fgcolour": "#ffffffff",
            "bgcolour": "#00000000",
            "olcolour": "#ff000000",
            "outline": 1,
        }.items():
            prop(effect, key, value)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
