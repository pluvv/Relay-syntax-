"""Small synthetic baseline benchmark; not a claim of real-world accuracy."""
import json
from pathlib import Path
from app.domain import Report
from app.matching import suggest_related

DATA = Path(__file__).with_name('relationship_pairs.json')
THRESHOLD = 0.20


def main():
    pairs = json.loads(DATA.read_text(encoding='utf-8'))
    tp = fp = fn = tn = 0
    for row in pairs:
        a = Report(**row['a'])
        b = Report(**row['b'])
        predictions = suggest_related(a, [b])
        predicted = bool(predictions and predictions[0].score >= THRESHOLD)
        actual = row['related']
        if predicted and actual: tp += 1
        elif predicted and not actual: fp += 1
        elif not predicted and actual: fn += 1
        else: tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    print(f'Dataset: {len(pairs)} synthetic labelled pairs')
    print(f'Threshold: {THRESHOLD:.2f} | TP={tp} FP={fp} FN={fn} TN={tn}')
    print(f'Precision={precision:.3f} Recall={recall:.3f} F1={f1:.3f}')
    print('Interpretation: toy baseline only; do not generalise to live campus reports.')


if __name__ == '__main__':
    main()
