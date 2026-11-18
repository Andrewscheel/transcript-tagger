import json
import pandas as pd

with open("results.json", encoding="utf-8") as f:
    results = json.load(f)

df = pd.DataFrame.from_dict(results, orient="index")
df.index.name = "call_id"
df.to_csv("results.csv", encoding="utf-8")
print(df.head())