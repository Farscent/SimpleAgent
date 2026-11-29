"""Small synthetic retrieval comparison; never a benchmark of the missing IBM FAQ."""
import json
import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.agents import DailyDishAgent

ROOT = Path(__file__).resolve().parents[1]

# Labels are zero-based FAQ indices; None means reject/clarify.
DEVELOPMENT = [
    ("How do I book?", 2), ("What time do you open?", 1),
    ("What cuisine do you serve?", 3), ("Where is your address?", 0),
    ("Do you deliver?", 5), ("Who won the world cup?", None),
    ("location reservation", None), ("menu for quantum physics", None),
]
HOLDOUT = [
    ("Can I reserve a table?", 2), ("When are you closing?", 1),
    ("What dishes are served?", 3), ("Are meatless options available?", 4),
    ("Can I pay by card?", 6), ("What is the chef's salary?", None),
    ("Does it offer vegan sushi?", None), ("restaurant bitcoin price", None),
]


def baseline_process(query):
    query = re.sub(r"[^\w\s]", "", query.lower())
    for key, value in {"location": "located address", "where": "located address", "reservation": "reserve booking", "menu": "food dishes", "fish": "seafood"}.items():
        if key in query:
            query += " " + value
    return query


def evaluate(threshold=.30):
    pairs = json.loads((ROOT / "tests/synthetic_faq.json").read_text())
    agent = DailyDishAgent(pairs=pairs, threshold=threshold)
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    vectors = vectorizer.fit_transform([p["question"].lower() for p in pairs])
    exact = [(p["question"], i) for i, p in enumerate(pairs)]
    rows = []
    for split, cases in [("exact", exact), ("development", DEVELOPMENT), ("holdout", HOLDOUT)]:
        for query, expected in cases:
            scores = cosine_similarity(vectorizer.transform([baseline_process(query)]), vectors)[0]
            best = int(scores.argmax())
            original = best if scores[best] >= .08 else None
            answer = agent.answer(query)
            enhanced = next((i for i, p in enumerate(pairs) if p["question"] == answer.get("matched_question")), None)
            rows.append({"split": split, "query": query, "expected": expected, "original": original, "enhanced": enhanced, "enhanced_score": round(answer["score"], 4)})
    return rows


def summarize(rows):
    summary = {}
    for split in ("exact", "development", "holdout"):
        subset = [r for r in rows if r["split"] == split]
        summary[split] = {"count": len(subset), **{name + "_correct": sum(r[name] == r["expected"] for r in subset) for name in ("original", "enhanced")}}
    return summary


if __name__ == "__main__":
    rows = evaluate()
    report = {"dataset": "Synthetic educational fixture, NOT the original restaurant PDF", "method": "Retrieval only; original normalization/vectorizer/0.08 cutoff reproduced without executing the original notebook. Enhanced uses normalized questions/queries, coverage and topic gates and tie margin. The distinct holdout set was inspected during debugging and now serves as regression coverage, not an untouched independent benchmark. No general accuracy claim.", "threshold": .30, "summary": summarize(rows), "threshold_sweep_development": {str(t): summarize(evaluate(t))["development"] for t in (.08, .20, .30, .40, .50)}, "rows": rows}
    (ROOT / "docs/evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"summary": report["summary"], "threshold_sweep_development": report["threshold_sweep_development"]}, indent=2))
