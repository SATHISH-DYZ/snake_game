import cv2
import mediapipe as mp
import socketio
import time

# Connect to your Flask-SocketIO server
sio = socketio.Client()

try:
    sio.connect("http://54.82.18.175:5000")  # Change to your EC2 public IP if testing remotely
    print("✅ Connected to Flask server")
except Exception as e:
    print("❌ Connection failed:", e)

# MediaPipe setup
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)  # For local use, replace with video file if EC2
if not cap.isOpened():
    print("⚠️ No webcam found. Using static image for test.")
    cap = cv2.VideoCapture("static/test_hand.jpg")  # Example fallback image

with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7) as hands:
    prev_direction = ""
    while True:
        success, frame = cap.read()
        if not success:
            print("⚠️ Unable to read frame, exiting...")
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        h, w, _ = frame.shape
        direction = None

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                x = int(hand_landmarks.landmark[8].x * w)
                y = int(hand_landmarks.landmark[8].y * h)

                # Simple directional zones
                if x < w * 0.3:
                    direction = "LEFT"
                elif x > w * 0.7:
                    direction = "RIGHT"
                elif y < h * 0.3:
                    direction = "UP"
                elif y > h * 0.7:
                    direction = "DOWN"

                if direction and direction != prev_direction:
                    sio.emit('snake_move', {'direction': direction})
                    print(f"🖐️ Detected gesture: {direction}")
                    prev_direction = direction

        # Show frame locally (works only on local machine)
        cv2.imshow("Gesture Control", frame)
        if cv2.waitKey(5) & 0xFF == 27:
            break

cap.release()
cv2.destroyAllWindows()
