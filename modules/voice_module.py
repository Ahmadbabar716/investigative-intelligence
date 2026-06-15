# modules/voice_module.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS
import json

client = Groq(api_key=GROQ_API_KEY)

class VoiceAnalyser:

    def analyse_text_for_voice_patterns(self, text: str) -> dict:
        """
        When no audio file is available, analyse the text
        description of how someone spoke or their statement
        for voice stress patterns and deception markers.
        """

        prompt = f"""
You are an expert in voice stress analysis and speech pattern 
detection. Analyse the following statement or speech description 
for voice and speech patterns.

Look for these specific signals:

1. HESITATION PATTERNS — pauses, fillers, vague answers
2. PACE INDICATORS — rushed speech, slow deliberate answers  
3. STRESS MARKERS — repetition, over-explanation, contradiction
4. DECEPTION SIGNALS — inconsistency, memory gaps, deflection
5. EMOTIONAL TONE — fear, anger, sadness, calm, anxiety in words

For each signal found respond exactly like this:

SIGNAL: [name of signal]
TYPE: [HESITATION / PACE / STRESS / DECEPTION / EMOTIONAL_TONE]
INTENSITY: [0-100]
EVIDENCE: [exact phrase or pattern that shows this]
MEANING: [what this signal means psychologically]
---

Then provide:

VOICE_STRESS_SCORE: [0-100]
DECEPTION_PROBABILITY: [0-100]
EMOTIONAL_STATE_VOICE: [one word — calm/anxious/fearful/angry/sad]
REHEARSAL_DETECTED: [yes/no — did this person prepare their story?]
CONFIDENCE_IN_STATEMENT: [0-100 — how confident is the speaker?]
KEY_DECEPTION_PHRASES: [list the exact phrases that indicate lying]
VOICE_ANALYSIS_SUMMARY: [2-3 sentences professional summary]

Statement to analyse:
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
            "parsed": self._parse(raw)
        }

    def analyse_audio_file(self, audio_path: str) -> dict:
        """
        Analyse actual audio file using Whisper for
        transcription and librosa for tone/stress signals.
        """
        try:
            import whisper
            import librosa
            import numpy as np

            # transcribe with Whisper
            whisper_model = whisper.load_model("base")
            transcription = whisper_model.transcribe(audio_path)
            text = transcription["text"]

            # extract audio features with librosa
            audio, sr = librosa.load(audio_path)

            # pitch analysis
            pitches, magnitudes = librosa.piptrack(
                y=audio, sr=sr
            )
            avg_pitch = float(
                np.mean(pitches[pitches > 0])
            ) if len(pitches[pitches > 0]) > 0 else 0

            # energy — low energy = depression
            energy = float(
                np.mean(librosa.feature.rms(y=audio))
            )

            # speaking pace
            tempo, _ = librosa.beat.beat_track(y=audio, sr=sr)

            # voice tremor — fear signal
            zcr = float(
                np.mean(
                    librosa.feature.zero_crossing_rate(y=audio)
                )
            )

            # calculate stress score
            stress_score = self._calculate_stress(
                avg_pitch, energy, float(tempo), zcr
            )

            # now analyse the transcribed text too
            text_analysis = self.analyse_text_for_voice_patterns(
                text
            )

            return {
                "transcription": text,
                "audio_features": {
                    "avg_pitch": round(avg_pitch, 2),
                    "energy_level": round(energy, 4),
                    "speaking_pace": round(float(tempo), 1),
                    "voice_tremor": round(zcr, 4),
                    "stress_score": stress_score
                },
                "text_analysis": text_analysis,
                "summary": self._build_summary(
                    text, stress_score, text_analysis
                )
            }

        except ImportError:
            return {
                "error": "whisper or librosa not installed",
                "transcription": "",
                "summary": "Audio analysis unavailable"
            }
        except Exception as e:
            return {
                "error": str(e),
                "transcription": "",
                "summary": "Audio analysis failed"
            }

    def _calculate_stress(
        self, pitch, energy, tempo, zcr
    ) -> int:
        score = 0
        if pitch > 180:  score += 25
        if tempo > 140:  score += 25
        if energy < 0.01: score += 25
        if zcr > 0.1:    score += 25
        return min(score, 100)

    def _build_summary(
        self, text: str, stress_score: int, text_analysis: dict
    ) -> str:
        parsed = text_analysis.get("parsed", {})
        return (
            f"TRANSCRIPTION: {text[:200]}...\n"
            f"VOICE STRESS SCORE: {stress_score}%\n"
            f"DECEPTION PROBABILITY: "
            f"{parsed.get('deception_probability', 0)}%\n"
            f"EMOTIONAL STATE: "
            f"{parsed.get('emotional_state_voice', 'unknown')}\n"
            f"REHEARSAL DETECTED: "
            f"{parsed.get('rehearsal_detected', 'unknown')}\n"
            f"SUMMARY: "
            f"{parsed.get('voice_analysis_summary', '')}"
        )

    def _parse(self, text: str) -> dict:
        lines = text.split("\n")
        signals = []
        current = {}
        stress_score = 0
        deception_prob = 0
        emotional_state = ""
        rehearsal = ""
        confidence = 0
        key_phrases = ""
        summary = ""

        for line in lines:
            line = line.strip()
            if line.startswith("SIGNAL:"):
                if current:
                    signals.append(current)
                current = {
                    "signal": line.replace("SIGNAL:", "").strip()
                }
            elif line.startswith("TYPE:"):
                current["type"] = line.replace("TYPE:", "").strip()
            elif line.startswith("INTENSITY:"):
                try:
                    current["intensity"] = int(
                        line.replace("INTENSITY:", "").strip()
                    )
                except:
                    current["intensity"] = 0
            elif line.startswith("EVIDENCE:"):
                current["evidence"] = line.replace(
                    "EVIDENCE:", ""
                ).strip()
            elif line.startswith("MEANING:"):
                current["meaning"] = line.replace(
                    "MEANING:", ""
                ).strip()
            elif line.startswith("VOICE_STRESS_SCORE:"):
                try:
                    stress_score = int(
                        line.replace("VOICE_STRESS_SCORE:", "").strip()
                    )
                except:
                    stress_score = 0
            elif line.startswith("DECEPTION_PROBABILITY:"):
                try:
                    deception_prob = int(
                        line.replace(
                            "DECEPTION_PROBABILITY:", ""
                        ).strip()
                    )
                except:
                    deception_prob = 0
            elif line.startswith("EMOTIONAL_STATE_VOICE:"):
                emotional_state = line.replace(
                    "EMOTIONAL_STATE_VOICE:", ""
                ).strip()
            elif line.startswith("REHEARSAL_DETECTED:"):
                rehearsal = line.replace(
                    "REHEARSAL_DETECTED:", ""
                ).strip()
            elif line.startswith("CONFIDENCE_IN_STATEMENT:"):
                try:
                    confidence = int(
                        line.replace(
                            "CONFIDENCE_IN_STATEMENT:", ""
                        ).strip()
                    )
                except:
                    confidence = 0
            elif line.startswith("KEY_DECEPTION_PHRASES:"):
                key_phrases = line.replace(
                    "KEY_DECEPTION_PHRASES:", ""
                ).strip()
            elif line.startswith("VOICE_ANALYSIS_SUMMARY:"):
                summary = line.replace(
                    "VOICE_ANALYSIS_SUMMARY:", ""
                ).strip()

        if current:
            signals.append(current)

        signals.sort(
            key=lambda x: x.get("intensity", 0), reverse=True
        )

        return {
            "signals": signals,
            "voice_stress_score": stress_score,
            "deception_probability": deception_prob,
            "emotional_state_voice": emotional_state,
            "rehearsal_detected": rehearsal,
            "confidence_in_statement": confidence,
            "key_deception_phrases": key_phrases,
            "voice_analysis_summary": summary
        }

    def get_summary(self, parsed: dict) -> str:
        summary = []
        summary.append(
            f"VOICE STRESS: {parsed['voice_stress_score']}%"
        )
        summary.append(
            f"DECEPTION PROBABILITY: "
            f"{parsed['deception_probability']}%"
        )
        summary.append(
            f"EMOTIONAL STATE: {parsed['emotional_state_voice']}"
        )
        summary.append(
            f"REHEARSAL DETECTED: {parsed['rehearsal_detected']}"
        )
        summary.append(
            f"SPEAKER CONFIDENCE: "
            f"{parsed['confidence_in_statement']}%"
        )
        summary.append(
            f"KEY DECEPTION PHRASES: "
            f"{parsed['key_deception_phrases']}"
        )
        summary.append(
            f"SUMMARY: {parsed['voice_analysis_summary']}"
        )
        summary.append("\nSIGNALS DETECTED:")
        for s in parsed["signals"]:
            summary.append(
                f"  [{s.get('intensity',0)}%] "
                f"{s.get('signal','?')} "
                f"({s.get('type','?')}) — "
                f"{s.get('meaning','?')}"
            )
        return "\n".join(summary)