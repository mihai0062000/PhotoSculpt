"""Pin Google's Face Landmarker asset in the Modal CPU image."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

url = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
with urlopen(url, timeout=90) as response:
    data = response.read()
if sha256(data).hexdigest() != "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff":
    raise RuntimeError("Unexpected face landmark model")
Path("/opt/face.task").write_bytes(data)
