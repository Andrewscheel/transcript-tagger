
import sys
import json

from pathlib import Path
from collections import Counter

def load_result(path):
    """Read one result JSON file and return it as a dict."""

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():

    if len(sys.argv[1:]) < 2:
        print("Error: At least two files from tagger.py needed to compare")
        return
    
    files = sys.argv[1:]
    results_by_call = {}

    missing = [f for f in files if not Path(f).exists()]
    if missing:
        print(f"Error: not found: {', '.join(missing)}")
        return
    
    #convert and store results into results by call
    for results_file in files:
        result = load_result(results_file)
        for call_id in result:
            results_by_call.setdefault(call_id, []).append(result[call_id]['sentiment'])

    #report on results_by_call
    unstable_results_by_call = {}

    print(f"Runs compared: {len(files)}")
    for call_id, values in results_by_call.items():
        
        if len(values) != len(files):
            print(f"Warning: {call_id} appears in {len(values)} of {len(files)} runs")

        if len(set(values)) > 1:
            unstable_results_by_call[call_id] = values

    print(f"Unstable: {len(unstable_results_by_call)}/{len(results_by_call)}")
    for call_id, values in sorted(unstable_results_by_call.items(), key=lambda item: Counter(item[1]).most_common(1)[0][1]):
        agree_count = Counter(values).most_common(1)[0][1]
        print(f"{call_id}: {values} ({agree_count} of {len(values)} agree)")


if __name__ == "__main__":
    main()