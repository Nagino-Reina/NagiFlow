# ADR-0009: Manuscript Import and Sentence Splitting

- Status: Accepted
- Date: 2026-11-26
- Deciders: project owner

## Context
A manuscript is imported, with several files joined into one book, and divided into chapters, sections, paragraphs and sentences. Every sentence can be traced to its place in the original, and the imported text is identical to the original unless the creator edits it. The formats that can be imported are a set of options, with docx and PDF first (FR-2.1 in [03 Requirements](../03-requirements.md)); the older doc format has Should priority (FR-2.3). Sentences go to speech synthesis one at a time (FR-3.1), and a narration script already holds one sentence per row (FR-2.2).

The criteria: nothing is changed, dropped or inserted in the text; each paragraph and sentence carries its position in the source; Traditional Chinese first, with Japanese and English, including vertical text, phonetic annotations (ruby), footnotes and tracked changes; licences that fit [ADR-0002](0002-third-party-licensing.md); no network and no large model; and public standards are preferred (design principle 4 in [01 Vision & Scope](../01-vision.md)).

What the sources say, as read on 2026-11-26:

- The docx format is the public standard [ECMA-376, 5th edition (December 2021), also ISO/IEC 29500](https://ecma-international.org/publications-and-standards/standards/ecma-376/).
- [`python-docx`](https://pypi.org/project/python-docx/) 1.2.0 (2025-06-16, MIT) documents that [paragraphs within revision marks do not appear in its list of paragraphs](https://github.com/python-openxml/python-docx/blob/master/src/docx/document.py). The text of a run is collected from [a fixed set of child elements](https://github.com/python-openxml/python-docx/blob/master/src/docx/oxml/text/run.py), and that file has no handling of ruby.
- [`lxml`](https://pypi.org/project/lxml/) 6.1.3 (2026-09-02, BSD-3-Clause) reads XML and ships wheels for Windows.
- [`pypdfium2`](https://pypi.org/project/pypdfium2/) 5.15.2 (2026-11-09, BSD-3-Clause or Apache-2.0, with wheels for Windows) returns [the bounding box of a single character; it states that it does not implement layout analysis such as detecting words, lines or paragraphs, and that the underlying interface may exclude or insert characters](https://github.com/pypdfium2-team/pypdfium2/blob/main/src/pypdfium2/_helpers/textpage.py).
- [`pdfminer.six`](https://pypi.org/project/pdfminer.six/) 20260107 (2026-01-07, MIT) lists [support for CJK languages and vertical writing and describes itself as community-maintained with limited maintainer availability](https://github.com/pdfminer/pdfminer.six/blob/master/README.md). Its [detection of vertical text is off by default, and the characters its layout analysis inserts are a separate class from the characters that have boundaries](https://github.com/pdfminer/pdfminer.six/blob/master/pdfminer/layout.py).
- [`PyMuPDF`](https://pypi.org/project/PyMuPDF/) 2.2 (2026-11-25) is licensed under the GNU Affero General Public License 3.0 or a commercial licence.
- LibreOffice is licensed under the [Mozilla Public License 2.0](https://www.libreoffice.org/about-us/licenses/) and [converts files from the command line without a user interface](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html).
- Unicode's rules for sentence boundaries, [UAX #29 (revision 49)](https://www.unicode.org/reports/tr29/), state that plain text provides inadequate information for determining good sentence boundaries. In [the property file of Unicode 18.0.0](https://www.unicode.org/Public/UCD/latest/ucd/auxiliary/SentenceBreakProperty.txt), the ideographic full stop and the full-width exclamation and question marks are sentence terminators, the corner brackets are closing punctuation, the ideographic and full-width commas and the em dash continue a sentence, and the horizontal ellipsis has no sentence property. CLDR's [tailoring for Chinese](https://github.com/unicode-org/cldr/blob/main/common/segments/zh.xml) covers line breaking only.
- [`sentencex`](https://pypi.org/project/sentencex/) 1.0.35 (2026-11-13, MIT, with wheels for Windows) states that [its segmentation is non-destructive, returns start and end indices, and uses the closest defined language for a language it does not define](https://github.com/wikimedia/sentencex/blob/master/README.md).
- GPT-SoVITS [replaces the ellipsis with a full stop and the double dash with a comma before splitting](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/GPT_SoVITS/TTS_infer_pack/text_segmentation_method.py), and offers a method that cuts every 50 characters.
- CSV is described in [RFC 4180](https://www.rfc-editor.org/rfc/rfc4180.txt), an informational document: fields that contain line breaks, double quotes or commas are enclosed in double quotes. Excel [opens a UTF-8 CSV file normally if it was saved with a byte order mark](https://support.microsoft.com/en-us/office/opening-csv-utf-8-files-correctly-in-excel-8a935af5-3416-4edd-ba7e-3dfd2bc4a032); Python's [`utf-8-sig` codec writes that mark and skips it on reading](https://docs.python.org/3/library/codecs.html).
- The LRC lyrics format is [timed text in which each line starts with a time tag, with no developer or formal specification named](https://en.wikipedia.org/wiki/LRC_(file_format)). [XLIFF 2.1](https://docs.oasis-open.org/xliff/xliff-core/v2.1/os/xliff-core-v2.1-os.html) is an OASIS standard in XML that holds segmented text for translation.

## Options Considered
**The form a manuscript takes inside the tool**

1. A table with one sentence per row, with a CSV file as its form on disk; every other format is converted into it — the same shape as the narration script, editable in a spreadsheet when a converter gets something wrong, and something another tool or an AI assistant can produce directly. The columns are ours to define.
2. Each format imported straight into the project with no common file form — no extra format to define, but no way round a converter that misreads a file.
3. LRC — every line needs a time, which does not exist before the audio is made, and the format has no specification.
4. XLIFF — a standard for segmented text, but XML that a spreadsheet cannot edit, and built for translation.

**Reading docx**

1. Our own reader over the standard, with `lxml` — ruby, footnotes, tracked changes and text boxes are handled as we decide, and each paragraph keeps its position. All of it is ours to write and test.
2. `python-docx` — leaves out paragraphs inside revision marks and does not handle ruby.
3. Other libraries and converters (docx2python, mammoth, pandoc, Docling, MarkItDown, unstructured) — helpers reported that each inserts markers, accepts all revisions, or outputs another format, and that none keeps positions in the source. Not verified.

**Reading PDF**

1. Characters with their coordinates from a permissively licensed library, with lines, paragraphs and reading order grouped by our own code — `pypdfium2` and `pdfminer.six` both qualify. Nothing was run on vertical Traditional Chinese text.
2. PyMuPDF — the most complete positions, a helper reported, but its licence allows it only as a separate program under ADR-0002.
3. Tools that analyse layout with models (Docling, Marker, MinerU) — helpers reported rewritten or reordered text, an open defect on vertical text and restricted model licences. Not verified.

**Reading doc**

1. Conversion to docx by a LibreOffice the creator has installed, run as a separate program — no parser of our own for a binary format. What the conversion keeps of ruby and tracked changes was not found.
2. Our own reader of the binary format, or older command-line converters — far more work for a Should requirement, or, as a helper reported, unmaintained and not available on Windows.

**Splitting sentences**

1. Our own rules on the character classes of UAX #29 — cut points are found on the original text, so joining the sentences gives the original. The cases specific to Chinese dialogue are ours to write and test.
2. `sentencex` — non-destructive and returns positions, but has no rules of its own for Chinese and no length limit; how it treats corner brackets was not found.
3. A model (wtpsplit) — a helper reported models of several hundred megabytes.
4. The splitters of speech engines — the one read rewrites punctuation before splitting.

## Decision
We chose the first option under each heading.

1. **Sentence table.** A manuscript is held as a table with one sentence per row. Its file form is a CSV file following RFC 4180 in UTF-8, written with a byte order mark and read with or without one. A row carries the text, its place in the structure of the book, annotations such as a reading, and the position in the source when a converter produced it. A CSV file written by hand or by another tool is imported as it stands and is not split again. The columns are designed in the architecture stage.
2. **Converters.** docx, PDF and doc are converters that produce this table. A further format is added as a further converter.
3. **docx.** The tool reads the XML of the file itself with `lxml`. Base text is the sentence text; a ruby reading is kept as an annotation and never mixed into the text. How tracked changes are resolved is shown to the creator rather than decided silently.
4. **PDF.** A permissively licensed library supplies each character with its coordinates and font size; grouping into lines and paragraphs, reading order and the separation of readings are the tool's own code. Scanned PDF files, which need text recognition, are not imported in the first version.
5. **doc.** A doc file is converted to docx by LibreOffice when the creator has it installed, then read as docx. Otherwise the creator saves the file as docx first, as FR-2.3 states.
6. **Sentence splitting.** The tool's own rules, based on the character classes of UAX #29, find cut points on the original text and never replace a character. Every run checks that the sentences joined together equal the original. Closing brackets stay with the sentence they end; an ellipsis or a double dash is never cut in half. Whether a sentence terminator inside quotation marks ends a sentence, and whether an ellipsis does, are settings. A sentence over an adjustable length is cut again at secondary punctuation.

## Consequences
- Positive: the guarantee that text is unchanged is checked by the tool on every import; a misread file can be corrected in a spreadsheet; converters are independent of one another and of the rest of the tool.
- Negative / costs: the docx reader, the grouping of PDF characters and the sentence rules are ours to write and test; no public test set for sentence splitting of Traditional Chinese fiction was found, so the cases have to be written; text recognised from a scanned page cannot be guaranteed identical and is left out.
- Follow-ups:
  - The PDF library is chosen between `pypdfium2` and `pdfminer.six` by running both on vertical Traditional Chinese pages with readings, footnotes and two columns, with the project owner's consent for the experiment. The same run shows what LibreOffice keeps when it converts a doc file.
  - That run was made on 2026-12-04, with the project owner's consent, on synthetic documents written with Word: vertical Traditional Chinese with Zhuyin readings, with two columns and with footnotes, each one page of about 240 characters, exported to PDF.
    - Both `pypdfium2` 5.15.2 and `pdfminer.six` 20260107 returned every character of the source with none missing, added or replaced, punctuation included, in under 0.04 seconds per file.
    - `pypdfium2` returned the characters in reading order in all three files, two columns included, and the font sizes as set: 12 for the text, 6 for readings and 9.96 for footnotes, so that readings and footnotes separate by size. `pdfminer.six` returned the characters in the order of the file's content, which was not the reading order, and a different size for a few characters, for example 3.2 where the other library gave 6. Its layout analysis for vertical text put the text in order but attached some readings to the wrong place.
    - `pypdfium2` is the library of decision 4; the project owner left the choice to the result of this run. Its licence is BSD-3-Clause or Apache-2.0 together with the licences of the PDFium library it carries. PDF files made by a typesetting program, files of many pages and pages with running heads were not tested and are tried when the converter is built.
    - LibreOffice 26.2.7, unpacked without installing, converted the four doc files to docx in 30 seconds. Against the docx files Word saved from the same documents, the base text was identical, and the readings as ruby with their base text, the footnotes, the tracked insertion and deletion, the comment, the vertical direction and the two columns were all kept.
  - Exporting a manuscript as the same table is not a requirement. It was noted on 2026-11-26 as a possible way to carry a manuscript between devices, to be taken up if that need is confirmed.
  - Formats that carry times, LRC among them, are considered with subtitles.
  - Confidence is high for the sentence table, the docx reader and the sentence rules, and moderate for PDF. The decision is revisited if a test shows that an existing library reads ruby and tracked changes correctly, or that `sentencex` handles Chinese dialogue as required.
