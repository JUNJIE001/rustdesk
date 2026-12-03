"""Apply custom branding before a Windows build.

- Bakes the self-hosted ID/relay server and its public key into the client.
- If branding/logo.png exists, generates every Windows icon from it.
- If branding/logo-header.png exists, uses it as the home-page header logo (max 300x60).

Usage: python branding/apply_branding.py --server HOST --key PUBKEY
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRANDING = ROOT / "branding"
CONFIG_RS = ROOT / "libs" / "hbb_common" / "src" / "config.rs"

ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
TRAY_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48)]


def replace_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        sys.exit(f"error: expected exactly one '{what}' in {CONFIG_RS}, found {text.count(old)}")
    return text.replace(old, new)


def patch_server(server: str, key: str) -> None:
    text = CONFIG_RS.read_text(encoding="utf-8")
    text = replace_once(
        text,
        'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
        f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{server}"];',
        "RENDEZVOUS_SERVERS",
    )
    text = replace_once(
        text,
        'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";',
        f'pub const RS_PUB_KEY: &str = "{key}";',
        "RS_PUB_KEY",
    )
    CONFIG_RS.write_text(text, encoding="utf-8")
    print(f"server baked in: {server}")


def patch_outgoing_only() -> None:
    # Same switch a custom client's conn-type=outgoing sets: control others only,
    # never accept incoming connections, hide this machine's ID/password panel.
    text = CONFIG_RS.read_text(encoding="utf-8")
    text = replace_once(
        text,
        "pub static ref HARD_SETTINGS: RwLock<HashMap<String, String>> = Default::default();",
        "pub static ref HARD_SETTINGS: RwLock<HashMap<String, String>> = "
        'RwLock::new(HashMap::from([("conn-type".to_owned(), "outgoing".to_owned())]));',
        "HARD_SETTINGS",
    )
    CONFIG_RS.write_text(text, encoding="utf-8")
    print("variant: outgoing only (controller)")


def square(img):
    from PIL import Image

    w, h = img.size
    side = max(w, h)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(img, ((side - w) // 2, (side - h) // 2))
    return canvas


def apply_icons(logo_path: Path) -> None:
    from PIL import Image

    img = square(Image.open(logo_path).convert("RGBA"))
    big = img.resize((1024, 1024), Image.LANCZOS)

    def png(path: Path, size: int) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        big.resize((size, size), Image.LANCZOS).save(path, "PNG")
        print(f"wrote {path.relative_to(ROOT)}")

    def ico(path: Path, sizes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        big.save(path, format="ICO", sizes=sizes)
        print(f"wrote {path.relative_to(ROOT)}")

    # exe / installer / packer icons
    ico(ROOT / "res" / "icon.ico", ICO_SIZES)
    ico(ROOT / "flutter" / "windows" / "runner" / "resources" / "app_icon.ico", ICO_SIZES)
    ico(ROOT / "res" / "tray-icon.ico", TRAY_SIZES)
    # in-app icon (title bar, server page), tray and shortcuts read these assets first
    png(ROOT / "flutter" / "assets" / "icon.png", 256)
    ico(ROOT / "flutter" / "assets" / "icon.ico", ICO_SIZES)
    # other platforms' copies, kept consistent
    png(ROOT / "res" / "icon.png", 1024)
    png(ROOT / "res" / "mac-icon.png", 1024)
    png(ROOT / "res" / "32x32.png", 32)
    png(ROOT / "res" / "64x64.png", 64)
    png(ROOT / "res" / "128x128.png", 128)
    png(ROOT / "res" / "128x128@2x.png", 256)


def apply_header(header_path: Path) -> None:
    from PIL import Image

    img = Image.open(header_path).convert("RGBA")
    img.thumbnail((600, 120), Image.LANCZOS)  # 2x of the 300x60 display box
    out = ROOT / "flutter" / "assets" / "logo.png"
    img.save(out, "PNG")
    print(f"wrote {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--outgoing-only", action="store_true")
    args = parser.parse_args()

    patch_server(args.server, args.key)
    if args.outgoing_only:
        patch_outgoing_only()

    logo = BRANDING / "logo.png"
    if logo.exists():
        apply_icons(logo)
    else:
        print("branding/logo.png not found: keeping the stock icons")

    header = BRANDING / "logo-header.png"
    if header.exists():
        apply_header(header)


if __name__ == "__main__":
    main()
