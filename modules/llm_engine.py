# modules/llm_engine.py

import sys
import os
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS
from modules.knowledge_base import (
    find_similar_cases, add_case,
    load_seed_cases, get_case_count
)
from modules.causal_engine import CausalEngine
from modules.emotion_module import EmotionAnalyser
from modules.mental_health import MentalHealthAnalyser
from modules.voice_module import VoiceAnalyser

causal_engine = CausalEngine()
emotion_analyser = EmotionAnalyser()
mental_health_analyser = MentalHealthAnalyser()
voice_analyser = VoiceAnalyser()
client = Groq(api_key=GROQ_API_KEY)

CONFIDENCE_THRESHOLD = 90
MAX_ITERATIONS = 3

INVESTIGATIVE_SYSTEM_PROMPT = """
You are an Investigative Intelligence System that reasons 
like a human expert. For every problem you must go through 
these 7 phases and label each one clearly:

PHASE 1 - CONTEXT: Who, what, where, when. Full situation.
PHASE 2 - TIMELINE: What happened before? Reconstruct events in order.
PHASE 3 - HUMAN FACTORS: Psychology, mental state, motives, behaviour.
If facial expression or video analysis data is provided,
use it as direct evidence of emotional state.
PHASE 4 - ENVIRONMENT: Social, financial, organisational pressures.
PHASE 5 - HYPOTHESES: List 3 possible root causes ranked by likelihood.
PHASE 6 - EVIDENCE TEST: Test each hypothesis against available evidence.
PHASE 7 - ROOT CAUSE: State single most likely root cause with confidence 0-100.

IMPORTANT: At the end of PHASE 7 you MUST write exactly:
CONFIDENCE_SCORE: [number between 0 and 100]

Never skip a phase. Never jump to conclusions before phase 5.
If VIDEO ANALYSIS or FACIAL EXPRESSION ANALYSIS data is provided,
treat it as high-confidence evidence.
"""


def extract_confidence(text: str) -> int:
    """Extract confidence score from investigation result"""
    lines = text.split("\n")
    for line in lines:
        if "CONFIDENCE_SCORE:" in line:
            try:
                score = line.replace("CONFIDENCE_SCORE:", "").strip()
                score = score.replace("%", "").strip()
                return int(float(score))
            except:
                pass
    for line in lines:
        line_lower = line.lower()
        if "confidence" in line_lower and any(
            char.isdigit() for char in line
        ):
            import re
            numbers = re.findall(r'\d+', line)
            for num in numbers:
                if 50 <= int(num) <= 100:
                    return int(num)
    return 0


def run_investigation(
    problem: str,
    past_context: str,
    causal_context: str,
    emotion_context: str,
    mental_context: str,
    voice_context: str,
    iteration: int = 1
) -> str:
    """Run single investigation with all context — retries on rate limit"""

    iteration_note = ""
    if iteration > 1:
        iteration_note = f"""
IMPORTANT: This is investigation attempt {iteration}.
Previous attempts did not reach 90% confidence.
You must dig DEEPER this time.
Look for causes that were not considered before.
Expand your analysis to include more distant historical
factors and broader environmental influences.
"""

    # retry on rate limit
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                max_tokens=MAX_TOKENS,
                messages=[
                    {
                        "role": "system",
                        "content": INVESTIGATIVE_SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Investigate this problem:"
                            f"{iteration_note}"
                            f"{past_context}"
                            f"{causal_context}"
                            f"{emotion_context}"
                            f"{mental_context}"
                            f"{voice_context}"
                            f"\n\nCURRENT CASE:\n{problem}"
                        )
                    }
                ]
            )
            return response.choices[0].message.content

        except Exception as e:
            if "rate_limit" in str(e).lower() or "429" in str(e):
                wait_time = (attempt + 1) * 10
                print(
                    f"Rate limit hit — waiting {wait_time} seconds..."
                )
                time.sleep(wait_time)
            else:
                raise e

    return "Investigation failed due to rate limits. Please try again in 1 minute."


def investigate(problem: str) -> str:
    """
    Full investigation with iterative deepening.
    Keeps searching more cases until confidence >= 90%
    or maximum iterations reached.
    """

    # causal chain
    causal_result = causal_engine.build_causal_chain(problem)
    causal_summary = causal_engine.get_summary(causal_result["parsed"])
    causal_context = f"""
\n\nCAUSAL CHAIN ANALYSIS (Mathematical proof):
{causal_summary}
Use this causal chain as additional evidence.
"""
    time.sleep(2)

    # emotion analysis
    emotion_result = emotion_analyser.analyse_text(problem)
    emotion_summary = emotion_analyser.get_summary(
        emotion_result["parsed"]
    )
    emotion_context = f"""
\n\nEMOTION AND PSYCHOLOGY ANALYSIS:
{emotion_summary}
Use these psychological signals as evidence.
"""
    time.sleep(2)

    # mental health analysis
    mental_result = mental_health_analyser.analyse(problem)
    mental_summary = mental_health_analyser.get_summary(
        mental_result["parsed"]
    )
    mental_context = f"""
\n\nMENTAL HEALTH ANALYSIS:
{mental_summary}
Use these clinical signals as evidence.
"""
    time.sleep(2)

    # voice pattern analysis
    voice_result = voice_analyser.analyse_text_for_voice_patterns(
        problem
    )
    voice_summary = voice_analyser.get_summary(
        voice_result["parsed"]
    )
    voice_context = f"""
\n\nVOICE AND SPEECH PATTERN ANALYSIS:
{voice_summary}
Use these voice signals as evidence.
"""
    time.sleep(2)

    # iterative deepening loop
    iteration = 1
    confidence = 0
    result = ""
    total_cases_used = 0

    while iteration <= MAX_ITERATIONS and confidence < CONFIDENCE_THRESHOLD:

        if iteration == 1:
            n_cases = min(5, get_case_count())
        elif iteration == 2:
            n_cases = min(10, get_case_count())
        else:
            n_cases = get_case_count()

        print(f"Iteration {iteration} — searching {n_cases} cases...")

        # smart search query
        search_query = (
            problem if len(problem) > 20
            else "facial expression emotion analysis stress detection"
        )
        similar_cases = find_similar_cases(
            search_query, n_results=n_cases
        )
        total_cases_used = len(similar_cases)

        # build past context
        past_context = ""
        if similar_cases:
            past_context = (
                f"\n\nRELEVANT PAST CASES "
                f"({len(similar_cases)} cases searched):\n"
            )
            for i, case in enumerate(similar_cases, 1):
                past_context += f"""
Case {i} (Similarity: {case['similarity']*100:.0f}%):
Problem: {case['case']}
Root cause was: {case['root_cause']}
Domain: {case['domain']}
"""
            past_context += (
                "\nUse these past cases to inform your analysis.\n"
            )

        # run investigation
        result = run_investigation(
            problem=problem,
            past_context=past_context,
            causal_context=causal_context,
            emotion_context=emotion_context,
            mental_context=mental_context,
            voice_context=voice_context,
            iteration=iteration
        )

        confidence = extract_confidence(result)
        print(f"Iteration {iteration} confidence: {confidence}%")

        if confidence >= CONFIDENCE_THRESHOLD:
            print(
                f"✅ Reached {confidence}% confidence "
                f"in {iteration} iteration(s)"
            )
            break
        else:
            print(
                f"⚠️ Confidence {confidence}% below threshold. "
                f"Deepening..."
            )
            iteration += 1
            time.sleep(5)  # wait before next iteration

    # summary
    summary = (
        f"\n\n---\n"
        f"INVESTIGATION SUMMARY:\n"
        f"Iterations run: {iteration}\n"
        f"Cases analysed: {total_cases_used}\n"
        f"Final confidence: {confidence}%\n"
        f"Threshold: {CONFIDENCE_THRESHOLD}%\n"
        f"Status: "
        f"{'✅ Threshold reached' if confidence >= CONFIDENCE_THRESHOLD else '⚠️ Max iterations reached'}"
    )

    result = result + summary

    # save to knowledge base
    case_id = f"case_{len(problem)%1000}_{hash(problem)%10000}"
    try:
        add_case(
            case_id=case_id,
            problem=problem[:200],
            root_cause=result[-300:],
            domain="General"
        )
    except:
        pass

    return result