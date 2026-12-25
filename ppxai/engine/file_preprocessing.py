"""
File preprocessing dispatcher for multimodal attachments.

Phase 2.2 (v1.17.4). Central entry point that takes raw file bytes and a
target model, and produces one or more OpenAI-format content parts ready
to merge into a user message. Called by `/attach`, the server chat route
(Phase 3), and future bulk upload tooling.

The dispatcher is the glue between four independent building blocks
landed earlier in Phase 2:

    SessionFileStore (2.1)       → durable binary storage, file_id refs
    ModelProfile.supports_vision (2.5) → image routing decision
    validate_image (2.6)         → format + size validation
    VL sidecar (2.7, pending)    → captioning fallback for text-only models

Responsibilities:

1. **Classify** the input by media type (image / text / pdf / office / other).
   Uses magic-byte sniffing for images so a misnamed file is still
   routed correctly; falls back to MIME detection + extension for text
   and office formats.

2. **Validate** images through the Phase 2.6 pipeline (format, size,
   dimensions, provider-aware limits). Validation failures produce a
   clear `error` on the result so the caller can surface a human-readable
   reason.

3. **Persist** binary content (images, PDFs, office documents) via
   `SessionFileStore` so the caller gets a stable `file_id` back. Text
   files are NOT persisted — they're inlined into the prompt directly.

4. **Route** images based on `supports_vision(model)`:
       - Vision-capable model → emit an `image_url` content part pointing
         at the persisted bytes (via a data: URI for in-memory use;
         serialization rewrites it to file_id at save time).
       - Text-only model + VL sidecar configured → call the captioner,
         emit a text part `[Image: name — <caption>]`.
       - Text-only model + no sidecar → emit a placeholder text part
         `[Image: name — vision not supported by current model]` so
         the user sees what was dropped and why.

5. **Return** a single `PreprocessResult` dataclass carrying the content
   parts, optional `file_id`, any warnings, and an error string on
   failure. Callers iterate over multiple files, collect all their
   parts, and merge with the user's prompt text into the final message
   content list.

Design: zero direct engine import. The function takes an optional
`file_store` and optional `vl_captioner` callable so tests can exercise
it in isolation, and so future clients (server route, batch scripts)
can drive it without instantiating an `EngineClient`.
"""

from __future__ import annotations

import base64
import mimetypes
from collections.abc import Callable
from dataclasses import dataclass, field
from importlib.util import find_spec
from pathlib import Path
from typing import Any

from ppxai.constants import install_extra_hint

from .image_validation import sniff_media_type, validate_image
from .model_facts import supports_vision as model_supports_vision
from .session_store import (
    KIND_IMAGE,
    KIND_OFFICE,
    KIND_OTHER,
    KIND_PDF,
    KIND_TEXT,
    SessionFileStore,
    classify_kind,
)
from .types import (
    ArtifactRef,
    ImageAttachmentRef,
    OfficeAttachmentRef,
    PdfAttachmentRef,
    TextAttachmentRef,
)
from .uploaded_file import make_uploaded_file_block

# VL captioner signature — Phase 2.7 will wire EngineClient.caption_image
# here. Takes (name, media_type, data) and returns a short text caption.
# Must be synchronous to keep `preprocess_file` simple; callers wanting
# async must wrap it themselves.
VLCaptioner = Callable[[str, str, bytes], str]


@dataclass
class PreprocessResult:
    """Outcome of running one file through the preprocessing dispatcher.

    Attributes:
        ok: True if the file was successfully prepared for sending.
            False results carry a non-empty `error` explaining why.
        parts: OpenAI-format content parts to merge into the user
            message. Empty when ok=False. For images with vision
            support: one `image_url` block. For text files: one
            `text` block containing the `<file name="…">` wrapper.
            For PDFs / Office: one `text` block containing the
            `<uploaded_file>` reference with metadata.
        file_id: SessionFileStore identifier when persisted bytes
            exist (image, pdf, office). Empty for text-only files.
            On failure it is usually empty, EXCEPT the image
            fail-loud path (Item 24), which still surfaces the
            file_id since the bytes were persisted before routing
            failed — a later retry can reach the same asset.
        name: Canonical display name (basename only, sanitized).
        media_type: Canonical MIME type (may differ from what the
            caller declared — magic-byte sniffing wins).
        kind: Broad category — "image" | "text" | "pdf" | "office"
            | "other". Used by UI layers deciding which icon/chip
            style to render.
        warnings: Non-fatal notes — e.g., "PDF page count unknown
            (pypdf not installed)" or "image too large for current
            provider but sent anyway with override".
        error: Human-readable rejection reason when ok=False.
    """
    ok: bool
    parts: list[dict[str, Any]] = field(default_factory=list)
    file_id: str = ""
    name: str = ""
    media_type: str = ""
    kind: str = ""
    warnings: list[str] = field(default_factory=list)
    error: str = ""
    # ADR 0006 Step 1 (v1.18.6) — kind-specific ArtifactRef the producer
    # branch populated for this file. Caller threads this through
    # build_multimodal_content → EngineClient.chat(attachment_refs=)
    # so Message.attachments is populated from the producer side
    # WITHOUT re-deriving via extract_attachment_refs from in-block keys.
    # block_index=0 here (single block per PreprocessResult);
    # build_multimodal_content re-bases when assembling multi-file message.
    # None for failed preprocesses (ok=False) and for placeholder-text
    # fallback paths where no actual artifact survives.
    attachment_ref: ArtifactRef | None = None


# Defer pypdf import to the caller of _count_pdf_pages — pypdf is an
# optional dependency shipped under the `[data]` extras group (Phase 2.9).
# Preprocessing still works without it; PDF page count becomes unknown.
def _count_pdf_pages(data: bytes) -> int | None:
    """Return PDF page count, or None if pypdf is unavailable / data is malformed."""
    try:
        import pypdf  # noqa: PLC0415 — optional dep, local import
    except ImportError:
        return None

    try:
        import io
        reader = pypdf.PdfReader(io.BytesIO(data))
        return len(reader.pages)
    except Exception:
        # Corrupt PDF, encrypted, or library version mismatch — return
        # None rather than propagating. The caller surfaces a warning.
        return None


def _sanitize_name(name: str) -> str:
    """Strip directory components and whitespace from a filename.

    Matches the defensive handling in SessionFileStore.save() but runs
    here too so the returned `PreprocessResult.name` is already clean
    for UI display even when the file is rejected before reaching the
    store.
    """
    if not name:
        return "file"
    return Path(name).name.strip() or "file"


def _decode_text(data: bytes) -> str:
    """Best-effort UTF-8 decode with replacement on invalid bytes.

    Text files may contain non-UTF-8 sequences (Windows CP1252,
    binary-ish config files, etc.). Using `errors='replace'` means
    we never crash on encoding issues — the model sees U+FFFD
    markers where bytes couldn't be decoded, which is better than
    dropping the entire file.
    """
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="replace")


def _classify_file(name: str, data: bytes, declared_media_type: str | None) -> tuple[str, str]:
    """Determine canonical (media_type, kind) for the input.

    Priority:
    1. Magic-byte sniffing wins for images — a PNG named photo.jpg
       is still a PNG and must be routed correctly.
    2. Declared media type from the caller (HTTP header, /attach command).
    3. mimetypes.guess_type(name) from filename extension.
    4. `application/octet-stream` fallback.

    Then `session_store.classify_kind` maps (media_type, name) to the
    broad kind category used by downstream routing.
    """
    # Image sniffing trumps everything — lets us correct mislabeled files.
    sniffed = sniff_media_type(data)
    if sniffed:
        return sniffed, KIND_IMAGE

    if declared_media_type:
        media_type = declared_media_type
    else:
        guessed, _ = mimetypes.guess_type(name)
        media_type = guessed or "application/octet-stream"

    kind = classify_kind(media_type, name)
    return media_type, kind


# =============================================================================
# Per-kind handlers
# =============================================================================


def _preprocess_image(
    name: str,
    data: bytes,
    media_type: str,
    *,
    model: str,
    provider: str | None,
    file_store: SessionFileStore | None,
    vl_captioner: VLCaptioner | None,
    shell_image_route: bool = False,
) -> PreprocessResult:
    """Validate + route an image attachment.

    Flow:
    1. Validate format + size via Phase 2.6 pipeline.
    2. If invalid → PreprocessResult(ok=False, error=<reason>).
    3. Persist bytes to SessionFileStore (if available) to get a
       stable file_id.
    4. Route by image-consumption capability (v1.19.0 — fail-loud):
        - model supports vision → emit image_url data URI content part.
        - else VL captioner returns a caption → emit text caption.
        - else `shell_image_route` (session has the shell tool + the
          image is persisted on disk) → emit a text block telling the
          model the on-disk path so it can OCR/convert via a system CLI
          (ImageMagick, tesseract, …).
        - else → ok=False. There is NO path that can consume the image,
          so we do NOT emit a silent placeholder (which fed model
          hallucination — debt Item 24). The caller surfaces the error
          and blocks the send; the user must switch to a vision-capable
          model, restart with a reachable VL sidecar, or enable the
          shell tool with an image utility installed.
    """
    validation = validate_image(
        data,
        declared_media_type=media_type,
        provider=provider,
    )
    if not validation.ok:
        return PreprocessResult(
            ok=False,
            name=name,
            media_type=media_type,
            kind=KIND_IMAGE,
            error=validation.reason,
        )

    # Sniffed media type is authoritative.
    canonical_mt = validation.media_type or media_type

    # Persist to the store (if wired) so the caller gets a stable file_id.
    file_id = ""
    on_disk_path = ""  # absolute path for the shell-CLI route (v1.19.0)
    warnings: list[str] = []
    if file_store is not None:
        try:
            meta = file_store.save(name, data, media_type=canonical_mt)
            file_id = meta.file_id
            name = meta.name  # canonicalized basename
            on_disk_path = str(meta.path)
        except OSError as exc:
            warnings.append(
                f"file_store.save failed ({exc}); continuing without persistence"
            )

    # Emit a token-cost hint as a warning so UIs can surface it.
    if validation.estimated_tokens:
        warnings.append(
            f"~{validation.estimated_tokens} tokens "
            f"({validation.width}x{validation.height})"
        )

    # Routing decision: vision-capable model vs text-only + fallbacks.
    if model and model_supports_vision(model):
        b64 = base64.b64encode(data).decode("ascii")
        # ADR 0006 Step 7c (v1.18.6): block carries ONLY OpenAI-spec
        # keys ({type, image_url}). Engine-internal metadata
        # (name, file_id, media_type) lives on the ImageAttachmentRef
        # below, in Message.attachments. The wire validator
        # (uploaded_file.assert_wire_blocks_clean) enforces this
        # cleanliness defensively in __debug__ builds.
        block: dict[str, Any] = {
            "type": "image_url",
            "image_url": {
                "url": f"data:{canonical_mt};base64,{b64}",
            },
        }
        ref = ImageAttachmentRef(
            block_index=0,
            name=name,
            file_id=file_id,
            media_type=canonical_mt,
        )
        return PreprocessResult(
            ok=True,
            parts=[block],
            file_id=file_id,
            name=name,
            media_type=canonical_mt,
            kind=KIND_IMAGE,
            warnings=warnings,
            attachment_ref=ref,
        )

    # Text-only model path. Try the VL sidecar captioner if one is wired.
    if vl_captioner is not None:
        try:
            caption = vl_captioner(name, canonical_mt, data)
        except Exception as exc:  # pragma: no cover — captioner is user code
            warnings.append(f"VL captioner raised: {exc}")
            caption = ""

        if caption:
            text_block = {
                "type": "text",
                "text": f"[Image: {name} — {caption}]",
            }
            return PreprocessResult(
                ok=True,
                parts=[text_block],
                file_id=file_id,
                name=name,
                media_type=canonical_mt,
                kind=KIND_IMAGE,
                warnings=warnings,
            )

    # Shell-CLI route (v1.19.0): the active model can't see the image and
    # the sidecar didn't caption it, but the session has the shell tool AND
    # the image is persisted on disk — so a system image utility
    # (ImageMagick `magick`/`convert`, `tesseract`, `pdftoppm`, …) can read
    # it from the path. Hand the model the on-disk path instead of a dead
    # placeholder. We deliberately do NOT probe for a specific utility: if
    # none is installed the model's shell call fails with a real, reportable
    # error — honest, no silent drop, no upfront probe cost. Requires a real
    # path; with no file_store there is nothing on disk to point at.
    if shell_image_route and on_disk_path:
        text_block = {
            "type": "text",
            "text": (
                f"[Image attachment: {name} ({canonical_mt}). The active "
                f"model cannot view images directly and no vision sidecar "
                f"captioned it. The file is on disk at: {on_disk_path}\n"
                f"Use the shell tool with an installed image utility "
                f"(e.g. `tesseract {on_disk_path} -` for OCR, or "
                f"`magick identify {on_disk_path}`) to inspect it. Do NOT "
                f"guess the image's contents.]"
            ),
        }
        return PreprocessResult(
            ok=True,
            parts=[text_block],
            file_id=file_id,
            name=name,
            media_type=canonical_mt,
            kind=KIND_IMAGE,
            warnings=warnings + [
                f"{name}: routed to shell-CLI inspection (model is not "
                f"vision-capable; path surfaced for OCR/convert tools)"
            ],
        )

    # No path can consume this image — fail loud (debt Item 24, v1.19.0).
    # Previously this emitted an ok=True text placeholder, which the model
    # then hallucinated a description for. We now reject so the caller
    # blocks the send and the user gets an actionable instruction instead
    # of a confidently-wrong answer about an image nobody could read.
    if model:
        reason = (
            f"{model} cannot read images and no VL sidecar is reachable. "
            f"Switch to a vision-capable model (e.g. gpt-5.5, gemini-3-flash), "
            f"restart the session with a reachable VL sidecar, or enable the "
            f"shell tool with an image utility (ImageMagick/tesseract) installed."
        )
    else:
        reason = (
            "no model is selected and no VL sidecar is reachable, so this "
            "image cannot be processed. Select a vision-capable model or "
            "configure a reachable VL sidecar, then re-attach."
        )
    return PreprocessResult(
        ok=False,
        # The bytes WERE persisted above — surface the file_id even on the
        # failure so a later retry (vision model / sidecar / shell utility)
        # can reach the same on-disk asset without re-uploading. Item 24.
        file_id=file_id,
        name=name,
        media_type=canonical_mt,
        kind=KIND_IMAGE,
        warnings=warnings,
        error=reason,
    )


def _is_csv_file(name: str, media_type: str) -> bool:
    """Check if a file is a CSV based on extension or media type."""
    return (
        media_type == "text/csv"
        or name.lower().endswith(".csv")
    )


# Threshold above which CSVs are lazy-loaded via SessionFileStore
# instead of inlined into the prompt. 50 KB is generous for text
# context but prevents multi-MB data files from eating the context
# window.
_CSV_LAZY_THRESHOLD = 50 * 1024  # 50 KB


def count_csv_rows_cols(data: bytes) -> tuple[int, int]:
    """Count rows and columns in a CSV. Returns (rows, columns).

    Uses csv.reader with delimiter sniffing. Row count excludes the
    header row. Returns (0, 0) on empty or unparseable data.

    R8: sniff the delimiter on the first 8 KB only, then stream the
    original bytes through TextIOWrapper so csv.reader iterates
    row-by-row without ever materializing the whole file as a Python
    string. For a 500 MB CSV this keeps peak memory at roughly the
    TextIOWrapper buffer (~8 KB) + one decoded row, instead of
    allocating a multi-hundred-MB string just to sniff the shape.

    Pure function. Public so the R8 streaming regression test can
    exercise it directly (v1.18.0 Phase 5g).
    """
    import csv as _csv
    import io as _io

    # Sniff on a small sample — enough for the delimiter heuristic,
    # no need to decode the full buffer.
    sample = _decode_text(data[:8192])
    try:
        dialect = _csv.Sniffer().sniff(sample)
        delimiter = dialect.delimiter
    except _csv.Error:
        delimiter = ","

    # Stream the raw bytes. TextIOWrapper decodes incrementally, so
    # csv.reader pulls one row's worth of text at a time.
    stream = _io.TextIOWrapper(
        _io.BytesIO(data), encoding="utf-8", errors="replace", newline=""
    )
    reader = _csv.reader(stream, delimiter=delimiter)
    try:
        header = next(reader)
    except StopIteration:
        return 0, 0
    columns = len(header)
    data_rows = sum(1 for _ in reader)
    return data_rows, columns


def _preprocess_csv(
    name: str,
    data: bytes,
    media_type: str,
    *,
    file_store: SessionFileStore | None,
) -> PreprocessResult:
    """Persist a large CSV and emit a text reference with metadata.

    Large CSVs are NOT inlined — instead the model sees a marker
    indicating the file is available via the read_csv and
    list_csv_columns tools. This mirrors the PDF lazy-loading pattern.
    """
    warnings: list[str] = []

    file_id = ""
    if file_store is not None:
        try:
            meta = file_store.save(name, data, media_type=media_type)
            file_id = meta.file_id
            name = meta.name
        except OSError as exc:
            return PreprocessResult(
                ok=False,
                name=name,
                media_type=media_type,
                kind=KIND_TEXT,
                error=f"file_store.save failed: {exc}",
            )
    else:
        warnings.append(
            "No SessionFileStore wired — CSV will be unreachable to tools"
        )

    row_count, col_count = count_csv_rows_cols(data)
    size_kb = len(data) / 1024

    # R5 (v1.17.6): emit the first-class uploaded_file block. Provider
    # adapters flatten this back to the legacy text marker before the
    # API call via `flatten_uploaded_file_blocks`, so the LLM sees the
    # same string it did pre-R5.
    block = make_uploaded_file_block(
        name=name,
        media_type="text/csv",
        file_id=file_id,
        summary=(
            f"CSV attached: {name} ({row_count} rows, {col_count} columns, "
            f"{size_kb:.1f} KB). Use the read_csv tool to access its content."
        ),
        extra={
            "rows": str(row_count),
            "columns": str(col_count),
            "size_kb": f"{size_kb:.1f}",
        },
    )

    # ADR 0006 Step 1: surface TextAttachmentRef for CSV (large CSVs
    # use the lazy-load path with file_store; char_count uses the
    # row*col approximation since the bytes aren't inlined).
    csv_ref = TextAttachmentRef(
        block_index=0,
        name=name,
        file_id=file_id,
        media_type="text/csv",
        char_count=len(data),  # raw byte count as proxy for inlined char count
    )

    return PreprocessResult(
        ok=True,
        parts=[block],
        file_id=file_id,
        name=name,
        media_type=media_type,
        kind=KIND_TEXT,
        warnings=warnings,
        attachment_ref=csv_ref,
    )


def _preprocess_text(
    name: str,
    data: bytes,
    media_type: str,
    *,
    file_store: SessionFileStore | None = None,
) -> PreprocessResult:
    """Inline a text/code file into the prompt as a `<file>` block.

    Text files do NOT go through SessionFileStore — their content is
    model-visible text and doesn't benefit from binary storage. The
    returned content part wraps the file in `<file name="..." type="...">`
    tags so non-vision models can still consume it alongside the user's
    prompt text.

    Exception: Large CSV files (>= 50 KB) are routed to `_preprocess_csv`
    for lazy loading via SessionFileStore and tool-based access.
    """
    # Large CSV files get lazy-loaded to avoid eating context window.
    if _is_csv_file(name, media_type) and len(data) >= _CSV_LAZY_THRESHOLD:
        return _preprocess_csv(
            name, data, media_type, file_store=file_store,
        )

    text = _decode_text(data)
    block = {
        "type": "text",
        "text": (
            f'<file name="{name}" type="{media_type}">\n'
            f"{text}\n"
            f"</file>"
        ),
    }
    # ADR 0006 Step 1: surface TextAttachmentRef. file_id is empty for
    # inlined text (the file content lives in the prompt, no store
    # round-trip needed). char_count from the decoded text — useful
    # for token-budget tracking. block_index=0; build_multimodal_content
    # re-bases for multi-file content.
    text_ref = TextAttachmentRef(
        block_index=0,
        name=name,
        file_id="",
        media_type=media_type,
        char_count=len(text),
    )
    return PreprocessResult(
        ok=True,
        parts=[block],
        name=name,
        media_type=media_type,
        kind=KIND_TEXT,
        attachment_ref=text_ref,
    )


def _preprocess_pdf(
    name: str,
    data: bytes,
    media_type: str,
    *,
    file_store: SessionFileStore | None,
) -> PreprocessResult:
    """Persist a PDF and emit a text reference with page metadata.

    PDFs are NOT inlined — instead the model sees a marker indicating
    the file is available via tool calls. Phase 2.8 adds ReadPdfTool
    and GetPdfPageImageTool which resolve the file_id back to bytes
    through `file_store.get(file_id)`.

    Without pypdf installed, page count is unknown; we still persist
    the file and emit a reference so the preprocessing pipeline stays
    functional on minimal installs.
    """
    warnings: list[str] = []

    file_id = ""
    if file_store is not None:
        try:
            meta = file_store.save(name, data, media_type=media_type)
            file_id = meta.file_id
            name = meta.name
        except OSError as exc:
            return PreprocessResult(
                ok=False,
                name=name,
                media_type=media_type,
                kind=KIND_PDF,
                error=f"file_store.save failed: {exc}",
            )
    else:
        warnings.append(
            "No SessionFileStore wired — PDF will be unreachable to tools"
        )

    page_count = _count_pdf_pages(data)
    if page_count is None:
        warnings.append(
            "PDF page count unknown (pypdf not installed or file malformed). "
            f"Install with: {install_extra_hint('data')}"
        )
        page_info = "unknown page count"
    else:
        page_info = f"{page_count} page{'s' if page_count != 1 else ''}"

    size_kb = len(data) / 1024
    # R5 (v1.17.6): first-class uploaded_file block; flattened to
    # legacy text marker by provider adapters at API time.
    block = make_uploaded_file_block(
        name=name,
        media_type="application/pdf",
        file_id=file_id,
        summary=(
            f"PDF attached: {name} ({page_info}, {size_kb:.1f} KB). "
            f"Use the read_pdf or get_pdf_page_image tools to access its content."
        ),
        extra={
            "pages": str(page_count if page_count is not None else 0),
            "size_kb": f"{size_kb:.1f}",
        },
    )

    # ADR 0006 Step 1: surface PdfAttachmentRef for v2 schema persistence.
    # block_index=0 (single block per PreprocessResult);
    # build_multimodal_content re-bases when assembling multi-file content.
    pdf_ref = PdfAttachmentRef(
        block_index=0,
        name=name,
        file_id=file_id,
        media_type="application/pdf",
        page_count=page_count,
    )

    return PreprocessResult(
        ok=True,
        parts=[block],
        file_id=file_id,
        name=name,
        media_type=media_type,
        kind=KIND_PDF,
        warnings=warnings,
        attachment_ref=pdf_ref,
    )


def _preprocess_office(
    name: str,
    data: bytes,
    media_type: str,
    *,
    file_store: SessionFileStore | None,
) -> PreprocessResult:
    """Persist an Office document and emit a text reference.

    Excel (.xlsx), PowerPoint (.pptx), and Word (.docx) documents are
    handled the same way as PDFs — persist to store, emit a reference
    the model can route to Phase 4 tools. Phase 2.2 does NOT extract
    content; it just stages the file so downstream tools can read it.
    """
    if file_store is None:
        return PreprocessResult(
            ok=False,
            name=name,
            media_type=media_type,
            kind=KIND_OFFICE,
            error=(
                "Office document attachments require a SessionFileStore "
                "(pass file_store=engine.file_store)"
            ),
        )

    try:
        meta = file_store.save(name, data, media_type=media_type)
    except OSError as exc:
        return PreprocessResult(
            ok=False,
            name=name,
            media_type=media_type,
            kind=KIND_OFFICE,
            error=f"file_store.save failed: {exc}",
        )

    size_kb = len(data) / 1024
    doc_type = _office_friendly_name(media_type, name)

    # Provide type-specific tool hints
    lower_name = name.lower()
    if lower_name.endswith((".docx", ".doc")) or "wordprocessing" in media_type:
        tool_hint = "Use the read_docx tool to access its text content."
    elif lower_name.endswith((".xlsx", ".xls")) or "spreadsheet" in media_type or "excel" in media_type:
        tool_hint = "Use list_excel_sheets and read_excel_sheet tools to access its content."
    elif lower_name.endswith((".pptx", ".ppt")) or "presentation" in media_type:
        if find_spec("pptx"):
            tool_hint = "Use list_pptx_slides, read_pptx_slide_text, or summarize_pptx_visual tools to access its content."
        else:  # ppxai-server's binary ships without python-pptx
            tool_hint = (
                "This ppxai has no tools that read PowerPoint files; "
                "ask the user for a PDF export if you need its content."
            )
    else:
        tool_hint = "Use the appropriate extraction tools to access its content."

    # R5 (v1.17.6): first-class uploaded_file block; flattened to
    # legacy text marker by provider adapters at API time.
    block = make_uploaded_file_block(
        name=meta.name,
        media_type=media_type,
        file_id=meta.file_id,
        summary=(
            f"{doc_type} attached: {meta.name} ({size_kb:.1f} KB). {tool_hint}"
        ),
        extra={"size_kb": f"{size_kb:.1f}"},
    )

    # ADR 0006 Step 1: surface OfficeAttachmentRef for v2 schema persistence.
    # sheet_count + slide_count are None today — file_preprocessing
    # doesn't extract them at attach time (read_excel_sheet /
    # list_pptx_slides tools surface them on-demand). v1.19.x or later
    # may extend the producer to populate these eagerly. block_index=0
    # — build_multimodal_content re-bases for multi-file content.
    office_ref = OfficeAttachmentRef(
        block_index=0,
        name=meta.name,
        file_id=meta.file_id,
        media_type=media_type,
        sheet_count=None,
        slide_count=None,
    )

    return PreprocessResult(
        ok=True,
        parts=[block],
        file_id=meta.file_id,
        name=meta.name,
        media_type=media_type,
        kind=KIND_OFFICE,
        attachment_ref=office_ref,
    )


def _office_friendly_name(media_type: str, name: str) -> str:
    """Human-readable document type for the reference block."""
    if "spreadsheet" in media_type or name.lower().endswith((".xlsx", ".xls")):
        return "Excel spreadsheet"
    if "presentation" in media_type or name.lower().endswith((".pptx", ".ppt")):
        return "PowerPoint presentation"
    if "wordprocessing" in media_type or name.lower().endswith((".docx", ".doc")):
        return "Word document"
    return "Office document"


# =============================================================================
# Public entry point
# =============================================================================


def preprocess_file(
    name: str,
    data: bytes,
    *,
    model: str = "",
    provider: str | None = None,
    media_type: str | None = None,
    file_store: SessionFileStore | None = None,
    vl_captioner: VLCaptioner | None = None,
    shell_image_route: bool = False,
) -> PreprocessResult:
    """Preprocess a file into OpenAI-format content parts.

    Single entry point for all file-upload flows. Callers (`/attach`,
    server chat route, bulk scripts) pass raw bytes + metadata and get
    back a `PreprocessResult` whose `parts` can be merged into a user
    message's content list.

    Args:
        name: Original filename. Only the basename is kept — directory
              components are stripped defensively.
        data: Raw file bytes.
        model: Target model ID (e.g., "gpt-5.2", "gemini-3-flash-preview").
               Used to decide whether to inline images as `image_url`
               or route through the VL sidecar. Empty string means
               "no routing decision" — images will always go through
               the placeholder fallback unless `vl_captioner` is
               provided.
        provider: Provider name for per-provider image size limits
                  ("openai", "gemini", "perplexity", ...). Optional;
                  omitted providers fall back to the conservative
                  10 MB default.
        media_type: Declared MIME type from the caller. Used as a
                    hint — magic-byte sniffing overrides it for
                    images. Falls back to `mimetypes.guess_type(name)`
                    when not provided.
        file_store: SessionFileStore instance for persisting binary
                    content. Pass `engine.file_store` from an
                    EngineClient, or None for tests / text-only
                    callers. When None, PDFs and Office docs cannot
                    be persisted (returns ok=False error); images
                    continue to work but without file_id references.
        vl_captioner: Optional callable `(name, media_type, data) -> str`
                      used to caption images for text-only models.
                      Phase 2.7 wires `engine.caption_image` here.
                      When None and the model is text-only, the image
                      routes to the shell-CLI path (if `shell_image_route`)
                      or fails loud (ok=False) — no silent placeholder.
        shell_image_route: True when the session has the shell tool
                      enabled, so a text-only model can still process an
                      image via a system CLI (ImageMagick / tesseract)
                      reading the persisted file from disk. Callers
                      compute this from `engine.tools_enabled` + whether
                      the shell tool is registered. v1.19.0 (debt Item 24).

    Returns:
        PreprocessResult with ok=True + populated parts on success,
        or ok=False + error on validation/persistence failure.
    """
    name = _sanitize_name(name)
    canonical_mt, kind = _classify_file(name, data, media_type)

    # CSV special-case: on Windows `mimetypes.guess_type("x.csv")` returns
    # `application/vnd.ms-excel` (Excel is the default registered app),
    # which classifies as KIND_OFFICE and routes to the binary-office
    # path requiring a SessionFileStore. CSV is a text format with its
    # own lazy-loading path (`_preprocess_text` → `_preprocess_csv` for
    # files >= _CSV_LAZY_THRESHOLD), so force-route it there regardless
    # of platform classification.
    if _is_csv_file(name, canonical_mt):
        return _preprocess_text(name, data, "text/csv", file_store=file_store)

    if kind == KIND_IMAGE:
        return _preprocess_image(
            name,
            data,
            canonical_mt,
            model=model,
            provider=provider,
            file_store=file_store,
            vl_captioner=vl_captioner,
            shell_image_route=shell_image_route,
        )

    if kind == KIND_TEXT:
        return _preprocess_text(name, data, canonical_mt, file_store=file_store)

    if kind == KIND_PDF:
        return _preprocess_pdf(
            name,
            data,
            canonical_mt,
            file_store=file_store,
        )

    if kind == KIND_OFFICE:
        return _preprocess_office(
            name,
            data,
            canonical_mt,
            file_store=file_store,
        )

    # KIND_OTHER — unsupported / unknown format.
    return PreprocessResult(
        ok=False,
        name=name,
        media_type=canonical_mt,
        kind=KIND_OTHER,
        error=(
            f"Unsupported file type: {canonical_mt}. "
            f"Accepted: images (PNG/JPEG/WEBP/GIF), text/code, PDF, "
            f"Excel/PowerPoint/Word documents."
        ),
    )


__all__ = [
    "PreprocessResult",
    "VLCaptioner",
    "preprocess_file",
]
