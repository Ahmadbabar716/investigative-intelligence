# modules/live_camera.py
# Run separately: python modules/live_camera.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import time
import base64
from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

EMOTION_COLORS = {
    "happy":     (0, 255, 0),
    "sad":       (255, 0, 0),
    "angry":     (0, 0, 255),
    "fearful":   (0, 165, 255),
    "surprised": (255, 255, 0),
    "disgusted": (128, 0, 128),
    "neutral":   (255, 255, 255),
    "calm":      (0, 255, 128),
    "stressed":  (0, 100, 255),
    "unknown":   (128, 128, 128),
}

def analyse_frame(frame) -> dict:
    _, buffer = cv2.imencode(
        '.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60]
    )
    img_base64 = base64.b64encode(buffer).decode('utf-8')

    prompt = """
Analyse this face. Respond with ONLY these exact fields:

EMOTION: [one word: happy/sad/angry/fearful/surprised/neutral/calm/stressed]
STRESS: [0-100]
CONFIDENCE: [0-100]
DECEPTION: [yes/no]
NOTE: [5 words max]
"""

    try:
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            max_tokens=100,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{img_base64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        return parse_response(response.choices[0].message.content)
    except Exception as e:
        return {
            "emotion": "unknown",
            "stress": 0,
            "confidence": 0,
            "deception": "no",
            "note": "API error"
        }

def parse_response(text: str) -> dict:
    result = {
        "emotion": "unknown",
        "stress": 0,
        "confidence": 0,
        "deception": "no",
        "note": ""
    }
    for line in text.split("\n"):
        line = line.strip()
        if "EMOTION:" in line:
            result["emotion"] = line.split("EMOTION:")[-1].strip().lower()
        elif "STRESS:" in line:
            try:
                result["stress"] = int(
                    ''.join(filter(str.isdigit, line.split("STRESS:")[-1]))[:3]
                )
            except:
                pass
        elif "CONFIDENCE:" in line:
            try:
                result["confidence"] = int(
                    ''.join(filter(str.isdigit, line.split("CONFIDENCE:")[-1]))[:3]
                )
            except:
                pass
        elif "DECEPTION:" in line:
            result["deception"] = line.split("DECEPTION:")[-1].strip().lower()
        elif "NOTE:" in line:
            result["note"] = line.split("NOTE:")[-1].strip()
    return result

def draw_overlay(frame, emotion_data: dict, recording: bool, frame_count: int):
    h, w = frame.shape[:2]
    emotion = emotion_data.get("emotion", "unknown")
    color = EMOTION_COLORS.get(emotion, (255, 255, 255))

    # border
    if recording:
        cv2.rectangle(frame, (0,0), (w-1,h-1), (0,0,255), 6)
    else:
        cv2.rectangle(frame, (0,0), (w-1,h-1), color, 3)

    # top panel background
    cv2.rectangle(frame, (0,0), (w,110), (0,0,0), -1)
    cv2.rectangle(frame, (0,0), (w,110), color, 2)

    # emotion text
    cv2.putText(
        frame, f"EMOTION: {emotion.upper()}",
        (15, 35), cv2.FONT_HERSHEY_SIMPLEX,
        1.0, color, 2
    )

    # stress bar
    stress = emotion_data.get("stress", 0)
    bar_w = int((w - 40) * stress / 100)
    cv2.rectangle(frame, (15, 50), (w-15, 68), (50,50,50), -1)
    s_color = (
        (0,255,0) if stress < 40 else
        (0,165,255) if stress < 70 else
        (0,0,255)
    )
    if bar_w > 0:
        cv2.rectangle(frame, (15, 50), (15+bar_w, 68), s_color, -1)
    cv2.putText(
        frame, f"STRESS: {stress}%",
        (15, 88), cv2.FONT_HERSHEY_SIMPLEX,
        0.6, (255,255,255), 1
    )

    # confidence
    conf = emotion_data.get("confidence", 0)
    cv2.putText(
        frame, f"CONFIDENCE: {conf}%",
        (w//2, 88), cv2.FONT_HERSHEY_SIMPLEX,
        0.6, (255,255,255), 1
    )

    # deception
    dec = emotion_data.get("deception", "no")
    dec_color = (0,0,255) if "yes" in dec else (0,255,0)
    cv2.putText(
        frame, f"DECEPTION: {dec.upper()}",
        (w-220, 35), cv2.FONT_HERSHEY_SIMPLEX,
        0.65, dec_color, 2
    )

    # note at bottom
    note = emotion_data.get("note", "")
    if note:
        cv2.putText(
            frame, note,
            (15, h-40), cv2.FONT_HERSHEY_SIMPLEX,
            0.55, color, 1
        )

    # recording indicator
    if recording:
        cv2.circle(frame, (w-25, 25), 12, (0,0,255), -1)
        cv2.putText(
            frame, "REC",
            (w-75, 30), cv2.FONT_HERSHEY_SIMPLEX,
            0.65, (0,0,255), 2
        )
        cv2.putText(
            frame, f"Frames: {frame_count}",
            (15, h-65), cv2.FONT_HERSHEY_SIMPLEX,
            0.5, (0,0,255), 1
        )

    # controls
    cv2.putText(
        frame, "R=Record  S=Save photo  Q=Quit",
        (15, h-10), cv2.FONT_HERSHEY_SIMPLEX,
        0.45, (150,150,150), 1
    )

    return frame

def main():
    print("=" * 50)
    print("Investigative Intelligence — Live Camera")
    print("=" * 50)
    print("Controls:")
    print("  R — Start / Stop recording")
    print("  S — Save photo")
    print("  Q — Quit")
    print("=" * 50)
    print("Opening camera...")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Cannot open camera")
        return

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = None
    recording = False
    recorded_frames = []
    frame_count = 0
    rec_frame_count = 0

    ANALYSE_EVERY = 30
    emotion_data = {
        "emotion": "starting...",
        "stress": 0,
        "confidence": 0,
        "deception": "no",
        "note": "Initialising AI..."
    }

    last_analyse_time = 0

    print("Camera ready. Window opening...")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Cannot read from camera")
            break

        frame_count += 1

        # analyse every N frames
        if frame_count % ANALYSE_EVERY == 0:
            current_time = time.time()
            # rate limit protection — wait at least 3 seconds
            if current_time - last_analyse_time >= 3:
                print(f"Analysing... emotion: {emotion_data['emotion']}")
                small = cv2.resize(frame, (320, 240))
                emotion_data = analyse_frame(small)
                last_analyse_time = current_time
                print(
                    f"Result: {emotion_data['emotion']} | "
                    f"Stress: {emotion_data['stress']}% | "
                    f"Deception: {emotion_data['deception']}"
                )

        # record frames
        if recording:
            recorded_frames.append(frame.copy())
            rec_frame_count += 1

        # draw and show
        display = draw_overlay(
            frame.copy(), emotion_data,
            recording, rec_frame_count
        )
        cv2.imshow(
            "Investigative Intelligence — Live Camera",
            display
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q') or key == ord('Q'):
            print("Quitting...")
            break

        elif key == ord('r') or key == ord('R'):
            if not recording:
                recording = True
                recorded_frames = []
                rec_frame_count = 0
                print("Recording started...")
            else:
                recording = False
                if recorded_frames:
                    filename = f"recording_{int(time.time())}.mp4"
                    h, w = recorded_frames[0].shape[:2]
                    out = cv2.VideoWriter(
                        filename, fourcc, 20.0, (w, h)
                    )
                    for f in recorded_frames:
                        out.write(f)
                    out.release()
                    print(f"Video saved: {filename}")
                    print(
                        "Upload this video to the web app "
                        "for full investigation"
                    )
                print("Recording stopped")

        elif key == ord('s') or key == ord('S'):
            filename = f"photo_{int(time.time())}.jpg"
            cv2.imwrite(filename, frame)
            print(f"Photo saved: {filename}")

    cap.release()
    cv2.destroyAllWindows()
    print("Done.")

if __name__ == "__main__":
    main()