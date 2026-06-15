# modules/emotion_module.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

class EmotionAnalyser:

    def analyse_text(self, text: str) -> dict:
        """
        Analyse text for emotional state and psychological signals.
        Works on any text — statements, messages, descriptions.
        """

        prompt = f"""
You are an expert psychologist and emotion analyst.
Analyse the following text for emotional and psychological signals.

For each emotion or psychological state you detect, respond exactly like this:

EMOTION: [name of emotion]
INTENSITY: [0-100]
EVIDENCE: [exact words or phrases that indicate this]
INTERPRETATION: [what this means psychologically]
---

Then at the end provide:

DOMINANT_EMOTION: [single strongest emotion]
STRESS_LEVEL: [0-100]
DECEPTION_RISK: [0-100 — how likely the person is hiding something]
MENTAL_STATE: [one sentence summary of overall psychological state]
PSYCHOLOGICAL_PROFILE: [2-3 sentences about this person's psychological pattern]

Text to analyse:
{text}
"""

        response = client.chat.completions.create(
            model=MODEL_NAME,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}]
        )

        raw = response.choices[0].message.content
        return {
            "raw_analysis": raw,
            "parsed": self._parse_emotions(raw)
        }

    def _parse_emotions(self, text: str) -> dict:
        """Parse emotion analysis into structured data"""
        lines = text.split("\n")
        emotions = []
        current = {}
        dominant = ""
        stress = 0
        deception = 0
        mental_state = ""
        profile = ""

        for line in lines:
            line = line.strip()
            if line.startswith("EMOTION:"):
                if current:
                    emotions.append(current)
                current = {"emotion": line.replace("EMOTION:", "").strip()}
            elif line.startswith("INTENSITY:"):
                try:
                    current["intensity"] = int(
                        line.replace("INTENSITY:", "").strip()
                    )
                except:
                    current["intensity"] = 0
            elif line.startswith("EVIDENCE:"):
                current["evidence"] = line.replace("EVIDENCE:", "").strip()
            elif line.startswith("INTERPRETATION:"):
                current["interpretation"] = line.replace(
                    "INTERPRETATION:", ""
                ).strip()
            elif line.startswith("DOMINANT_EMOTION:"):
                dominant = line.replace("DOMINANT_EMOTION:", "").strip()
            elif line.startswith("STRESS_LEVEL:"):
                try:
                    stress = int(line.replace("STRESS_LEVEL:", "").strip())
                except:
                    stress = 0
            elif line.startswith("DECEPTION_RISK:"):
                try:
                    deception = int(
                        line.replace("DECEPTION_RISK:", "").strip()
                    )
                except:
                    deception = 0
            elif line.startswith("MENTAL_STATE:"):
                mental_state = line.replace("MENTAL_STATE:", "").strip()
            elif line.startswith("PSYCHOLOGICAL_PROFILE:"):
                profile = line.replace("PSYCHOLOGICAL_PROFILE:", "").strip()

        if current:
            emotions.append(current)

        emotions.sort(
            key=lambda x: x.get("intensity", 0), reverse=True
        )

        return {
            "emotions": emotions,
            "dominant_emotion": dominant,
            "stress_level": stress,
            "deception_risk": deception,
            "mental_state": mental_state,
            "psychological_profile": profile
        }

    def get_summary(self, parsed: dict) -> str:
        """Get clean summary for feeding into main investigation"""
        summary = []
        summary.append(
            f"DOMINANT EMOTION: {parsed['dominant_emotion']}"
        )
        summary.append(
            f"STRESS LEVEL: {parsed['stress_level']}%"
        )
        summary.append(
            f"DECEPTION RISK: {parsed['deception_risk']}%"
        )
        summary.append(
            f"MENTAL STATE: {parsed['mental_state']}"
        )
        summary.append(
            f"PROFILE: {parsed['psychological_profile']}"
        )
        summary.append("\nEMOTIONS DETECTED:")
        for e in parsed["emotions"]:
            summary.append(
                f"  [{e.get('intensity',0)}%] "
                f"{e.get('emotion','?')} — "
                f"{e.get('interpretation','?')}"
            )
        return "\n".join(summary)