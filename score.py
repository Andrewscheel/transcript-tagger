import sys
import csv
import json
from pathlib import Path

LABELS_FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data") / "labels.csv"
RESULTS_FILE = Path("results.json")
#RESULTS_FILE = Path("results_missing_test.json")

def load_labels(path):
    """Read labels.csv and return a dict like {"T101": {"intent": "...", "outcome": "..."}, ...}"""

    labels = {}
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            labels[row["call_id"]] = row
    
    return labels


def load_results(path):
    """Read results.json and return the dict."""

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def split_intent(label_intent):
    """Split 'billing_dispute+plan_change' into ('billing_dispute', 'plan_change').
    A single intent returns (intent, None)."""

    main, _, second = label_intent.partition("+")
    return (main, second or None)


def pct(correct, total):
    """Util - percent with safe divide"""
    return correct / total * 100 if total else 0.0

def main():
    matched_count_total = 0
    matched_count_disposition = 0
    matched_count_secondary = 0 
    matched_count_primary = 0
    missing_count = 0

    labels = load_labels(LABELS_FILE)
    results = load_results(RESULTS_FILE)

    for call_id in labels:
        if call_id not in results:
            print(f"Call ID:{call_id}: Missing from results")
            missing_count += 1
            continue
        
        label_intent, label_second_intent = split_intent(labels[call_id]["intent"])
        label = labels[call_id]
        
        result = results[call_id]

        primary_ok = label_intent == result["intent"]
        secondary_ok = label_second_intent == result["secondary_intent"]
        disposition_ok = labels[call_id]["disposition"] == result["disposition"]    

        if primary_ok:
            matched_count_primary += 1
        else:
            print(f"Call ID:{call_id}: Mismatch - L Primary Intent: {label_intent}\t\t\t- R Primary Intent: {result['intent']}")

        if secondary_ok:
            matched_count_secondary += 1
        else:
            print(f"Call ID:{call_id}: Mismatch - L Secondary Intent: {label_second_intent}\t\t- R Secondary Intent: {result['secondary_intent']}")

        if disposition_ok:
            matched_count_disposition += 1
        else:
             print(f"Call ID:{call_id}: Mismatch - L Disposition: {label['disposition']}\t\t\t- R Disposition: {result['disposition']}")

        if primary_ok and secondary_ok and disposition_ok:
            matched_count_total += 1 
        

    print(f"Total Matches:\t\t{matched_count_total}/{len(labels)} ({pct(matched_count_total,len(labels)):.1f}%)")
    print(f"P Matches:\t\t{matched_count_primary}/{len(labels)} ({pct(matched_count_primary,len(labels)):.1f}%)")
    print(f"S Matches:\t\t{matched_count_secondary}/{len(labels)} ({pct(matched_count_secondary,len(labels)):.1f}%)")
    print(f"D Matches:\t\t{matched_count_disposition}/{len(labels)} ({pct(matched_count_disposition,len(labels)):.1f}%)")
    print(f"Missing:\t\t{missing_count}")

if __name__ == "__main__":
    main()