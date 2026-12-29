"""Tulis artifak calon KB setempat tanpa laluan penerbitan."""
import hashlib
import json
import os
from datetime import datetime, timezone


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _source_metadata(records):
    fields = (
        "source", "source_url", "source_type", "data_year_month",
        "source_published_on", "retrieved_on",
    )
    found = {}
    for record in records:
        metadata = {field: record.get(field) for field in fields if record.get(field) is not None}
        if metadata:
            found[json.dumps(metadata, sort_keys=True, ensure_ascii=False)] = metadata
    return [found[key] for key in sorted(found)]


def stage_candidate(destination, input_path, input_bytes, result):
    """Simpan calon yang kekal tidak diluluskan; direktori sedia ada tidak ditulis semula."""
    input_hash = _sha256(input_bytes)
    candidate_chunks = []
    for chunk in result["chunks"]:
        candidate_chunk = dict(chunk)
        candidate_chunk["candidate_status"] = "unapproved"
        candidate_chunks.append(candidate_chunk)
    chunks = b"".join(
        (json.dumps(chunk, ensure_ascii=False) + "\n").encode("utf-8")
        for chunk in candidate_chunks
    )
    report = _json_bytes({
        "candidate_status": "unapproved",
        "summary": result["summary"],
        "errors": result["errors"],
        "warnings": result["warnings"],
    })
    target = os.path.abspath(destination)
    manifest_path = os.path.join(target, "candidate.json")

    if os.path.exists(target):
        try:
            with open(manifest_path, encoding="utf-8") as file:
                existing = json.load(file)
            with open(os.path.join(target, "candidate-chunks.jsonl"), "rb") as file:
                existing_chunks = file.read()
            with open(os.path.join(target, "candidate-report.json"), "rb") as file:
                existing_report = file.read()
        except (OSError, ValueError) as exc:
            raise FileExistsError(
                f"Direktori calon sudah wujud dan bukan artifak yang boleh disambung: {target}"
            ) from exc
        unchanged_unapproved = (
            existing.get("input_sha256") == input_hash
            and existing.get("status") == "unapproved"
            and existing.get("review", {}).get("independent_reviewer", {}).get("approved") is False
            and existing.get("review", {}).get("faz_approval", {}).get("approved") is False
            and existing.get("artifact_sha256") == {
                "candidate-chunks.jsonl": _sha256(existing_chunks),
                "candidate-report.json": _sha256(existing_report),
            }
            and existing_chunks == chunks
            and existing_report == report
        )
        if unchanged_unapproved:
            return existing, True
        raise FileExistsError(
            f"Direktori calon sudah wujud; tiada artifak ditulis ganti: {target}"
        )

    parent = os.path.dirname(target)
    os.makedirs(parent, exist_ok=True)
    os.mkdir(target)
    generated_at = datetime.now(timezone.utc).isoformat()
    manifest = {
        "status": "unapproved",
        "input_path": os.path.abspath(input_path),
        "input_sha256": input_hash,
        "generated_at": generated_at,
        "source_metadata": _source_metadata(result["records"]),
        "validation": {
            "passed": not result["errors"],
            "errors": len(result["errors"]),
            "warnings": len(result["warnings"]),
        },
        "review": {
            "independent_reviewer": {
                "approved": False,
                "reviewer": None,
                "reviewed_at": None,
                "sources_reopened": False,
            },
            "faz_approval": {
                "approved": False,
                "approved_by": None,
                "approved_at": None,
            },
        },
        "artifact_sha256": {
            "candidate-chunks.jsonl": _sha256(chunks),
            "candidate-report.json": _sha256(report),
        },
    }
    with open(os.path.join(target, "candidate-chunks.jsonl"), "wb") as file:
        file.write(chunks)
    with open(os.path.join(target, "candidate-report.json"), "wb") as file:
        file.write(report)
    with open(manifest_path, "wb") as file:
        file.write(_json_bytes(manifest))
    return manifest, False
