
from pathlib import Path
import argparse
import json

import numpy as np
import matplotlib

# Use a non-interactive backend so the API does not open plot windows.
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from PIL import Image, ImageOps, UnidentifiedImageError


# DermAI W2.4 preprocessing configuration
PREPROCESSING_VERSION = "1.0.0"

SUPPORTED_FORMATS = {"JPEG", "PNG"}
TARGET_SIZE = (224, 224)
MIN_DIMENSION = 32
MAX_FILE_SIZE_MB = 5

RESIZE_METHOD = Image.Resampling.LANCZOS
PADDING_COLOR = (0, 0, 0)


def load_and_validate_image(image_path):
    """Load and validate an image's format, size and dimensions."""

    path = Path(image_path)

    if not path.is_file():
        raise ValueError(f"File not found: {path}")

    file_size = path.stat().st_size

    if file_size == 0:
        raise ValueError("Image file is empty.")

    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise ValueError("Image exceeds the 5 MB size limit.")

    try:
        # Verify genuine image format and file integrity.
        with Image.open(path) as check_image:
            image_format = check_image.format
            check_image.verify()

        if image_format not in SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported format: {image_format}. "
                f"Supported formats: {sorted(SUPPORTED_FORMATS)}"
            )

        # Reopen after verify().
        with Image.open(path) as image:
            # Correct image orientation using EXIF metadata.
            image = ImageOps.exif_transpose(image)
            image.load()

            if image.width < MIN_DIMENSION or image.height < MIN_DIMENSION:
                raise ValueError(
                    f"Image dimensions must be at least "
                    f"{MIN_DIMENSION} x {MIN_DIMENSION} pixels."
                )

            # Convert grayscale/RGBA images to RGB.
            image = image.convert("RGB")

            return image.copy(), image_format

    except (UnidentifiedImageError, OSError) as error:
        raise ValueError(
            "Corrupted or invalid image file."
        ) from error


def preprocess_image(image):
    """
    Resize to 224x224 while preserving aspect ratio.
    Add padding to avoid image distortion.
    Normalize RGB pixel values to float32 range [0, 1].
    """

    original = image.copy()

    resized = ImageOps.pad(
        image,
        TARGET_SIZE,
        method=RESIZE_METHOD,
        color=PADDING_COLOR,
        centering=(0.5, 0.5)
    )

    normalized = np.asarray(
        resized,
        dtype=np.float32
    ) / 255.0

    return original, resized, normalized


def assess_image_quality(image):
    """
    Calculate basic image quality measurements.

    Thresholds are not calibrated yet.
    No automatic medical suitability decision is made.
    """

    gray = np.asarray(
        image.convert("L"),
        dtype=np.float64
    )

    height, width = gray.shape

    brightness_mean = float(np.mean(gray))
    contrast_std = float(np.std(gray))

    # Laplacian variance for basic blur assessment.
    padded = np.pad(gray, 1, mode="edge")

    laplacian = (
        padded[:-2, 1:-1]
        + padded[2:, 1:-1]
        + padded[1:-1, :-2]
        + padded[1:-1, 2:]
        - 4 * gray
    )

    blur_score = float(np.var(laplacian))

    return {
        "original_width": int(width),
        "original_height": int(height),

        "resolution_status": (
            "meets_minimum"
            if width >= MIN_DIMENSION and height >= MIN_DIMENSION
            else "below_minimum"
        ),

        "brightness_mean": brightness_mean,
        "brightness_range": "0-255",
        "contrast_standard_deviation": contrast_std,
        "blur_laplacian_variance": blur_score,

        "thresholds_calibrated": False,
        "quality_status": "manual_review_required",
        "lesion_visibility": "requires_manual_confirmation",
        "background_interference": "not_automatically_assessed",

        "note": (
            "Quality measurements are recorded for review. "
            "Brightness, contrast and blur thresholds require "
            "calibration using representative images."
        )
    }


def visualize_images(
    original,
    resized,
    normalized,
    output_path,
    show=False
):
    """Save a side-by-side preprocessing visualization."""

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))

    axes[0].imshow(original)
    axes[0].set_title(
        f"Original\n{original.width} x {original.height}"
    )

    axes[1].imshow(resized)
    axes[1].set_title(
        f"Resized with padding\n"
        f"{TARGET_SIZE[0]} x {TARGET_SIZE[1]}"
    )

    axes[2].imshow(np.clip(normalized, 0, 1))
    axes[2].set_title("Normalized\nRGB values: 0 to 1")

    for axis in axes:
        axis.axis("off")

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight"
    )

    if show:
        plt.show()

    plt.close(fig)


def process_image(image_path, output_dir="preprocessing_output"):
    """
    Validate, preprocess and save outputs.

    Returns output paths and metadata so the FastAPI backend
    can associate processed files with a case and uploaded image.
    """

    image_path = Path(image_path)
    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Step 1: Validate and load original image.
    image, detected_format = load_and_validate_image(image_path)

    original_file_size = image_path.stat().st_size

    # Steps 5, 6 and 7: RGB, resize and normalization.
    original, resized, normalized = preprocess_image(image)

    # Output file paths.
    image_output = output_dir / "resized_image.png"

    chart_output = (
        output_dir / "preprocessing_visualization.png"
    )

    array_output = (
        output_dir / "normalized_image.npy"
    )

    report_output = (
        output_dir / "preprocessing_report.json"
    )

    # Save processed RGB image.
    resized.save(image_output, format="PNG")

    # Save normalized NumPy array.
    np.save(array_output, normalized)

    # Save visualization without opening a window.
    visualize_images(
        original,
        resized,
        normalized,
        chart_output,
        show=False
    )

    # Step 4: Quality assessment.
    quality_report = assess_image_quality(original)

    # Generate preprocessing report.
    report = {
        "preprocessing_version": PREPROCESSING_VERSION,

        "input_file": image_path.name,
        "source_file_size_bytes": original_file_size,
        "detected_format": detected_format,

        "original_dimensions": [
            original.width,
            original.height
        ],

        "processed_dimensions": list(TARGET_SIZE),
        "channels": 3,

        "resize_strategy": (
            "Aspect ratio preserved using padding"
        ),

        "interpolation": "LANCZOS",
        "padding_color": "Black (RGB 0, 0, 0)",

        "normalization": (
            "float32 RGB pixel values divided by 255"
        ),

        "normalized_min": float(normalized.min()),
        "normalized_max": float(normalized.max()),
        "array_shape": list(normalized.shape),
        "array_dtype": str(normalized.dtype),

        "quality_assessment": quality_report,

        "output_files": {
            "processed_image": image_output.name,
            "normalized_array": array_output.name,
            "visualization": chart_output.name,
            "report": report_output.name
        },

        "model_prediction": None,

        "note": (
            "Preprocessing only; no AI prediction was generated."
        )
    }

    # Save JSON report.
    report_output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nPreprocessing completed successfully!")

    print(json.dumps(report, indent=2))

    print(f"\nSaved resized image: {image_output}")
    print(f"Saved normalized array: {array_output}")
    print(f"Saved visualization: {chart_output}")
    print(f"Saved report: {report_output}")

    # Return paths and metadata for backend integration.
    return {
        "processed_image_path": str(image_output),
        "normalized_array_path": str(array_output),
        "visualization_path": str(chart_output),
        "report_path": str(report_output),

        "width": TARGET_SIZE[0],
        "height": TARGET_SIZE[1],
        "channels": 3,

        "preprocessing_version": PREPROCESSING_VERSION,
        "detected_format": detected_format,
        "original_file_size": original_file_size,

        "report": report
    }


def main():
    parser = argparse.ArgumentParser(
        description=(
            "DermAI W2.4 image validation and preprocessing"
        )
    )

    parser.add_argument(
        "image",
        help="Path to an input JPEG or PNG image"
    )

    parser.add_argument(
        "--output-dir",
        default="preprocessing_output",
        help="Directory for processed outputs"
    )

    args = parser.parse_args()

    try:
        process_image(
            args.image,
            args.output_dir
        )

    except (ValueError, OSError) as error:
        print(f"Preprocessing failed: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
