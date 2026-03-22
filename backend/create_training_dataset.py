#!/usr/bin/env python3
"""
create_training_dataset.py — Parse PDFs and generate labeled JSONL training dataset
Usage:  python create_training_dataset.py [--max-pdfs N]
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List
from collections import defaultdict, Counter
from tqdm import tqdm
from loguru import logger

from config import RAW_REPORTS_DIR, TRAINING_DATA_PATH, PARSED_TEXT_DIR, TOP_LEVEL_LABELS
from pdf_parser import parse_pdf, PDFParseResult
from text_processor import get_processor


# ─────────────────────────────────────────────────────────────
#  Label mapping from metadata program_hint
# ─────────────────────────────────────────────────────────────
PROGRAM_HINT_TO_LABEL = {
    "TB_Control": "TB_Control",
    "Immunization": "Immunization",
    "Mental_Health": "Mental_Health",
    "Vector_Borne_Disease": "Vector_Borne_Disease",
    "Mixed": None,  # Will use keyword-based classification for mixed
}


def load_metadata(pdf_path: Path) -> Dict:
    """Load JSON metadata for a given PDF file."""
    json_path = pdf_path.with_suffix('.json')
    if json_path.exists():
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load metadata for {pdf_path.name}: {e}")
    return {}


def infer_label_from_metadata(metadata: Dict, text: str) -> str:
    """
    Infer label from metadata program_hint.
    For 'Mixed' documents, use keyword analysis to assign best label.
    """
    program_hint = metadata.get('program_hint', 'Mixed')

    # Direct mapping
    if program_hint in PROGRAM_HINT_TO_LABEL and PROGRAM_HINT_TO_LABEL[program_hint]:
        return PROGRAM_HINT_TO_LABEL[program_hint]

    # For Mixed or unknown, use keyword analysis
    processor = get_processor()
    keyword_hits = processor.keyword_hits(text)

    if keyword_hits:
        # Return the label with highest keyword boost
        return keyword_hits[0].label

    # Default fallback based on source_org
    source_org = metadata.get('source_org', '').lower()
    if 'vector' in source_org or 'ncvbdc' in source_org:
        return "Vector_Borne_Disease"
    elif 'immunization' in source_org or 'vaccination' in source_org:
        return "Immunization"
    elif 'mental' in source_org or 'psychiatric' in source_org:
        return "Mental_Health"
    elif 'tb' in source_org or 'tuberculosis' in source_org:
        return "TB_Control"

    # Ultimate fallback - distribute evenly among labels
    import random
    return random.choice(TOP_LEVEL_LABELS)


def parse_all_pdfs(max_pdfs: int = None) -> None:
    """
    Parse all PDFs in RAW_REPORTS_DIR and generate training dataset.
    """
    logger.info(f"Starting PDF parsing from: {RAW_REPORTS_DIR}")

    # Find all PDF files
    pdf_files = list(RAW_REPORTS_DIR.rglob('*.pdf'))
    logger.info(f"Found {len(pdf_files)} PDF files")

    if max_pdfs:
        pdf_files = pdf_files[:max_pdfs]
        logger.info(f"Limited to {max_pdfs} files")

    processor = get_processor()
    training_records = []
    stats = {
        'total_pdfs': 0,
        'total_chunks': 0,
        'failed_pdfs': [],
        'label_distribution': Counter(),
        'source_distribution': Counter(),
    }

    # Process each PDF
    for pdf_path in tqdm(pdf_files, desc="Parsing PDFs"):
        try:
            # Load metadata
            metadata = load_metadata(pdf_path)
            source_org = metadata.get('source_org', 'Unknown')

            # Parse PDF
            logger.debug(f"Parsing: {pdf_path.name}")
            result: PDFParseResult = parse_pdf(pdf_path)

            # Skip if no text extracted
            if result.total_chars < 100:
                logger.warning(f"Skipping {pdf_path.name} - insufficient text ({result.total_chars} chars)")
                stats['failed_pdfs'].append({
                    'file': pdf_path.name,
                    'reason': f'Insufficient text ({result.total_chars} chars)'
                })
                continue

            # Clean and process text
            raw_text = result.full_text
            cleaned_text = processor.clean(raw_text)

            # Chunk into segments
            chunks = processor.chunk(cleaned_text)

            if not chunks:
                logger.warning(f"Skipping {pdf_path.name} - no chunks generated")
                stats['failed_pdfs'].append({
                    'file': pdf_path.name,
                    'reason': 'No chunks generated'
                })
                continue

            # Infer label for this document
            doc_label = infer_label_from_metadata(metadata, cleaned_text)

            # Save parsed text to file
            parsed_file = PARSED_TEXT_DIR / f"{pdf_path.stem}.txt"
            parsed_file.write_text(cleaned_text, encoding='utf-8')

            # Create training records for each chunk
            for chunk in chunks:
                if len(chunk.text.strip()) < 50:  # Skip very short chunks
                    continue

                record = {
                    'text': chunk.text,
                    'label': doc_label,
                    'source': pdf_path.name,
                    'source_org': source_org,
                    'chunk_id': chunk.chunk_id,
                    'page_range': f"~{chunk.word_start // 300 + 1}-{chunk.word_end // 300 + 1}",  # Approx pages
                }
                training_records.append(record)

            # Update statistics
            stats['total_pdfs'] += 1
            stats['total_chunks'] += len(chunks)
            stats['label_distribution'][doc_label] += len(chunks)
            stats['source_distribution'][source_org] += 1

            logger.debug(f"✓ {pdf_path.name}: {len(chunks)} chunks, label={doc_label}")

        except Exception as e:
            logger.error(f"Failed to parse {pdf_path.name}: {e}")
            stats['failed_pdfs'].append({
                'file': pdf_path.name,
                'reason': str(e)
            })

    # Save training dataset
    logger.info(f"Saving training dataset to: {TRAINING_DATA_PATH}")
    with open(TRAINING_DATA_PATH, 'w', encoding='utf-8') as f:
        for record in training_records:
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    # Generate summary report
    summary = {
        'total_pdfs_processed': stats['total_pdfs'],
        'total_chunks_generated': stats['total_chunks'],
        'failed_pdfs': len(stats['failed_pdfs']),
        'label_distribution': dict(stats['label_distribution']),
        'source_distribution': dict(stats['source_distribution']),
        'training_file': str(TRAINING_DATA_PATH),
        'training_file_size_mb': round(TRAINING_DATA_PATH.stat().st_size / (1024 * 1024), 2),
    }

    # Save summary
    summary_path = TRAINING_DATA_PATH.parent / 'dataset_summary.json'
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')

    # Print summary
    print("\n" + "=" * 80)
    print("TRAINING DATASET GENERATION COMPLETE")
    print("=" * 80)
    print(f"\n📊 Summary:")
    print(f"  PDFs processed:     {summary['total_pdfs_processed']}")
    print(f"  Training chunks:    {summary['total_chunks_generated']}")
    print(f"  Failed PDFs:        {summary['failed_pdfs']}")
    print(f"  Dataset size:       {summary['training_file_size_mb']} MB")

    print(f"\n🏷️  Label Distribution:")
    for label, count in sorted(stats['label_distribution'].items(), key=lambda x: -x[1]):
        percentage = (count / summary['total_chunks_generated']) * 100
        print(f"  - {label:25s}: {count:5d} chunks ({percentage:5.1f}%)")

    print(f"\n📁 Source Organization Distribution:")
    for source, count in sorted(stats['source_distribution'].items(), key=lambda x: -x[1])[:10]:
        print(f"  - {source[:60]:60s}: {count:3d} files")

    if stats['failed_pdfs']:
        print(f"\n⚠️  Failed PDFs ({len(stats['failed_pdfs'])}):")
        for failure in stats['failed_pdfs'][:5]:
            print(f"  - {failure['file']}: {failure['reason']}")
        if len(stats['failed_pdfs']) > 5:
            print(f"  ... and {len(stats['failed_pdfs']) - 5} more")

    print(f"\n✅ Training dataset saved to: {TRAINING_DATA_PATH}")
    print(f"✅ Parsed text saved to: {PARSED_TEXT_DIR}")
    print(f"✅ Summary report saved to: {summary_path}")
    print("=" * 80 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Parse PDFs and create training dataset")
    parser.add_argument('--max-pdfs', type=int, help='Maximum number of PDFs to process')
    args = parser.parse_args()

    parse_all_pdfs(max_pdfs=args.max_pdfs)


if __name__ == '__main__':
    main()
