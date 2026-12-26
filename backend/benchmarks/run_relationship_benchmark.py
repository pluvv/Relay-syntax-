"""Synthetic baseline benchmark with visible error cases; not real-world validation."""
import json
from pathlib import Path
from app.domain import Report
from app.matching import MIN_SUGGESTION_SCORE, suggest_related

DATA = Path(__file__).with_name("relationship_pairs.json")
THRESHOLD = MIN_SUGGESTION_SCORE


def main():
    pairs = json.loads(DATA.read_text(encoding="utf-8"))
    tp = fp = fn = tn = 0
    false_positives = []
    false_negatives = []
    for index, row in enumerate(pairs, start=1):
        a = Report(**row["a"])
        b = Report(**row["b"])
        predictions = suggest_related(a, [b])
        score = predictions[0].score if predictions else 0.0
        predicted = score >= THRESHOLD
        actual = row["related"]
        if predicted and actual:
            tp += 1
        elif predicted and not actual:
            fp += 1
            false_positives.append((index, a.title, b.title, score))
        elif not predicted and actual:
            fn += 1
            false_negatives.append((index, a.title, b.title, score))
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    print(f"Dataset: {len(pairs)} synthetic labelled pairs")
    print(f"Threshold: {THRESHOLD:.2f} | TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"Precision={precision:.3f} Recall={recall:.3f} Specificity={specificity:.3f} F1={f1:.3f}")
    if false_positives:
        print("False-positive examples (predicted related, labelled unrelated):")
        for index, first, second, score in false_positives:
            print(f"  #{index} score={score:.3f}: {first} <> {second}")
    if false_negatives:
        print("False-negative examples (predicted unrelated, labelled related):")
        for index, first, second, score in false_negatives:
            print(f"  #{index} score={score:.3f}: {first} <> {second}")
    print("Interpretation: synthetic diagnostic only; labels are hand-authored and do not establish live-campus accuracy.")


if __name__ == "__main__":
    main()
