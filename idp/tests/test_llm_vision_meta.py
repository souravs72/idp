# Copyright (c) 2026, Sanjay Kumar and contributors
# For license information, please see license.txt

"""A model page read says how many pages it read and claims no confidence.

Callers: python -m unittest idp.tests.test_llm_vision_meta.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock


def _blank_pdf(pages: int) -> str:
	import pypdfium2 as pdfium

	pdf = pdfium.PdfDocument.new()
	for _ in range(pages):
		pdf.new_page(200, 200)
	handle, path = tempfile.mkstemp(suffix=".pdf")
	os.close(handle)
	pdf.save(path)
	pdf.close()
	return path


class TestReadPagesMeta(unittest.TestCase):
	def setUp(self):
		self.client = mock.patch("idp.extractors.llm_vision._vision_client", return_value=object())
		self.page = mock.patch("idp.extractors.llm_vision._read_page", return_value="TAX INVOICE")
		self.client.start()
		self.page.start()

	def tearDown(self):
		mock.patch.stopall()

	def test_long_pdf_reports_pages_skipped(self):
		from idp.extractors.llm_vision import _MAX_PAGES, read_pages_meta

		path = _blank_pdf(_MAX_PAGES + 2)
		try:
			text, read, total = read_pages_meta(path)
		finally:
			os.remove(path)
		self.assertEqual(read, _MAX_PAGES)
		self.assertEqual(total, _MAX_PAGES + 2)
		self.assertIn("TAX INVOICE", text)

	def test_short_pdf_reads_every_page(self):
		from idp.extractors.llm_vision import read_pages_meta

		path = _blank_pdf(2)
		try:
			_text, read, total = read_pages_meta(path)
		finally:
			os.remove(path)
		self.assertEqual((read, total), (2, 2))

	def test_read_pages_still_returns_text(self):
		from idp.extractors.llm_vision import read_pages

		path = _blank_pdf(1)
		try:
			self.assertIn("TAX INVOICE", read_pages(path))
		finally:
			os.remove(path)


class TestModelReadConfidence(unittest.TestCase):
	def test_image_read_by_model_claims_no_confidence(self):
		from idp.extractors.extractor import ImageExtractor

		with mock.patch("idp.extractors.extractor._ocr_engine_preference", return_value="llm"), mock.patch(
			"idp.extractors.llm_vision.read_pages_meta", return_value=("TAX INVOICE", 1, 1)
		):
			result = ImageExtractor().extract("/tmp/page.png")
		self.assertIsNone(result.confidence)
		self.assertEqual(result.metadata["pages_read"], 1)
		self.assertEqual(result.metadata["page_count"], 1)

	def test_scanned_pdf_read_by_model_reports_pages(self):
		from idp.extractors.extractor import PDFExtractor

		path = _blank_pdf(5)
		try:
			with mock.patch("idp.extractors.extractor._ocr_engine_preference", return_value="llm"), mock.patch(
				"idp.extractors.llm_vision.read_pages_meta", return_value=("TAX INVOICE", 3, 5)
			):
				result = PDFExtractor().extract(path)
		finally:
			os.remove(path)
		self.assertIsNone(result.confidence)
		self.assertEqual(result.metadata["pages_read"], 3)
		self.assertEqual(result.metadata["page_count"], 5)


if __name__ == "__main__":
	unittest.main()
