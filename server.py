# server.py
import eventlet
eventlet.monkey_patch()   # MUST be called before other imports that create threads/sockets

import base64
import io
import traceback
from typing import Optional

import cv2
import numpy as np
from PIL import Image
from flask import Flask, send_from_directory, render_template
from flask_socketio import SocketIO
import mediapipe as mp

from snake_game import SnakeGame

# -------- Flask + SocketIO setup --------
app = Flask(__name__, static_folder="static", template_folder="templates")
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*")

# -------- MediaPipe hands (single instance) --------
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6,
)

# -------- Game instance (headless pygame surface) --------
game = SnakeGame(width=400, height=400, block=20)

# -------- HTTP routes --------
@app.route("/")
def index():
    # Serve the main page (templates/index.html)
    try:
        return render_template("index.html")
    except Exception:
        # fallback to simple text if template absent
        return "✅ Flask server is running — Snake Game backend active!"

# serve static files (optional)
@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)

# -------- Utilities: decode/encode images --------
def decode_base64_image(data_url: str) -> Optional[np.ndarray]:
    """Decode data URL (data:image/jpeg;base64,...) into BGR numpy array for OpenCV."""
    try:
        header, encoded = data_url.split(",", 1)
        img_bytes = base64.b64decode(encoded)
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        arr = np.array(img)  # RGB HxWx3
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        return bgr
    except Exception:
        return None

def encode_image_to_dataurl(np_img: np.ndarray) -> str:
    """Encode HxWx3 (RGB or BGR) numpy array to JPEG data URL (base64)."""
    # Ensure it's in RGB for PIL
    if np_img.shape[2] == 3:
        # assume current array is RGB; convert to JPEG via PIL
        img = Image.fromarray(np_img.astype("uint8"))
    else:
        img = Image.fromarray(np_img.astype("uint8"))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

# -------- Socket.IO event handlers --------
@socketio.on("connect")
def handle_connect():
    print("🔗 Client connected")

@socketio.on("disconnect")
def handle_disconnect():
    print("❌ Client disconnected")

@socketio.on("frame")
def handle_frame(data):
    """
    Client sends {'image': 'data:image/jpeg;base64,...'} via Socket.IO 'frame' event.
    We:
      - decode
      - run MediaPipe to detect hand landmarks
      - infer a basic direction string (UP/DOWN/LEFT/RIGHT) from wrist and index tip
      - update the SnakeGame
      - render game frame and emit back as 'game_frame'
    """
    try:
        if not isinstance(data, dict) or "image" not in data:
            return

        bgr = decode_base64_image(data["image"])
        if bgr is None:
            print("⚠️ Could not decode incoming image")
            return

        # Prepare image for MediaPipe (RGB)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        direction = None
        if result.multi_hand_landmarks:
            lms = result.multi_hand_landmarks[0]
            # wrist index 0, index_tip index 8 (normalized coords)
            wrist = lms.landmark[0]
            index_tip = lms.landmark[8]
            dx = index_tip.x - wrist.x
            dy = index_tip.y - wrist.y
            # simple thresholds — tune as needed
            thresh = 0.06
            if abs(dx) > abs(dy):
                if dx > thresh:
                    direction = "RIGHT"
                elif dx < -thresh:
                    direction = "LEFT"
            else:
                if dy < -thresh:
                    direction = "UP"
                elif dy > thresh:
                    direction = "DOWN"

        # update game direction
        if direction:
            game.set_direction(direction)

        # step the game and render
        game.step()
        frame_rgb = game.render()  # returns HxWx3 (RGB)
        # encode as data url and send back to client
        dataurl = encode_image_to_dataurl(frame_rgb)
        socketio.emit("game_frame", {"image": dataurl})

    except Exception:
        traceback.print_exc()

# -------- Optional helper endpoint for testing connectivity --------
@app.route("/api/ping")
def ping():
    return {"status": "ok", "game_score": game.score if hasattr(game, "score") else None}

# Note: do NOT call socketio.run(...) here. Use run.py as the entrypoint to start the server.
# run.py should contain:
# from server import socketio, app
# if __name__ == "__main__":
#     socketio.run(app, host="0.0.0.0", port=5000, debug=False)
