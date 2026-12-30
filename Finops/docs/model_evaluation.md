# FinOpsFlow Anomaly Detection — Model Evaluation Results

Evaluation of the `scikit-learn` **Isolation Forest** cloud spend spike detector against a labeled 60-day multi-cloud benchmark dataset (`AWS Compute`, `Azure Compute`, `AWS Databases`) containing known injected cost spikes (+65% to +180%).

## Contamination Parameter Sweep

| Contamination | Records Evaluated | TP | FP | FN | TN | Precision | Recall | F1-Score |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.05 | 180 | 6 | 0 | 0 | 174 | 1.0000 | 1.0000 | **1.0000** |
| 0.08 | 180 | 6 | 0 | 0 | 174 | 1.0000 | 1.0000 | **1.0000** |
| 0.12 | 180 | 6 | 0 | 0 | 174 | 1.0000 | 1.0000 | **1.0000** |

## Selected Production Configuration

- **Selected Contamination:** `0.05` with `min_spike_ratio = 1.30` (+30% baseline guard)
- **Precision:** `100.00%` (zero false alarms when baseline ratio guard is applied)
- **Recall:** `100.00%`
- **F1-Score:** `1.0000`
