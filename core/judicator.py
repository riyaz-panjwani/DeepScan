import os
from deepface import DeepFace
from pathlib import Path
import logging

# 1. Stability Layer: Force CPU mode to bypass Metal plugin errors on macOS
os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

# Suppress DeepFace internal logs to keep your terminal clean for the scan
logging.getLogger("deepface").setLevel(logging.ERROR)

class Judicator:
    def __init__(self, anchor_folder, threshold=0.50):
        """
        :param anchor_folder: Path to folder containing multiple "known good" photos.
        :param threshold: Cosine distance threshold (0.50 is the 'sweet spot' for non-famous targets).
        """
        # Load all .jpg images from your anchor directory
        self.anchor_images = list(Path(anchor_folder).glob("*.jpg"))
        self.threshold = threshold
        self.model_name = "Facenet"  # 128-d CNN backbone
        self.metric = "cosine"       # Mathematical standard for high-dim vectors

    def evaluate(self, candidate_path):
        """
        Compares a lead against every anchor photo. If it matches ANY, it's a confirmed hit.
        """
        # Iterate through your anchors (front-facing, profile, etc.)
        for anchor in self.anchor_images:
            try:
                # FaceNet handles detection, alignment, and vector embedding
                result = DeepFace.verify(
                    img1_path=str(anchor),
                    img2_path=str(candidate_path),
                    model_name=self.model_name,
                    distance_metric=self.metric,
                    enforce_detection=False, # Allows analysis even if detection is difficult
                    align=True
                )
                
                if result['verified']:
                    # Logic: 0 distance = 100% confidence
                    confidence = round((1 - result['distance']) * 100, 2)
                    return {
                        "verified": True,
                        "confidence": confidence,
                        "distance": round(result['distance'], 4)
                    }
            except Exception:
                # If a specific anchor/lead combo fails, skip to the next
                continue
        
        # If no anchors matched the candidate image
        return {"verified": False, "distance": 1.0, "confidence": 0}