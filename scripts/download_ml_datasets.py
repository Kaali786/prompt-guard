
from pathlib import Path
from datasets import load_dataset

OUTPUT_DIR = Path("data/ml/raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

datasets_to_download = {
    "shieldlm": "dmilush/shieldlm-prompt-injection",
    "ogma_benign": "axiotic/ogma-prompt-injection-benign",
}

for name, dataset_id in datasets_to_download.items():
    print(f"\nDownloading: {dataset_id}")

    dataset = load_dataset(dataset_id)

    destination = OUTPUT_DIR / name
    dataset.save_to_disk(str(destination))

    print(f"Saved: {destination}")
    print(f"Splits: {list(dataset.keys())}")

    for split_name, split_data in dataset.items():
        print(f"{split_name}: {len(split_data)} samples")

print("\nDataset downloads completed.")
