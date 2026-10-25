from pathlib import Path

from PIL import Image


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    source = root / "GREEN.png"
    destination = root / "backend" / "assets" / "galala_logo.jpeg"
    destination.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(source).convert("RGB")
    image.save(destination, "JPEG", quality=90)
