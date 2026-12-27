"""Compare two independent, static sRGB PNG renders without tolerances."""
import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops
except ImportError:
    print("Falta Pillow. Instala Pillow en un entorno de Python aislado.", file=sys.stderr)
    sys.exit(2)


def read_render(path):
    raw = path.read_bytes()
    with Image.open(io.BytesIO(raw), formats=["PNG"]) as im:
        if getattr(im, "is_animated", False) or raw[24] > 8:
            raise ValueError(f"{path.name}: se requiere PNG estático de hasta 8 bits por canal")
        if im.width * im.height > 25_000_000:
            raise ValueError("El PNG supera el límite de 25 megapíxeles")
        im.load()
        profile = im.info.get("icc_profile")
        color = "sRGB" if "srgb" in im.info else "assumed-sRGB"
        if profile:
            from PIL import ImageCms
            color = ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(profile))).strip()
            if "srgb" not in color.lower().replace(" ", ""):
                raise ValueError(f"{path.name}: exportar en sRGB, perfil actual {color}")
        gamma = im.info.get("gamma")
        if gamma is not None and abs(gamma - 0.45455) > 0.001:
            raise ValueError(f"{path.name}: gamma incompatible con sRGB")
        chroma = im.info.get("chromaticity")
        srgb = (0.3127, 0.329, 0.64, 0.33, 0.3, 0.6, 0.15, 0.06)
        if chroma and any(abs(x - y) > 0.001 for x, y in zip(chroma, srgb)):
            raise ValueError(f"{path.name}: cromaticidad incompatible con sRGB")
        if "cICP" in im.info or b'cICP' in raw[8:raw.find(b'IDAT')]:
            raise ValueError(f"{path.name}: exportar como PNG sRGB convencional sin cICP")
        meta = dict(size=list(im.size), color=color, sha256=hashlib.sha256(raw).hexdigest())
        return im.convert("RGBA"), meta


def compare(args):
    if args.figma.samefile(args.flutter):
        raise ValueError("Se necesitan archivos independientes")
    a, source = read_render(args.figma)
    b, render = read_render(args.flutter)
    expected = tuple(map(int, args.size.split("x")))
    report = dict(figma=source, flutter=render, expected_px=expected, mode="RGBA8", tolerance=0)
    if a.size != expected or b.size != expected:
        report.update(status="SIZE_MISMATCH")
        return report, 2

    # Include alpha AND each RGB channel, even if both alphas are equal.
    channels = ImageChops.difference(a, b).split()
    peak = channels[0]
    for band in channels[1:]:
        peak = ImageChops.lighter(peak, band)
    total = a.width * a.height
    changed = total - peak.histogram()[0]
    mask = peak.point([0] + [255] * 255)
    areas = []
    if changed:
        for y in range(0, a.height, 64):
            for x in range(0, a.width, 64):
                rect = (x, y, min(x + 64, a.width), min(y + 64, a.height))
                count = mask.crop(rect).histogram()[255]
                if count:
                    areas.append(dict(box=rect, changed=count))
    areas.sort(key=lambda item: -item["changed"])
    report.update(status="DIFFERENT" if changed else "EXACT", total=total,
                  changed=changed, changed_percent=100 * changed / total,
                  max_channel_delta=peak.getextrema()[1],
                  bounds_xyxy_exclusive=mask.getbbox(), top_64px_tiles=areas[:6])
    args.out.mkdir(parents=True, exist_ok=False)
    Image.composite(Image.new("RGB", a.size, "#ff0077"),
                    b.convert("L").point(lambda v: v // 3).convert("RGB"),
                    mask).save(args.out / "diff.png")
    return report, int(bool(changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figma", type=Path)
    parser.add_argument("flutter", type=Path)
    parser.add_argument("--size", required=True, help="Physical width x height, e.g. 780x1688")
    parser.add_argument("--out", required=True, type=Path, help="New directory for this attempt")
    args = parser.parse_args()
    if not re.fullmatch("[1-9][0-9]*x[1-9][0-9]*", args.size):
        parser.error("--size debe tener el formato 780x1688")
    try:
        report, code = compare(args)
        if code == 2:
            args.out.mkdir(parents=True, exist_ok=False)
        data = json.dumps(report, indent=2)
        (args.out / "report.json").write_text(data + "\n", encoding="utf-8")
        print(data)
        return code
    except Exception as error:
        print(f"Comparación inválida: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
