
import os
import face_recognition
import pickle
from PIL import UnidentifiedImageError

# Dataset folder

dataset_path = "E:/FaceRecognitionAttendance/dataset"
encodings_file = "encodings.pkl"

# Dictionary to store face encodings

all_face_encodings = {}

# Loop through images

for filename in os.listdir(dataset_path):
    if filename.lower().endswith((".jpg", ".jpeg", ".png")):
        path = os.path.join(dataset_path, filename)
        try:
            image = face_recognition.load_image_file(path)
            encodings = face_recognition.face_encodings(image)
            if encodings:
                all_face_encodings[filename] = encodings[0]
                print(f"[INFO] Encodings added for {filename}")
            else:
                print(f"[WARNING] No face found in {filename}")

        except FileNotFoundError:
            print(f"[ERROR] File not found: {path}")
        except UnidentifiedImageError:
            print(f"[ERROR] Cannot identify image file: {path}")
        except Exception as e:
            print(f"[ERROR] Unexpected error for {filename}: {e}")

# Save encodings

if all_face_encodings:
    with open(encodings_file, "wb") as f:
        pickle.dump(all_face_encodings, f)
    print(f"[INFO] All face encodings saved to {encodings_file}")
else:
    print("[INFO] No face encodings found. Nothing saved.")
