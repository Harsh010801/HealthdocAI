#!/usr/bin/env python3
"""
Reorganize downloaded files from backend/backend/ to backend/
"""

import shutil
from pathlib import Path
import json

def main():
    # Source and destination (fixing double backend)
    src = Path('backend/backend/data/raw_reports/official')
    dst = Path('backend/data/raw_reports/official')

    # Move all files
    if src.exists():
        for item in ['national', 'state']:
            src_dir = src / item
            if src_dir.exists():
                dst_dir = dst / item
                if dst_dir.exists():
                    shutil.rmtree(dst_dir)
                shutil.copytree(src_dir, dst_dir)
                print(f'✓ Moved {src_dir} to {dst_dir}')

        # Also move summary if exists
        summary_src = src / 'download_summary.json'
        summary_dst = dst / 'download_summary.json'
        if summary_src.exists():
            shutil.copy2(summary_src, summary_dst)
            print(f'✓ Moved summary file')

        # Count files
        pdf_count = len(list(dst.rglob('*.pdf')))
        json_count = len(list(dst.rglob('*.json'))) - 1  # Exclude summary

        print(f'\n✓ Reorganization complete!')
        print(f'  - PDF files: {pdf_count}')
        print(f'  - Metadata files: {json_count}')
        print(f'  - Location: {dst.absolute()}')

        # Cleanup source
        src_root = Path('backend/backend')
        if src_root.exists():
            shutil.rmtree(src_root)
            print(f'✓ Cleaned up temporary directory')

    else:
        print('Source directory not found')

if __name__ == "__main__":
    main()
