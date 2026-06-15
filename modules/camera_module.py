# modules/camera_module.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import base64
import numpy as np
from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

class CameraAnalyser:

    def encode_frame(self, frame) -> str:
        """Convert cv2 frame to base64 string"""
        _, buffer = cv2.imencode('.jpg', frame)
        return base64.b64encode(buffer).decode('utf-8')

    def extract_frames(self, video_path: str, max_frames: int = 10) -> list:
        """Extract evenly spaced frames from video"""
        cap = cv2.VideoCapture(video_path)
        frames = []
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)

        if total_frames <= 0:
            cap.release()
            return frames

        interval = max(1, total_frames // max_frames)
        frame_count = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % interval == 0:
                frames.append({
                    "frame": frame,
                    "timestamp": round(frame_count / fps, 2) if fps > 0 else 0
                })
            frame_count += 1
            if len(frames) >= max_frames:
                break

        cap.release()
        return frames

    def analyse_frame_with_llm(self, frame, timestamp: float = 0) -> dict:
        """Analyse a single frame using LLM vision"""
        _, buffer = cv2.imencode('.jpg', frame)
        img_base64 = base64.b64encode(buffer).decode('utf-8')

        prompt = f"""
You are an expert in facial expression analysis and psychology.
Analyse this image carefully.

At timestamp {timestamp} seconds, identify:

EXPRESSION: [dominant facial expression]
EMOTION: [primary emotion — happy/sad/angry/fearful/surprised/disgusted/neutral]
STRESS_LEVEL: [0-100]
CONFIDENCE_LEVEL: [0-100]
DECEPTION_SIGNALS: [yes/no]
EYE_CONTACT: [direct/avoidant/nervous]
MICRO_EXPRESSIONS: [any brief expressions detected]
BODY_LANGUAGE: [tense/relaxed/defensive/open]
PSYCHOLOGICAL_NOTE: [one sentence professional interpretation]
"""

        try:
            response = client.chat.completions.create(
               model="meta-llama/llama-4-scout-17b-16e-instruct",
                max_tokens=500,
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
            raw = response.choices[0].message.content
            return {
                "timestamp": timestamp,
                "raw": raw,
                "parsed": self._parse_frame_analysis(raw)
            }
        except Exception as e:
            return {
                "timestamp": timestamp,
                "raw": str(e),
                "parsed": {
                    "emotion": "unknown",
                    "stress_level": 0,
                    "error": str(e)
                }
            }

    def _parse_frame_analysis(self, text: str) -> dict:
        """Parse frame analysis into structured data"""
        result = {}
        lines = text.split("\n")
        for line in lines:
            line = line.strip()
            if line.startswith("EXPRESSION:"):
                result["expression"] = line.replace("EXPRESSION:", "").strip()
            elif line.startswith("EMOTION:"):
                result["emotion"] = line.replace("EMOTION:", "").strip()
            elif line.startswith("STRESS_LEVEL:"):
                try:
                    result["stress_level"] = int(
                        line.replace("STRESS_LEVEL:", "").strip()
                    )
                except:
                    result["stress_level"] = 0
            elif line.startswith("CONFIDENCE_LEVEL:"):
                try:
                    result["confidence_level"] = int(
                        line.replace("CONFIDENCE_LEVEL:", "").strip()
                    )
                except:
                    result["confidence_level"] = 0
            elif line.startswith("DECEPTION_SIGNALS:"):
                result["deception_signals"] = line.replace(
                    "DECEPTION_SIGNALS:", ""
                ).strip()
            elif line.startswith("EYE_CONTACT:"):
                result["eye_contact"] = line.replace(
                    "EYE_CONTACT:", ""
                ).strip()
            elif line.startswith("MICRO_EXPRESSIONS:"):
                result["micro_expressions"] = line.replace(
                    "MICRO_EXPRESSIONS:", ""
                ).strip()
            elif line.startswith("BODY_LANGUAGE:"):
                result["body_language"] = line.replace(
                    "BODY_LANGUAGE:", ""
                ).strip()
            elif line.startswith("PSYCHOLOGICAL_NOTE:"):
                result["psychological_note"] = line.replace(
                    "PSYCHOLOGICAL_NOTE:", ""
                ).strip()
        return result

    def analyse_video(self, video_path: str) -> dict:
        """Analyse full video frame by frame"""
        print(f"Analysing video: {video_path}")
        frames = self.extract_frames(video_path, max_frames=8)

        if not frames:
            return {
                "error": "Could not extract frames from video",
                "summary": "Video analysis failed"
            }

        print(f"Extracted {len(frames)} frames — analysing...")
        frame_analyses = []

        for i, frame_data in enumerate(frames):
            print(f"Analysing frame {i+1}/{len(frames)}...")
            analysis = self.analyse_frame_with_llm(
                frame_data["frame"],
                frame_data["timestamp"]
            )
            frame_analyses.append(analysis)

        summary = self._build_video_summary(frame_analyses)

        return {
            "total_frames": len(frame_analyses),
            "frame_analyses": frame_analyses,
            "summary": summary,
            "emotion_timeline": [
                {
                    "time": f["timestamp"],
                    "emotion": f["parsed"].get("emotion", "unknown"),
                    "stress": f["parsed"].get("stress_level", 0)
                }
                for f in frame_analyses
            ]
        }

    def analyse_webcam_capture(self, image_path: str) -> dict:
        """Analyse a single captured webcam image"""
        frame = cv2.imread(image_path)
        if frame is None:
            return {"error": "Could not read image"}
        return self.analyse_frame_with_llm(frame, timestamp=0)

    def _build_video_summary(self, analyses: list) -> str:
        """Build overall summary from all frame analyses"""
        if not analyses:
            return "No frames analysed"

        emotions = [
            a["parsed"].get("emotion", "unknown")
            for a in analyses
            if "parsed" in a
        ]

        stress_levels = [
            a["parsed"].get("stress_level", 0)
            for a in analyses
            if "parsed" in a
        ]

        deception = [
            a["parsed"].get("deception_signals", "no")
            for a in analyses
            if "parsed" in a
        ]

        avg_stress = (
            sum(stress_levels) / len(stress_levels)
            if stress_levels else 0
        )
        dominant_emotion = (
            max(set(emotions), key=emotions.count)
            if emotions else "unknown"
        )
        deception_detected = any(
            "yes" in d.lower() for d in deception
        )

        summary = (
            f"VIDEO ANALYSIS SUMMARY:\n"
            f"Frames analysed: {len(analyses)}\n"
            f"Dominant emotion: {dominant_emotion}\n"
            f"Average stress level: {round(avg_stress)}%\n"
            f"Deception signals: "
            f"{'YES — detected in multiple frames' if deception_detected else 'No clear signals'}\n"
            f"Emotion progression: {' → '.join(emotions)}"
        )

        return summary


if __name__ == "__main__":
    analyser = CameraAnalyser()
    print("Camera module loaded successfully")
    print("Ready to analyse video files and webcam captures")