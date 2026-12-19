def extract_text_from_image(image_path: str) -> str:
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "OCR extras missing. Install: pip install pytesseract pillow"
        ) from exc
    return pytesseract.image_to_string(Image.open(image_path))
