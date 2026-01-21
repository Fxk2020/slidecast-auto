import os
from pdf2image import convert_from_path
from tqdm import tqdm

def extract_slides_from_pdf(pdf_path, output_dir, dpi=200):
    """
    Converts a PDF file into a sequence of images (PNG) saved in output_dir.
    """
    print(f"[PDF] Found PDF file: {pdf_path}")
    print(f"[PDF] Converting pages to images (DPI={dpi})...")

    try:
        # Convert PDF to list of PIL Images
        # fmt="png" creates higher quality slides than jpeg
        images = convert_from_path(pdf_path, dpi=dpi, fmt="png")
        
        if not images:
            print("[PDF] Error: No images extracted. Is the PDF empty?")
            return False

        os.makedirs(output_dir, exist_ok=True)
        
        print(f"[PDF] Saving {len(images)} slides to {output_dir}...")
        
        for i, image in enumerate(tqdm(images, unit="slide")):
            # Save as slide_001.png, slide_002.png, etc.
            filename = f"slide_{i+1:03d}.png"
            save_path = os.path.join(output_dir, filename)
            image.save(save_path, "PNG")
            
        print("[PDF] Extraction complete.")
        return True

    except Exception as e:
        print(f"[PDF] Error converting PDF: {e}")
        print("hint: Do you have poppler installed? (brew install poppler / apt-get install poppler-utils)")
        return False
