import os
import pandas as pd
from fuzzywuzzy import fuzz

# Parameters
base_folder = "."  # Change if your Q1~Q10 folders are elsewhere
model_suffix = "_output.csv"
ignore_cols = ['file']  # Columns to drop if exist
fuzzy_threshold = 90  # Threshold for string fuzzy match (0-100)


# Function to compare two rows
def compare_rows(row_true, row_pred):
    for col in row_true.index:
        if col not in row_pred:
            return False

        val_true = row_true[col]
        val_pred = row_pred[col]

        if pd.isna(val_true) and pd.isna(val_pred):
            continue
        elif pd.isna(val_true) or pd.isna(val_pred):
            return False

        if pd.api.types.is_numeric_dtype(type(val_true)):
            if val_true != val_pred:
                return False
        else:
            if fuzz.ratio(str(val_true).lower(), str(val_pred).lower()) < fuzzy_threshold:
                return False
    return True


# Compute TP, FP, FN
def compute_metrics(df_true, df_pred):
    matched_true_idx = set()
    matched_pred_idx = set()

    for j, row_pred in df_pred.iterrows():
        for i, row_true in df_true.iterrows():
            if i in matched_true_idx:
                continue
            if compare_rows(row_true, row_pred):
                matched_true_idx.add(i)
                matched_pred_idx.add(j)
                break

    TP = len(matched_pred_idx)
    FP = len(df_pred) - TP
    FN = len(df_true) - TP

    accuracy = TP / len(df_true) if len(df_true) > 0 else 0.0
    precision = TP / (TP + FP) if (TP + FP) > 0 else 0.0
    recall = TP / (TP + FN) if (TP + FN) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return TP, FP, FN, accuracy, precision, recall, f1


# Main
results = []
model_counts = {}  # Store total counts for weighting

for q in range(1, 11):
    folder = f"Q{q}"
    true_file = os.path.join(folder, "true_output.csv")
    df_true = pd.read_csv(true_file)
    n_true_rows = len(df_true)

    for f in os.listdir(folder):
        if f.endswith(model_suffix) and f != "true_output.csv":
            model_name = f.replace(model_suffix, "")
            df_pred = pd.read_csv(os.path.join(folder, f))

            for col in ignore_cols:
                if col in df_pred.columns:
                    df_pred = df_pred.drop(columns=[col])

            common_cols = [c for c in df_true.columns if c in df_pred.columns]
            df_pred = df_pred[common_cols] if common_cols else pd.DataFrame(columns=df_true.columns)

            TP, FP, FN, acc, prec, rec, f1 = compute_metrics(df_true, df_pred)

            results.append({
                "Question": f"Q{q}",
                "Model": model_name,
                "TP": TP,
                "FP": FP,
                "FN": FN,
                "Accuracy": acc,
                "Precision": prec,
                "Recall": rec,
                "F1": f1,
                "TrueRows": n_true_rows
            })

# Convert to DataFrame
results_df = pd.DataFrame(results)

# Compute weighted overall metrics per model
overall_rows = []
for model_name, group in results_df.groupby("Model"):
    total_true_rows = group["TrueRows"].sum()
    # Weighted sums
    weighted_acc = (group["Accuracy"] * group["TrueRows"]).sum() / total_true_rows
    weighted_prec = (group["Precision"] * group["TrueRows"]).sum() / total_true_rows
    weighted_rec = (group["Recall"] * group["TrueRows"]).sum() / total_true_rows
    weighted_f1 = (group["F1"] * group["TrueRows"]).sum() / total_true_rows

    overall_rows.append({
        "Question": "Overall",
        "Model": model_name,
        "TP": group["TP"].sum(),
        "FP": group["FP"].sum(),
        "FN": group["FN"].sum(),
        "Accuracy": weighted_acc,
        "Precision": weighted_prec,
        "Recall": weighted_rec,
        "F1": weighted_f1,
        "TrueRows": total_true_rows
    })

# Append overall rows
results_df = pd.concat([results_df, pd.DataFrame(overall_rows)], ignore_index=True)

# Save to CSV
results_df.to_csv("model_metrics_summary.csv", index=False)
print("Saved weighted metrics to model_metrics_summary.csv")
