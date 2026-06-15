# modules/causal_engine.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

class CausalEngine:

    def build_causal_chain(self, problem: str, context: str = "") -> dict:
        prompt = f"""
You are a causal reasoning expert. Analyse this problem and 
build a precise causal chain.

For each cause you find:
1. Name the cause clearly
2. Name what it directly caused
3. Give causal strength 0-100
4. Say if ROOT cause, CONTRIBUTING cause, or TRIGGER

Format exactly like this:

CAUSE: [name]
LEADS_TO: [what it caused]
STRENGTH: [0-100]
TYPE: [ROOT / CONTRIBUTING / TRIGGER]
EVIDENCE: [supporting evidence]
---

End with:
PRIMARY_ROOT_CAUSE: [deepest cause]
CAUSAL_CHAIN: [cause1] → [cause2] → [outcome]
CONFIDENCE: [0-100]

Problem:
{problem}

Context:
{context}
"""
        response = client.chat.completions.create(
            model=MODEL_NAME,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}]
        )

        raw = response.choices[0].message.content
        return {
            "raw_analysis": raw,
            "parsed": self._parse_causal_chain(raw)
        }

    def _parse_causal_chain(self, text: str) -> dict:
        lines = text.split("\n")
        causes = []
        current = {}
        primary_root = ""
        chain = ""
        confidence = 0

        for line in lines:
            line = line.strip()
            if line.startswith("CAUSE:"):
                if current:
                    causes.append(current)
                current = {"cause": line.replace("CAUSE:", "").strip()}
            elif line.startswith("LEADS_TO:"):
                current["leads_to"] = line.replace("LEADS_TO:", "").strip()
            elif line.startswith("STRENGTH:"):
                try:
                    current["strength"] = int(line.replace("STRENGTH:", "").strip())
                except:
                    current["strength"] = 0
            elif line.startswith("TYPE:"):
                current["type"] = line.replace("TYPE:", "").strip()
            elif line.startswith("EVIDENCE:"):
                current["evidence"] = line.replace("EVIDENCE:", "").strip()
            elif line.startswith("PRIMARY_ROOT_CAUSE:"):
                primary_root = line.replace("PRIMARY_ROOT_CAUSE:", "").strip()
            elif line.startswith("CAUSAL_CHAIN:"):
                chain = line.replace("CAUSAL_CHAIN:", "").strip()
            elif line.startswith("CONFIDENCE:"):
                try:
                    confidence = int(line.replace("CONFIDENCE:", "").strip())
                except:
                    confidence = 0

        if current:
            causes.append(current)

        causes.sort(key=lambda x: x.get("strength", 0), reverse=True)

        return {
            "causes": causes,
            "primary_root_cause": primary_root,
            "causal_chain": chain,
            "confidence": confidence
        }

    def get_summary(self, parsed: dict) -> str:
        summary = []
        summary.append(f"ROOT CAUSE: {parsed['primary_root_cause']}")
        summary.append(f"CAUSAL CHAIN: {parsed['causal_chain']}")
        summary.append(f"CONFIDENCE: {parsed['confidence']}%")
        summary.append("\nCAUSES BY STRENGTH:")
        for c in parsed["causes"]:
            summary.append(
                f"  [{c.get('strength',0)}%] {c.get('cause','?')} "
                f"→ {c.get('leads_to','?')} "
                f"({c.get('type','?')})"
            )
        return "\n".join(summary)