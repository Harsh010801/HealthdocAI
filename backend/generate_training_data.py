#!/usr/bin/env python3
"""
generate_training_data.py — Simple, robust PDF parsing and training data generation
Handles errors gracefully and produces a training dataset from downloaded PDFs
"""

import json
import sys
from pathlib import Path
from collections import Counter
from typing import Dict, List, Optional

# Ensure we can import config
sys.path.insert(0, str(Path(__file__).parent))

from pdf_parser import parse_pdf


# Label mapping from source and metadata
LABEL_MAPPING = {
    "Vector_Borne_Disease": "Vector_Borne_Disease",
    "NCVBDC": "Vector_Borne_Disease",
    "NHM": "Mixed",
    "National Health Mission": "Mixed",
    "Tamil Nadu": "Mixed",
    "Government of Tamil Nadu": "Mixed",
}


def get_label_from_metadata(metadata: Dict, filename: str) -> str:
    """Infer label from PDF metadata and filename."""
    # Check program_hint first
    program_hint = metadata.get('program_hint', '')
    if program_hint and program_hint != 'Mixed':
        return program_hint

    # Check source organization
    source_org = metadata.get('source_org', '').lower()

    if 'vector' in source_org or 'ncvbdc' in source_org:
        return "Vector_Borne_Disease"
    elif 'immunization' in source_org or 'vaccination' in source_org or 'uip' in source_org:
        return "Immunization"
    elif 'mental' in source_org or 'psychiatric' in source_org or 'nmhp' in source_org:
        return "Mental_Health"
    elif 'tb' in source_org or 'tuberculosis' in source_org or 'ntep' in source_org:
        return "TB_Control"

    # Check filename
    fname_lower = filename.lower()
    if 'dengue' in fname_lower or 'malaria' in fname_lower or 'vector' in fname_lower:
        return "Vector_Borne_Disease"
    elif 'tb' in fname_lower or 'tuberculosis' in fname_lower:
        return "TB_Control"
    elif 'immunization' in fname_lower or 'vaccination' in fname_lower:
        return "Immunization"
    elif 'mental' in fname_lower or 'psychiatric' in fname_lower:
        return "Mental_Health"

    # Default
    return "Mixed"


def chunk_text(text: str, chunk_size: int = 200, overlap: int = 50) -> List[str]:
    """Simple word-based text chunking."""
    words = text.split()
    chunks = []

    i = 0
    while i < len(words):
        chunk_words = words[i:i + chunk_size]
        if not chunk_words:
            break
        chunks.append(' '.join(chunk_words))
        i += chunk_size - overlap

    return chunks


def load_metadata(pdf_path: Path) -> Dict:
    """Load JSON metadata for a PDF."""
    json_path = pdf_path.with_suffix('.json')
    if json_path.exists():
        try:
            return json.loads(json_path.read_text(encoding='utf-8'))
        except Exception as e:
            print(f"  ⚠️  Could not load metadata: {e}")
            return {}
    return {}


def generate_training_dataset(
    pdf_dir: Path,
    output_path: Path,
    max_pdfs: Optional[int] = None
) -> Dict:
    """
    Parse PDFs and generate JSONL training dataset.
    Returns statistics dictionary.
    """
    # Find all PDFs
    pdf_files = sorted(pdf_dir.rglob('*.pdf'))
    if max_pdfs:
        pdf_files = pdf_files[:max_pdfs]

    print(f"\n{'='*80}")
    print(f"GENERATING TRAINING DATASET")
    print(f"{'='*80}")
    print(f"\nFound {len(pdf_files)} PDFs to process")
    print(f"Output: {output_path}\n")

    training_records = []
    stats = {
        'total_pdfs': 0,
        'total_chunks': 0,
        'failed_pdfs': [],
        'label_distribution': Counter(),
        'source_distribution': Counter(),
    }

    for idx, pdf_path in enumerate(pdf_files, 1):
        print(f"[{idx}/{len(pdf_files)}] {pdf_path.name}...", end=' ', flush=True)

        try:
            # Load metadata
            metadata = load_metadata(pdf_path)
            source_org = metadata.get('source_org', 'Unknown')

            # Parse PDF
            result = parse_pdf(pdf_path)

            if result.total_chars < 100:
                print(f"⚠️  Skipped (insufficient text: {result.total_chars} chars)")
                stats['failed_pdfs'].append({
                    'file': pdf_path.name,
                    'reason': f'Insufficient text ({result.total_chars} chars)'
                })
                continue

            # Extract and clean text
            raw_text = result.full_text
            # Basic cleaning
            cleaned_text = ' '.join(raw_text.split())  # Normalize whitespace

            # Chunk text
            chunks = chunk_text(cleaned_text, chunk_size=200, overlap=50)

            if not chunks:
                print(f"⚠️  Skipped (no chunks generated)")
                stats['failed_pdfs'].append({
                    'file': pdf_path.name,
                    'reason': 'No chunks generated'
                })
                continue

            # Get label for this document
            doc_label = get_label_from_metadata(metadata, pdf_path.name)

            # Create training records
            for chunk_id, chunk_text_data in enumerate(chunks):
                if len(chunk_text_data.strip()) < 50:  # Skip very short chunks
                    continue

                record = {
                    'text': chunk_text_data,
                    'label': doc_label,
                    'source': pdf_path.name,
                    'source_org': source_org,
                    'chunk_id': chunk_id,
                }
                training_records.append(record)

            # Update stats
            stats['total_pdfs'] += 1
            stats['total_chunks'] += len(chunks)
            stats['label_distribution'][doc_label] += len(chunks)
            stats['source_distribution'][source_org] += 1

            print(f"[OK] {len(chunks)} chunks labeled as {doc_label}")

        except Exception as e:
            print(f"[ERROR] {e}")
            stats['failed_pdfs'].append({
                'file': pdf_path.name,
                'reason': str(e)
            })

    # Write JSONL file
    print(f"\nWriting {len(training_records)} training records to JSONL...")
    with open(output_path, 'w', encoding='utf-8') as f:
        for record in training_records:
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    # Generate summary
    summary = {
        'total_pdfs_processed': stats['total_pdfs'],
        'total_chunks_generated': stats['total_chunks'],
        'failed_pdfs': len(stats['failed_pdfs']),
        'output_file': str(output_path),
        'file_size_mb': round(output_path.stat().st_size / (1024 * 1024), 2) if output_path.exists() else 0,
        'label_distribution': dict(stats['label_distribution']),
        'source_distribution': dict(stats['source_distribution']),
    }

    # Print summary
    print(f"\n{'='*80}")
    print(f"TRAINING DATASET GENERATION COMPLETE")
    print(f"{'='*80}")
    print(f"\nSummary:")
    print(f"  PDFs processed:      {summary['total_pdfs_processed']}")
    print(f"  Training chunks:     {summary['total_chunks_generated']}")
    print(f"  Failed PDFs:         {summary['failed_pdfs']}")
    print(f"  Dataset file size:   {summary['file_size_mb']} MB")

    print(f"\nLabel Distribution:")
    total = summary['total_chunks_generated']
    if total > 0:
        for label, count in sorted(stats['label_distribution'].items(), key=lambda x: -x[1]):
            pct = (count / total) * 100
            print(f"  - {label:25s}: {count:6d} chunks ({pct:5.1f}%)")

    print(f"\nTop Source Organizations:")
    for source, count in sorted(stats['source_distribution'].items(), key=lambda x: -x[1])[:5]:
        print(f"  - {source[:50]:50s}: {count:3d} files")

    if stats['failed_pdfs']:
        print(f"\nFailed PDFs ({len(stats['failed_pdfs'])}):")
        for failure in stats['failed_pdfs'][:3]:
            print(f"  - {failure['file']}: {failure['reason']}")
        if len(stats['failed_pdfs']) > 3:
            print(f"  ... and {len(stats['failed_pdfs']) - 3} more")

    print(f"\nOutput: {output_path}")
    print(f"{'='*80}\n")

    return summary


if __name__ == '__main__':
    # Paths
    backend_dir = Path(__file__).parent
    raw_reports_dir = backend_dir / 'data' / 'raw_reports' / 'official'
    output_file = backend_dir / 'data' / 'training_dataset.jsonl'

    # Ensure output directory exists
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Generate dataset
    summary = generate_training_dataset(raw_reports_dir, output_file)

    # Save summary
    summary_file = output_file.parent / 'dataset_summary.json'
    summary_file.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(f"✅ Summary saved to: {summary_file}\n")
