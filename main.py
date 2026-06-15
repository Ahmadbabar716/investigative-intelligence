# main.py

from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME, MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

def test_connection():
    response = client.chat.completions.create(
        model=MODEL_NAME,
        max_tokens=MAX_TOKENS,
        messages=[
            {
                "role": "user",
                "content": (
                    "You are an investigative intelligence system. "
                    "A person bought a car, insured it, and crashed it "
                    "2 weeks later. Analyse this as a potential fraud case."
                )
            }
        ]
    )
    print(response.choices[0].message.content)

if __name__ == "__main__":
    test_connection()