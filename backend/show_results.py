#!/usr/bin/env python3
"""Show final training results"""
import json
from pathlib import Path

# Load metadata
metadata_path = Path(r'd:\webDev\more-projects\college\harsh\backend\models\metadata.json')

if metadata_path.exists():
    metadata = json.loads(metadata_path.read_text())

    print("\n" + "="*80)
    print("PHASE 3: MODEL TRAINING - COMPLETE")
    print("="*80)
    print(f"\nModel: {metadata['model']}")
    print(f"Device: cuda (GPU)")
    print(f"Labels: {', '.join(metadata['labels'])}")
    print(f"Max Sequence Length: {metadata['max_seq_len']}")

    print(f"\nTraining Configuration:")
    print(f"  Epochs: {metadata['epochs']}")
    print(f"  Batch Size: {metadata['batch_size']}")
    print(f"  Training Records: {metadata['training_records']}")
    print(f"  Validation Records: {metadata['validation_records']}")

    print(f"\nFinal Performance:")
    print(f"  Validation Accuracy: {metadata['accuracy']:.4f} ({metadata['accuracy']*100:.2f}%)")
    print(f"  Validation F1 Score: {metadata['f1_score']:.4f} ({metadata['f1_score']*100:.2f}%)")

    print(f"\nModel saved to:")
    print(f"  Best model: models/model_best.pt")
    print(f"  Final model: models/model_final.pt")
    print(f"  Metadata: models/metadata.json")

    print("\n" + "="*80)
    print("READY FOR DEPLOYMENT!")
    print("="*80 + "\n")
else:
    print("Metadata not found")
