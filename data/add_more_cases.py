# data/add_more_cases.py
# Run this once to add more training cases

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.knowledge_base import add_case, get_case_count

more_cases = [
    {
        "id": "fraud_004",
        "domain": "Insurance Fraud",
        "problem": "Boat reported sunk at sea 1 month after maximum marine insurance. Owner had unpaid business loans.",
        "root_cause": "Deliberate sinking for insurance payout. Business debt was primary motive."
    },
    {
        "id": "fraud_005",
        "domain": "Insurance Fraud",
        "problem": "Medical claim for surgery never performed. Doctor and patient colluded. Both had financial difficulties.",
        "root_cause": "Medical fraud conspiracy. Financial desperation drove both parties to fabricate claim."
    },
    {
        "id": "criminal_003",
        "domain": "Criminal Investigation",
        "problem": "Bank teller stole small amounts over 3 years totalling 2 million. Amounts too small to trigger alerts. Had gambling addiction.",
        "root_cause": "Addiction-driven systematic theft. Small amounts used to avoid detection systems."
    },
    {
        "id": "criminal_004",
        "domain": "Criminal Investigation",
        "problem": "Company data leaked to competitor. Only 3 people had access. One employee joined competitor 2 weeks later.",
        "root_cause": "Planned corporate espionage. Employee secured new job before leaking data as leverage."
    },
    {
        "id": "business_003",
        "domain": "Business Failure",
        "problem": "Ecommerce business failed after 2 years. Had strong sales but negative profit margin. Founder never calculated unit economics.",
        "root_cause": "Selling below cost without realising it. No financial controls or unit economics understanding."
    },
    {
        "id": "medical_003",
        "domain": "Medical Diagnosis",
        "problem": "35 year old man has back pain for 6 months. No physical cause found. Recently went through divorce and custody battle.",
        "root_cause": "Psychosomatic back pain. Emotional trauma from divorce manifesting as physical pain."
    },
    {
        "id": "mental_002",
        "domain": "Mental Health Analysis",
        "problem": "University student stopped attending classes. Grades dropped from A to F in one semester. Recently moved away from family for first time.",
        "root_cause": "Adjustment disorder with depression. First time separation from family combined with academic pressure."
    },
    {
        "id": "mental_003",
        "domain": "Mental Health Analysis",
        "problem": "Senior manager showing extreme irritability, working 16 hour days, missing family events. Team afraid to approach him.",
        "root_cause": "Severe burnout. Perfectionism and inability to delegate creating unsustainable work pattern."
    },
    {
        "id": "engineering_001",
        "domain": "Engineering Failure",
        "problem": "Factory machine failed causing injury. Maintenance logs show overdue service for 8 months. Manager pressured team to skip service to meet production targets.",
        "root_cause": "Deferred maintenance due to production pressure. Management decision overrode safety protocol."
    },
    {
        "id": "engineering_002",
        "domain": "Engineering Failure",
        "problem": "Software system crashed losing 3 months of data. No backup system existed. IT team had requested backup budget twice and was denied.",
        "root_cause": "Management failure to fund critical infrastructure. Cost cutting created unacceptable risk."
    },
]

print(f"Current cases: {get_case_count()}")
added = 0
for case in more_cases:
    try:
        add_case(
            case_id=case["id"],
            problem=case["problem"],
            root_cause=case["root_cause"],
            domain=case["domain"]
        )
        added += 1
    except Exception as e:
        print(f"Skipped {case['id']} — already exists")

print(f"Added {added} new cases")
print(f"Total cases now: {get_case_count()}")