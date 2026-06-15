# modules/knowledge_base.py

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import chromadb
from chromadb.utils import embedding_functions
from config import CHROMA_DB_PATH

# setup ChromaDB
client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

# use sentence transformers for embeddings — free, runs locally
embedder = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

# get or create collection
collection = client.get_or_create_collection(
    name="past_cases",
    embedding_function=embedder
)


def add_case(case_id: str, problem: str, root_cause: str, domain: str):
    """Save a case to the knowledge base"""
    # check if case already exists to avoid duplicate error
    try:
        existing = collection.get(ids=[case_id])
        if existing["ids"]:
            print(f"Case {case_id} already exists — skipping.")
            return
    except:
        pass

    collection.add(
        documents=[problem],
        metadatas=[{
            "root_cause": root_cause,
            "domain": domain,
            "case_id": case_id
        }],
        ids=[case_id]
    )
    print(f"Case {case_id} saved to knowledge base.")


def find_similar_cases(problem: str, n_results: int = 5) -> list:
    """
    Find past cases similar to current problem.
    Automatically adjusts if requesting more than available.
    """
    total = collection.count()
    if total == 0:
        return []

    # never request more than what exists
    actual_n = min(n_results, total)

    try:
        results = collection.query(
            query_texts=[problem],
            n_results=actual_n
        )
    except Exception as e:
        print(f"Search error: {e}")
        return []

    if not results["documents"][0]:
        return []

    similar = []
    for i, doc in enumerate(results["documents"][0]):
        similar.append({
            "case": doc,
            "root_cause": results["metadatas"][0][i]["root_cause"],
            "domain": results["metadatas"][0][i]["domain"],
            "similarity": round(1 - results["distances"][0][i], 2)
        })

    # sort by similarity — most relevant first
    similar.sort(key=lambda x: x["similarity"], reverse=True)

    return similar


def get_case_count() -> int:
    """How many cases are stored"""
    return collection.count()


def get_stats() -> dict:
    """Get full statistics about the knowledge base"""
    total = collection.count()

    if total == 0:
        return {
            "total_cases": 0,
            "domains": {},
            "recent_cases": []
        }

    results = collection.get()

    # count by domain
    domains = {}
    for meta in results["metadatas"]:
        domain_name = meta.get("domain", "Unknown")
        domains[domain_name] = domains.get(domain_name, 0) + 1

    # sort domains by count
    domains = dict(
        sorted(domains.items(), key=lambda x: x[1], reverse=True)
    )

    return {
        "total_cases": total,
        "domains": domains,
        "recent_cases": results["ids"][-5:]
    }


def get_all_cases_for_domain(domain: str) -> list:
    """Get all cases for a specific domain"""
    results = collection.get(
        where={"domain": domain}
    )
    cases = []
    for i, doc in enumerate(results["documents"]):
        cases.append({
            "id": results["ids"][i],
            "problem": doc,
            "root_cause": results["metadatas"][i]["root_cause"],
            "domain": results["metadatas"][i]["domain"]
        })
    return cases


def load_seed_cases():
    """Load starting cases into knowledge base"""
    seed_cases = [
        {
            "id": "fraud_001",
            "domain": "Insurance Fraud",
            "problem": "Person bought car, insured immediately, crashed within 2 weeks. Had financial debt before purchase.",
            "root_cause": "Staged accident for insurance payout. Financial desperation was primary motive."
        },
        {
            "id": "fraud_002",
            "domain": "Insurance Fraud",
            "problem": "House fire occurred 3 weeks after owner took maximum insurance policy. Owner had unpaid mortgage.",
            "root_cause": "Deliberate arson for insurance money. Mortgage pressure triggered premeditated act."
        },
        {
            "id": "fraud_003",
            "domain": "Insurance Fraud",
            "problem": "Expensive jewellery reported stolen 1 month after insurance. Owner had gambling debts.",
            "root_cause": "Fake theft claim. Gambling addiction created urgent need for cash."
        },
        {
            "id": "business_001",
            "domain": "Business Failure",
            "problem": "Startup failed after 18 months. Founders had no market research. Spent heavily on office before product launch.",
            "root_cause": "No product market fit. Premature scaling before validating core product."
        },
        {
            "id": "business_002",
            "domain": "Business Failure",
            "problem": "Restaurant closed after 6 months. Location had low foot traffic. Owner had no hospitality experience.",
            "root_cause": "Poor location selection combined with inexperienced management."
        },
        {
            "id": "criminal_001",
            "domain": "Criminal Investigation",
            "problem": "Employee stole from company over 2 years. Had access to accounts. Recently divorced with child support payments.",
            "root_cause": "Financial pressure from divorce triggered opportunity-based theft."
        },
        {
            "id": "criminal_002",
            "domain": "Criminal Investigation",
            "problem": "Warehouse robbery with no forced entry. Happened when only one guard on duty. Inside knowledge suspected.",
            "root_cause": "Inside job. Perpetrator had knowledge of security schedule and building layout."
        },
        {
            "id": "medical_001",
            "domain": "Medical Diagnosis",
            "problem": "Patient has chronic headaches for 3 months. Brain scan normal. Job change 4 months ago. Sleep reduced to 4 hours.",
            "root_cause": "Stress-induced tension headaches. Work pressure and sleep deprivation are root cause."
        },
        {
            "id": "medical_002",
            "domain": "Medical Diagnosis",
            "problem": "Young professional experiencing chest pain. No cardiac issues found. Recently promoted with heavy workload.",
            "root_cause": "Anxiety-induced chest pain. Work stress manifesting as physical symptoms."
        },
        {
            "id": "mental_001",
            "domain": "Mental Health Analysis",
            "problem": "Person withdrawing from social activities. Stopped eating properly. Recently lost close friend. Expressing hopelessness.",
            "root_cause": "Grief-triggered depression. Loss of friend combined with social isolation accelerating decline."
        }
    ]

    if get_case_count() == 0:
        for case in seed_cases:
            add_case(
                case_id=case["id"],
                problem=case["problem"],
                root_cause=case["root_cause"],
                domain=case["domain"]
            )
        print(f"Loaded {len(seed_cases)} seed cases.")
    else:
        print(f"Knowledge base already has {get_case_count()} cases.")


if __name__ == "__main__":
    load_seed_cases()

    print("\n--- Testing search ---")
    test_problem = "Man bought car, crashed it 2 weeks later, had debt"
    results = find_similar_cases(test_problem, n_results=5)

    print(f"\nFound {len(results)} similar cases:")
    for r in results:
        print(f"\nSimilarity: {r['similarity']}")
        print(f"Domain: {r['domain']}")
        print(f"Past case: {r['case']}")
        print(f"Root cause was: {r['root_cause']}")

    print("\n--- Stats ---")
    print(get_stats())