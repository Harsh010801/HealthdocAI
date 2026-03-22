#!/usr/bin/env python3
"""
Real Data Downloader for Official Government Health Documents
Downloads PDFs from NHM, NCVBDC, Tamil Nadu portals with metadata tracking
"""

import os
import json
import hashlib
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_download.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class OfficialDataDownloader:
    """Download official government health documents with metadata tracking"""

    def __init__(self, base_dir: str = "backend/data/raw_reports/official"):
        self.base_dir = Path(base_dir)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.download_delay = 2  # seconds between downloads (be respectful)
        self.max_retries = 3
        self.timeout = 30

        # Statistics
        self.stats = {
            'total_downloaded': 0,
            'total_skipped': 0,
            'total_failed': 0,
            'by_source': {}
        }

    def _create_metadata(self, file_path: Path, source_url: str, source_org: str,
                        program_hint: str, access_type: str = "public") -> Dict:
        """Create metadata sidecar for downloaded file"""
        checksum = self._calculate_checksum(file_path)

        metadata = {
            "source_url": source_url,
            "source_org": source_org,
            "download_date": datetime.now().isoformat(),
            "program_hint": program_hint,
            "access_type": access_type,
            "checksum_sha256": checksum,
            "file_size_bytes": file_path.stat().st_size,
            "file_name": file_path.name
        }

        return metadata

    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA256 checksum of file"""
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _save_metadata(self, file_path: Path, metadata: Dict):
        """Save metadata as JSON sidecar"""
        metadata_path = file_path.with_suffix('.json')
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved metadata: {metadata_path.name}")

    def _is_duplicate(self, target_dir: Path, checksum: str) -> bool:
        """Check if file with same checksum already exists"""
        for json_file in target_dir.glob('*.json'):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    if metadata.get('checksum_sha256') == checksum:
                        logger.info(f"Duplicate found: {checksum[:16]}... (skipping)")
                        return True
            except Exception as e:
                logger.warning(f"Error reading metadata {json_file}: {e}")
        return False

    def _download_file(self, url: str, output_path: Path) -> bool:
        """Download file with retry logic"""
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Downloading: {url}")
                logger.info(f"Attempt {attempt + 1}/{self.max_retries}")

                response = self.session.get(url, timeout=self.timeout, stream=True)
                response.raise_for_status()

                # Check if it's actually a PDF
                content_type = response.headers.get('Content-Type', '')
                if 'pdf' not in content_type.lower() and not url.lower().endswith('.pdf'):
                    logger.warning(f"Not a PDF file: {content_type}")
                    # Still download but log warning

                # Download with progress
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                file_size = output_path.stat().st_size
                logger.info(f"Downloaded: {output_path.name} ({file_size:,} bytes)")
                return True

            except Exception as e:
                logger.error(f"Download failed (attempt {attempt + 1}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    if output_path.exists():
                        output_path.unlink()  # Clean up partial download
                    return False

        return False

    def download_with_metadata(self, url: str, output_dir: Path,
                              source_org: str, program_hint: str,
                              filename: Optional[str] = None) -> bool:
        """Download a file and create its metadata sidecar"""

        # Generate filename if not provided
        if not filename:
            parsed = urlparse(url)
            filename = os.path.basename(parsed.path)
            if not filename or filename == '':
                filename = f"document_{int(time.time())}.pdf"

        # Ensure .pdf extension
        if not filename.lower().endswith('.pdf'):
            filename += '.pdf'

        output_path = output_dir / filename

        # Skip if file already exists
        if output_path.exists():
            logger.info(f"File already exists: {filename} (skipping)")
            self.stats['total_skipped'] += 1
            return True

        # Download file
        if not self._download_file(url, output_path):
            self.stats['total_failed'] += 1
            return False

        # Calculate checksum and check for duplicates
        checksum = self._calculate_checksum(output_path)
        if self._is_duplicate(output_dir, checksum):
            output_path.unlink()  # Remove duplicate
            self.stats['total_skipped'] += 1
            return True

        # Create metadata
        metadata = self._create_metadata(
            output_path, url, source_org, program_hint
        )
        self._save_metadata(output_path, metadata)

        self.stats['total_downloaded'] += 1

        # Update source statistics
        if source_org not in self.stats['by_source']:
            self.stats['by_source'][source_org] = 0
        self.stats['by_source'][source_org] += 1

        # Be respectful - delay between downloads
        time.sleep(self.download_delay)

        return True

    def scrape_nhm_mis_reports(self, limit: int = 50) -> List[str]:
        """Scrape NHM MIS Reports page for PDF links"""
        url = "https://nhm.gov.in/index4.php?lang=1&level=0&linkid=457&lid=686"
        logger.info(f"Scraping NHM MIS Reports: {url}")

        pdf_links = []
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Find all PDF links
            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.lower().endswith('.pdf') or '/Doc/' in href or '/Pdf/' in href:
                    full_url = urljoin(url, href)
                    if full_url not in pdf_links:
                        pdf_links.append(full_url)
                        if len(pdf_links) >= limit:
                            break

            logger.info(f"Found {len(pdf_links)} PDF links from NHM MIS")

        except Exception as e:
            logger.error(f"Error scraping NHM MIS: {e}")

        return pdf_links

    def scrape_nhm_resources(self, limit: int = 30) -> List[str]:
        """Scrape NHM Resources and Reports page"""
        urls = [
            "https://nhm.gov.in/index4.php?lang=1&level=0&linkid=39&lid=43",
            "https://nhm.gov.in/index1.php?lang=1&level=1&sublinkid=1161&lid=649"
        ]

        pdf_links = []
        for url in urls:
            logger.info(f"Scraping NHM Resources: {url}")
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, 'html.parser')

                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if href.lower().endswith('.pdf') or '/Doc/' in href:
                        full_url = urljoin(url, href)
                        if full_url not in pdf_links:
                            pdf_links.append(full_url)
                            if len(pdf_links) >= limit:
                                return pdf_links

            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")

        logger.info(f"Found {len(pdf_links)} PDF links from NHM Resources")
        return pdf_links

    def scrape_ncvbdc_documents(self, limit: int = 50) -> List[str]:
        """Scrape NCVBDC for vector-borne disease documents"""
        urls = [
            "https://ncvbdc.mohfw.gov.in/index1.php?lang=1&level=1&sublinkid=5899&lid=3686",
            "https://ncvbdc.mohfw.gov.in/index1.php?lang=1&level=1&sublinkid=5879&lid=3957"
        ]

        pdf_links = []
        for url in urls:
            logger.info(f"Scraping NCVBDC: {url}")
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, 'html.parser')

                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if href.lower().endswith('.pdf') or '/Doc/' in href:
                        full_url = urljoin(url, href)
                        if full_url not in pdf_links:
                            pdf_links.append(full_url)
                            if len(pdf_links) >= limit:
                                return pdf_links

            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")

        logger.info(f"Found {len(pdf_links)} PDF links from NCVBDC")
        return pdf_links

    def scrape_tn_policy_notes(self, limit: int = 30) -> List[str]:
        """Scrape Tamil Nadu Policy Notes"""
        url = "https://www.tn.gov.in/document.php?dep_id=MTE=&year=MjAyNg==-MjAyNw==&cate_name=YWxs"
        logger.info(f"Scraping Tamil Nadu Policy Notes: {url}")

        pdf_links = []
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.lower().endswith('.pdf') or 'download' in href.lower():
                    full_url = urljoin(url, href)
                    if full_url not in pdf_links:
                        pdf_links.append(full_url)
                        if len(pdf_links) >= limit:
                            break

            logger.info(f"Found {len(pdf_links)} PDF links from TN Policy Notes")

        except Exception as e:
            logger.error(f"Error scraping TN Policy Notes: {e}")

        return pdf_links

    def scrape_tn_government_orders(self, limit: int = 30) -> List[str]:
        """Scrape Tamil Nadu Government Orders"""
        url = "https://www.tn.gov.in/go.php?dep_id=MTE=&year=MjAyNw=="
        logger.info(f"Scraping Tamil Nadu Government Orders: {url}")

        pdf_links = []
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.lower().endswith('.pdf') or 'download' in href.lower():
                    full_url = urljoin(url, href)
                    if full_url not in pdf_links:
                        pdf_links.append(full_url)
                        if len(pdf_links) >= limit:
                            break

            logger.info(f"Found {len(pdf_links)} PDF links from TN G.O.")

        except Exception as e:
            logger.error(f"Error scraping TN G.O.: {e}")

        return pdf_links

    def download_nhm_documents(self, max_files: int = 150):
        """Download NHM MIS and Resources documents"""
        logger.info("=" * 80)
        logger.info("DOWNLOADING NHM DOCUMENTS")
        logger.info("=" * 80)

        output_dir = self.base_dir / "national" / "nhm"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Get PDF links from both sources
        mis_links = self.scrape_nhm_mis_reports(limit=max_files // 2)
        resource_links = self.scrape_nhm_resources(limit=max_files // 2)

        all_links = list(set(mis_links + resource_links))[:max_files]

        logger.info(f"Downloading {len(all_links)} NHM documents...")

        for i, url in enumerate(all_links, 1):
            logger.info(f"\n[{i}/{len(all_links)}] Processing: {url}")

            # Determine program hint from filename/URL
            program_hint = "Mixed"
            url_lower = url.lower()
            if 'tb' in url_lower or 'ntep' in url_lower or 'tuberculosis' in url_lower:
                program_hint = "TB_Control"
            elif 'immun' in url_lower or 'uip' in url_lower or 'vaccination' in url_lower:
                program_hint = "Immunization"
            elif 'mental' in url_lower or 'dmhp' in url_lower:
                program_hint = "Mental_Health"
            elif 'vector' in url_lower or 'malaria' in url_lower or 'dengue' in url_lower:
                program_hint = "Vector_Borne_Disease"

            self.download_with_metadata(
                url=url,
                output_dir=output_dir,
                source_org="National Health Mission (NHM), MoHFW",
                program_hint=program_hint
            )

    def download_ncvbdc_documents(self, max_files: int = 50):
        """Download NCVBDC vector-borne disease documents"""
        logger.info("=" * 80)
        logger.info("DOWNLOADING NCVBDC DOCUMENTS")
        logger.info("=" * 80)

        output_dir = self.base_dir / "national" / "ncvbdc"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Get PDF links
        pdf_links = self.scrape_ncvbdc_documents(limit=max_files)

        # Also add known direct links
        direct_links = [
            "https://ncvbdc.mohfw.gov.in/Doc/tech-specification/Decentralization-of-LLIN-2-Jan-2026.pdf",
            "https://ncvbdc.mohfw.gov.in/Doc/Decentralized-procurement-Anti-Malaria-Drugs-NCVBDC-24-11-2025.pdf"
        ]

        all_links = list(set(pdf_links + direct_links))[:max_files]

        logger.info(f"Downloading {len(all_links)} NCVBDC documents...")

        for i, url in enumerate(all_links, 1):
            logger.info(f"\n[{i}/{len(all_links)}] Processing: {url}")

            self.download_with_metadata(
                url=url,
                output_dir=output_dir,
                source_org="National Centre for Vector Borne Diseases Control (NCVBDC), MoHFW",
                program_hint="Vector_Borne_Disease"
            )

    def download_tn_documents(self, max_files: int = 70):
        """Download Tamil Nadu policy notes and government orders"""
        logger.info("=" * 80)
        logger.info("DOWNLOADING TAMIL NADU DOCUMENTS")
        logger.info("=" * 80)

        # Policy Notes
        policy_dir = self.base_dir / "state" / "tamil_nadu" / "policy_notes"
        policy_dir.mkdir(parents=True, exist_ok=True)

        policy_links = self.scrape_tn_policy_notes(limit=max_files // 2)

        logger.info(f"Downloading {len(policy_links)} TN Policy Notes...")

        for i, url in enumerate(policy_links, 1):
            logger.info(f"\n[{i}/{len(policy_links)}] Processing: {url}")

            program_hint = "Mixed"
            url_lower = url.lower()
            if 'tb' in url_lower:
                program_hint = "TB_Control"
            elif 'immun' in url_lower or 'vaccin' in url_lower:
                program_hint = "Immunization"
            elif 'mental' in url_lower:
                program_hint = "Mental_Health"
            elif 'vector' in url_lower or 'malaria' in url_lower or 'dengue' in url_lower:
                program_hint = "Vector_Borne_Disease"

            self.download_with_metadata(
                url=url,
                output_dir=policy_dir,
                source_org="Government of Tamil Nadu - Health and Family Welfare Department",
                program_hint=program_hint
            )

        # Government Orders
        go_dir = self.base_dir / "state" / "tamil_nadu" / "go_orders"
        go_dir.mkdir(parents=True, exist_ok=True)

        go_links = self.scrape_tn_government_orders(limit=max_files // 2)

        logger.info(f"Downloading {len(go_links)} TN Government Orders...")

        for i, url in enumerate(go_links, 1):
            logger.info(f"\n[{i}/{len(go_links)}] Processing: {url}")

            program_hint = "Mixed"
            url_lower = url.lower()
            if 'tb' in url_lower:
                program_hint = "TB_Control"
            elif 'immun' in url_lower or 'vaccin' in url_lower:
                program_hint = "Immunization"
            elif 'mental' in url_lower:
                program_hint = "Mental_Health"
            elif 'vector' in url_lower or 'malaria' in url_lower or 'dengue' in url_lower:
                program_hint = "Vector_Borne_Disease"

            self.download_with_metadata(
                url=url,
                output_dir=go_dir,
                source_org="Government of Tamil Nadu - Health and Family Welfare Department",
                program_hint=program_hint
            )

    def generate_summary_report(self):
        """Generate download summary report"""
        logger.info("=" * 80)
        logger.info("DOWNLOAD SUMMARY")
        logger.info("=" * 80)

        logger.info(f"Total Downloaded: {self.stats['total_downloaded']}")
        logger.info(f"Total Skipped: {self.stats['total_skipped']}")
        logger.info(f"Total Failed: {self.stats['total_failed']}")
        logger.info("\nBy Source:")
        for source, count in self.stats['by_source'].items():
            logger.info(f"  - {source}: {count}")

        # Save summary to file
        summary_path = self.base_dir / "download_summary.json"
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump({
                'generated_at': datetime.now().isoformat(),
                'statistics': self.stats
            }, f, indent=2)

        logger.info(f"\nSummary saved to: {summary_path}")


def main():
    """Main execution function"""
    logger.info("=" * 80)
    logger.info("OFFICIAL DATA DOWNLOADER - STARTING")
    logger.info("=" * 80)

    downloader = OfficialDataDownloader()

    # Download from all sources
    downloader.download_nhm_documents(max_files=150)
    downloader.download_ncvbdc_documents(max_files=50)
    downloader.download_tn_documents(max_files=70)

    # Generate summary
    downloader.generate_summary_report()

    logger.info("=" * 80)
    logger.info("DOWNLOAD PROCESS COMPLETED")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
