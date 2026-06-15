# modules/mental_health.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

class MentalHealthAnalyser:

    def analyse(self, text: str) -> dict:
        """
        Analyse text for mental health signals.
        Detects depression, anxiety, burnout, stress,
        trauma, suicidal ideation, and psychological crisis.
        """

        prompt = f"""
You are a clinical psychologist specialising in mental health 
assessment. Analyse the following text for mental health signals.

For each condition you detect, respond exactly like this:

CONDITION: [name of condition]
SEVERITY: [MILD / MODERATE / SEVERE]
CONFIDENCE: [0-100]
INDICATORS: [specific words, phrases or behaviours that indicate this]
CLINICAL_NOTE: [professional interpretation]
---

Then provide:

PRIMARY_CONCERN: [most serious mental health issue detected]
RISK_LEVEL: [LOW / MEDIUM / HIGH / CRITICAL]
STRESS_SCORE: [0-100]
DEPRESSION_SCORE: [0-100]
ANXIETY_SCORE: [0-100]
BURNOUT_SCORE: [0-100]
TRAUMA_INDICATORS: [yes/no and brief explanation]
RECOMMENDED_ACTION: [what should happen next for this person]
CLINICAL_SUMMARY: [2-3 sentence professional summary]

Text to analyse:
{text}

Important: Be clinically accurate. If no mental health issues 
are detected, state that clearly. Never over-diagnose.
"""

        response = client.chat.completions.create(
            model=MODEL_NAME,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}]
        )

        raw = response.choices[0].message.content
        return {
            "raw_analysis": raw,
            "parsed": self._parse(raw)
        }

    def _parse(self, text: str) -> dict:
        lines = text.split("\n")
        conditions = []
        current = {}
        primary = ""
        risk = ""
        stress = 0
        depression = 0
        anxiety = 0
        burnout = 0
        trauma = ""
        action = ""
        summary = ""

        for line in lines:
            line = line.strip()
            if line.startswith("CONDITION:"):
                if current:
                    conditions.append(current)
                current = {
                    "condition": line.replace("CONDITION:", "").strip()
                }
            elif line.startswith("SEVERITY:"):
                current["severity"] = line.replace(
                    "SEVERITY:", ""
                ).strip()
            elif line.startswith("CONFIDENCE:"):
                try:
                    current["confidence"] = int(
                        line.replace("CONFIDENCE:", "").strip()
                    )
                except:
                    current["confidence"] = 0
            elif line.startswith("INDICATORS:"):
                current["indicators"] = line.replace(
                    "INDICATORS:", ""
                ).strip()
            elif line.startswith("CLINICAL_NOTE:"):
                current["clinical_note"] = line.replace(
                    "CLINICAL_NOTE:", ""
                ).strip()
            elif line.startswith("PRIMARY_CONCERN:"):
                primary = line.replace("PRIMARY_CONCERN:", "").strip()
            elif line.startswith("RISK_LEVEL:"):
                risk = line.replace("RISK_LEVEL:", "").strip()
            elif line.startswith("STRESS_SCORE:"):
                try:
                    stress = int(line.replace("STRESS_SCORE:", "").strip())
                except:
                    stress = 0
            elif line.startswith("DEPRESSION_SCORE:"):
                try:
                    depression = int(
                        line.replace("DEPRESSION_SCORE:", "").strip()
                    )
                except:
                    depression = 0
            elif line.startswith("ANXIETY_SCORE:"):
                try:
                    anxiety = int(
                        line.replace("ANXIETY_SCORE:", "").strip()
                    )
                except:
                    anxiety = 0
            elif line.startswith("BURNOUT_SCORE:"):
                try:
                    burnout = int(
                        line.replace("BURNOUT_SCORE:", "").strip()
                    )
                except:
                    burnout = 0
            elif line.startswith("TRAUMA_INDICATORS:"):
                trauma = line.replace("TRAUMA_INDICATORS:", "").strip()
            elif line.startswith("RECOMMENDED_ACTION:"):
                action = line.replace("RECOMMENDED_ACTION:", "").strip()
            elif line.startswith("CLINICAL_SUMMARY:"):
                summary = line.replace("CLINICAL_SUMMARY:", "").strip()

        if current:
            conditions.append(current)

        conditions.sort(
            key=lambda x: x.get("confidence", 0), reverse=True
        )

        return {
            "conditions": conditions,
            "primary_concern": primary,
            "risk_level": risk,
            "stress_score": stress,
            "depression_score": depression,
            "anxiety_score": anxiety,
            "burnout_score": burnout,
            "trauma_indicators": trauma,
            "recommended_action": action,
            "clinical_summary": summary
        }

    def get_summary(self, parsed: dict) -> str:
        summary = []
        summary.append(
            f"PRIMARY CONCERN: {parsed['primary_concern']}"
        )
        summary.append(
            f"RISK LEVEL: {parsed['risk_level']}"
        )
        summary.append(
            f"STRESS: {parsed['stress_score']}% | "
            f"DEPRESSION: {parsed['depression_score']}% | "
            f"ANXIETY: {parsed['anxiety_score']}% | "
            f"BURNOUT: {parsed['burnout_score']}%"
        )
        summary.append(
            f"TRAUMA: {parsed['trauma_indicators']}"
        )
        summary.append(
            f"RECOMMENDED ACTION: {parsed['recommended_action']}"
        )
        summary.append(
            f"CLINICAL SUMMARY: {parsed['clinical_summary']}"
        )
        summary.append("\nCONDITIONS DETECTED:")
        for c in parsed["conditions"]:
            summary.append(
                f"  [{c.get('confidence',0)}%] "
                f"{c.get('condition','?')} — "
                f"Severity: {c.get('severity','?')}"
            )
        return "\n".join(summary)