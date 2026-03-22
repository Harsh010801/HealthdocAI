#!/usr/bin/env python3
"""
Verification Script for Downloaded Data
Checks metadata integrity, file existence, and generates statistics
"""

import json
import hashlib
from pathlib import Path
from collections import defaultdict

def verify_checksum(file_path: Path, expected_checksum: str) -> bool:
    """Verify file checksum matches metadata"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha256.update(chunk)
    return sha256.hexdigest() == expected_checksum

def main():
    # Adjust path based on where files actually are
    base_paths = [
        Path('backend/backend/data/raw_reports/official'),
        Path('backend/data/raw_reports/official')
    ]

    base_path = None
    for path in base_paths:
        if path.exists():
            base_path = path
            break

    if not base_path:
        print("❌ No downloaded files found")
        return

    print(f"📂 Scanning: {base_path}")
    print("=" * 80)

    stats = {
        'total_pdfs': 0,
        'total_metadata': 0,
        'pdfs_without_metadata': [],
        'metadata_without_pdfs': [],
        'checksum_mismatches': [],
        'by_source': defaultdict(int),
        'by_program': defaultdict(int),
        'total_size_mb': 0
    }

    # Find all PDFs
    pdf_files = list(base_path.rglob('*.pdf'))
    json_files = list(base_path.rglob('*.json'))

    # Exclude summary file
    json_files = [j for j in json_files if 'summary' not in j.name.lower()]

    stats['total_pdfs'] = len(pdf_files)
    stats['total_metadata'] = len(json_files)

    print(f"Found {len(pdf_files)} PDF files")
    print(f"Found {len(json_files)} metadata files")
    print()

    # Verify each PDF has metadata
    for pdf_file in pdf_files:
        json_file = pdf_file.with_suffix('.json')

        if not json_file.exists():
            stats['pdfs_without_metadata'].append(pdf_file.name)
            continue

        # Read metadata
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)

            # Update statistics
            stats['by_source'][metadata.get('source_org', 'Unknown')] += 1
            stats['by_program'][metadata.get('program_hint', 'Unknown')] += 1
            stats['total_size_mb'] += metadata.get('file_size_bytes', 0) / (1024 * 1024)

            # Verify checksum
            expected_checksum = metadata.get('checksum_sha256')
            if expected_checksum:
                if not verify_checksum(pdf_file, expected_checksum):
                    stats['checksum_mismatches'].append(pdf_file.name)

        except Exception as e:
            print(f"⚠️  Error reading metadata for {pdf_file.name}: {e}")

    # Check for orphaned metadata
    for json_file in json_files:
        pdf_file = json_file.with_suffix('.pdf')
        if not pdf_file.exists():
            stats['metadata_without_pdfs'].append(json_file.name)

    # Print results
    print("\n" + "=" * 80)
    print("VERIFICATION RESULTS")
    print("=" * 80)

    print(f"\n📊 Summary:")
    print(f"  Total PDFs: {stats['total_pdfs']}")
    print(f"  Total Metadata Files: {stats['total_metadata']}")
    print(f"  Total Size: {stats['total_size_mb']:.2f} MB")

    print(f"\n🏢 By Source Organization:")
    for source, count in sorted(stats['by_source'].items(), key=lambda x: -x[1]):
        print(f"  - {source}: {count} files")

    print(f"\n🏥 By Program Category:")
    for program, count in sorted(stats['by_program'].items(), key=lambda x: -x[1]):
        print(f"  - {program}: {count} files")

    print(f"\n🔍 Quality Checks:")

    if stats['pdfs_without_metadata']:
        print(f"  ❌ PDFs without metadata: {len(stats['pdfs_without_metadata'])}")
        for name in stats['pdfs_without_metadata'][:5]:
            print(f"     - {name}")
    else:
        print(f"  ✅ All PDFs have metadata files")

    if stats['metadata_without_pdfs']:
        print(f"  ⚠️  Metadata without PDFs: {len(stats['metadata_without_pdfs'])}")
        for name in stats['metadata_without_pdfs'][:5]:
            print(f"     - {name}")
    else:
        print(f"  ✅ All metadata files have corresponding PDFs")

    if stats['checksum_mismatches']:
        print(f"  ❌ Checksum mismatches: {len(stats['checksum_mismatches'])}")
        for name in stats['checksum_mismatches']:
            print(f"     - {name}")
    else:
        print(f"  ✅ All checksums verified successfully")

    print("\n" + "=" * 80)

    if (not stats['pdfs_without_metadata'] and
        not stats['metadata_without_pdfs'] and
        not stats['checksum_mismatches']):
        print("✅ ALL VERIFICATION CHECKS PASSED!")
    else:
        print("⚠️  Some issues found - review above")

    print("=" * 80)

if __name__ == "__main__":
    main()
