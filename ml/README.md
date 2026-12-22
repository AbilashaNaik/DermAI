# DermAI W2.4: Image Validation and Preprocessing Prototype

## 1. Objective

The objective of this task is to validate input images and prepare them for a future DermAI deep-learning pipeline. The prototype loads images, checks their validity, resizes them, normalizes pixel values, and generates visual and machine-readable outputs.

## 2. Technologies Used

- Python
- Pillow (PIL) for image loading, format validation, resizing, and RGB conversion
- NumPy for numerical arrays and normalization
- Matplotlib for visualization

## 3. Preprocessing Configuration

| Setting | Configuration |
|---|---|
| Supported formats | JPEG, PNG, WEBP |
| Maximum file size | 5 MB |
| Minimum dimensions | 32 × 32 pixels |
| Target dimensions | 224 × 224 pixels |
| Colour channels | RGB (3 channels) |
| Resize method | LANCZOS |
| Normalization | Pixel values divided by 255 |
| Output data type | float32 |
| Normalized value range | 0 to 1 |

These are initial prototype settings. The final image size and normalization must be confirmed against the selected AI model's requirements.

## 4. Implemented Features

- Checks whether the input file exists and is not empty.
- Rejects files larger than 5 MB.
- Checks the image file format.
- Handles corrupted or unreadable image files.
- Rejects images smaller than 32 × 32 pixels.
- Corrects image orientation using available EXIF orientation metadata.
- Converts images to RGB.
- Resizes valid images to 224 × 224 pixels.
- Converts pixel values to float32 and normalizes them to the range 0–1.
- Generates a visualization comparing the original, resized, and normalized images.
- Saves a JSON report containing image dimensions and preprocessing details.

## 5. How to Run

Run these commands from the root of the DermAI project directory, where the `ml` folder is located.

Install dependencies:

```bash
python -m pip install pillow matplotlib numpy
```

Run preprocessing using a valid image:

```bash
python ml/preprocessing.py "uploads/d637480b-c25b-4f18-9e0c-c194f9c18aa3.png"
```

The example filename refers to a previously tested upload. If it is unavailable, replace it with the path to another valid JPEG, PNG, or WEBP image.

## 6. Output Files

The script creates a `preprocessing_output` directory containing:

- `resized_image.png` — the resized RGB image.
- `normalized_image.npy` — the normalized numerical array.
- `preprocessing_visualization.png` — a comparison of original, resized, and normalized images.
- `preprocessing_report.json` — a report of the preprocessing configuration and output details.

The normalized array has the expected shape `(224, 224, 3)` and data type `float32`.

## 7. Verification Performed

- Successfully ran preprocessing on a previously uploaded valid PNG image.
- Generated the resized image, normalized array, visualization, and JSON report.
- Tested a text file as invalid image input; the program rejected it with a controlled error message.
- Tested a missing input path; the program reported that the file could not be found.

The successful image run and invalid-text-file rejection were observed during development. Other boundary conditions, such as files larger than 5 MB and images smaller than 32 × 32 pixels, have not yet been separately verified.

## 8. Assumptions and Design Choices

- The prototype accepts JPEG, PNG, and WEBP images.
- RGB is used to provide a consistent three-channel input.
- The 224 × 224 target size is an initial configuration for a possible deep-learning model.
- Dividing pixel values by 255 converts the original 8-bit pixel range into 0–1.
- This operation does not learn parameters from a dataset, so it does not fit preprocessing statistics on training or evaluation data.
- The script performs preprocessing only and does not generate skin-disease predictions.

## 9. Limitations

- The AI model has not been integrated into this prototype.
- The final input dimensions and normalization method depend on the selected model architecture.
- Resizing directly to a square may change the original image's aspect ratio.
- This prototype does not perform skin-lesion segmentation, colour calibration, or clinical image quality assessment.
- Successful file validation does not establish that an image is medically suitable for diagnosis.

## 10. Implemented vs. Planned

**Implemented:** Image loading, basic format and dimension checks, corrupted-file handling, RGB conversion, resizing, normalization, visualization, output saving, and JSON reporting.

**Planned:** Integration with the selected model, confirmation of model-specific preprocessing requirements, broader automated tests, and evaluation using an appropriate test dataset.

## 11. Reproducibility

To reproduce the result:

1. Open the DermAI project root directory.
2. Install the required Python libraries.
3. Provide a valid JPEG, PNG, or WEBP image.
4. Run the preprocessing script using the command shown above.
5. Inspect the generated output files and JSON report.

## 12. Sources

- Pillow documentation: https://pillow.readthedocs.io/
- NumPy documentation: https://numpy.org/doc/
- Matplotlib documentation: https://matplotlib.org/stable/

This document describes the current prototype implementation and the tests actually performed. It does not claim that AI inference or clinical diagnosis has been implemented.