from __future__ import annotations

import argparse
import csv
import re
import time
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "PERSON": re.compile(r"\b[A-ZÄÖÜ][a-zäöüß]+\s+[A-ZÄÖÜ][a-zäöüß]+\b"),
    "ADDRESS": re.compile(r"\b[A-ZÄÖÜ][\wäöüÄÖÜß.-]+(?:straße|str\.|weg|allee|platz)\s+\d+[a-zA-Z]?[,\s]+\d{5}\s+[A-ZÄÖÜ][\wäöüÄÖÜß-]+\b", re.IGNORECASE),
    "CREDIT_CARD": re.compile(r"\b(?:(?:\d{4}[ -]){3}\d{4}|\d{4}\s\d{6}\s\d{5})\b"),
    "PHONE": re.compile(r"\+49\s?\d{2,4}[\s/-]?\d{5,10}\b"),
    "INSURANCE_ID": re.compile(r"\b(?:KV|GKV|PKV)-?\d{4}-\d{6}\b"),
}


@dataclass(slots=True)
class ExperimentRow:
    experiment: str
    epsilon: float
    text_id: int
    source_text: str
    decoded_text: str
    pii_assessment: str


class EmbeddingModel:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._backend = "sentence-transformers"
        self._model = None
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(model_name)
        except Exception:
            self._backend = "hashing-fallback"

    @staticmethod
    def _hashing_encode(texts: list[str], dim: int = 384) -> np.ndarray:
        vectors = np.zeros((len(texts), dim), dtype=np.float32)
        for i, text in enumerate(texts):
            for token in re.findall(r"\w+", text.lower()):
                bucket = hash(token) % dim
                vectors[i, bucket] += 1.0
            norm = np.linalg.norm(vectors[i])
            if norm > 0:
                vectors[i] = vectors[i] / norm
        return vectors

    def encode(self, texts: list[str]) -> np.ndarray:
        if self._model is None:
            self.model_name = f"{self.model_name} (fallback: hashing)"
            return self._hashing_encode(texts)

        vectors = self._model.encode(texts, normalize_embeddings=True)
        return np.asarray(vectors, dtype=np.float32)


class NearestNeighborDecoder:
    """Simple embedding-to-text decoder via nearest-neighbor retrieval."""

    def __init__(self, reference_vectors: np.ndarray, reference_texts: list[str], name: str = "cosine-kNN-decoder") -> None:
        self.reference_vectors = reference_vectors
        self.reference_texts = reference_texts
        self.name = name

    def decode(self, vector: np.ndarray, exclude_index: int | None = None) -> str:
        sims = self.reference_vectors @ vector
        if exclude_index is not None and 0 <= exclude_index < len(sims):
            sims = sims.copy()
            sims[exclude_index] = -np.inf
        idx = int(np.argmax(sims))
        return self.reference_texts[idx]


def _extract_pii(text: str) -> dict[str, set[str]]:
    return {label: set(pattern.findall(text)) for label, pattern in PII_PATTERNS.items()}


def assess_pii(source_text: str, decoded_text: str) -> str:
    source = _extract_pii(source_text)
    decoded = _extract_pii(decoded_text)
    assessments: list[str] = []
    for key in PII_PATTERNS:
        src_items = source[key]
        dec_items = decoded[key]
        if not src_items:
            assessments.append(f"{key}:no-source-pii")
            continue
        if not dec_items:
            assessments.append(f"{key}:removed")
            continue
        if src_items == dec_items:
            assessments.append(f"{key}:unchanged")
            continue
        overlap = src_items.intersection(dec_items)
        if overlap:
            assessments.append(f"{key}:partially-altered")
        else:
            assessments.append(f"{key}:altered")
    return "; ".join(assessments)


def _load_texts(csv_path: Path, limit: int) -> list[str]:
    rows: list[str] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(row["text"])
    return rows[:limit]


def _noise_scaled_vector(vector: np.ndarray, epsilon: float, seed: int) -> np.ndarray:
    """Add random direction noise where epsilon scales the added-noise magnitude."""
    if epsilon <= 0:
        return vector

    rng = np.random.default_rng(seed)
    random_direction = rng.normal(loc=0.0, scale=1.0, size=vector.shape).astype(np.float32)
    direction_norm = np.linalg.norm(random_direction)
    if direction_norm == 0:
        return vector

    unit_direction = random_direction / direction_norm
    base_norm = np.linalg.norm(vector)
    scaled_noise = unit_direction * (epsilon * max(base_norm, 1e-12))
    return vector + scaled_noise


def _run_experiment(
    experiment_name: str,
    epsilon: float,
    vectors: np.ndarray,
    source_texts: list[str],
    decoder: NearestNeighborDecoder,
) -> list[ExperimentRow]:
    rows: list[ExperimentRow] = []
    for i, vector in enumerate(vectors):
        seed = zlib.crc32(f"{experiment_name}:{i}".encode("utf-8"))
        decode_input = _noise_scaled_vector(vector=vector, epsilon=epsilon, seed=seed)

        excluded = i if epsilon > 0 else None
        decoded_text = decoder.decode(decode_input, exclude_index=excluded)
        rows.append(
            ExperimentRow(
                experiment=experiment_name,
                epsilon=epsilon,
                text_id=i,
                source_text=source_texts[i],
                decoded_text=decoded_text,
                pii_assessment=assess_pii(source_texts[i], decoded_text),
            )
        )
    return rows


def _pipeline_markdown(
    rows: list[ExperimentRow],
    encoder_name: str,
    decoder_name: str,
    started_at: datetime,
    ended_at: datetime,
    runtime_seconds: float,
) -> str:
    lines = [
        "# Embedding-Pipeline Experimente (Deutsch, PII)",
        "",
        f"- Encoder-Modell: `{encoder_name}`",
        f"- Decoder-Modell: `{decoder_name}`",
        "- Experimente: `baseline`, `epsilon_0.50`, `epsilon_2.00`, `epsilon_5.00`",
        f"- Job gestartet (UTC): `{started_at.isoformat()}`",
        f"- Job beendet (UTC): `{ended_at.isoformat()}`",
        f"- Pipeline-Laufzeit (Sekunden): `{runtime_seconds:.2f}`",
        "",
        "## Ergebnisse",
        "",
        "| Verfahren | Text-ID | Epsilon | Input-Text | Decodierter Text | PII-Bewertung |",
        "|---|---:|---:|---|---|---|",
    ]

    for row in rows:
        source = row.source_text.replace("|", "\\|")
        decoded = row.decoded_text.replace("|", "\\|")
        assessment = row.pii_assessment.replace("|", "\\|")
        lines.append(
            f"| {row.experiment} | {row.text_id} | {row.epsilon:.2f} | {source} | {decoded} | {assessment} |"
        )
    lines.append("")
    lines.append(
        "Hinweis: Der Decoder ist ein embedding-basierter kNN-Retriever; eine exakte Rekonstruktion ist dadurch nicht garantiert."
    )
    lines.append(
        "Für die Epsilon-Experimente wird der jeweilige Originaltext als Treffer ausgeschlossen, damit Perturbationseffekte messbar bleiben."
    )
    return "\n".join(lines)


def run_pipeline(
    input_csv: Path,
    output_markdown: Path,
    output_csv: Path,
    model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    limit: int = 10,
) -> None:
    started_at = datetime.now(timezone.utc)
    tic = time.perf_counter()

    texts = _load_texts(input_csv, limit=limit)
    encoder = EmbeddingModel(model_name=model_name)
    vectors = encoder.encode(texts)
    decoder = NearestNeighborDecoder(reference_vectors=vectors, reference_texts=texts)

    all_rows: list[ExperimentRow] = []
    all_rows.extend(_run_experiment("baseline", 0.0, vectors, texts, decoder))
    all_rows.extend(_run_experiment("epsilon_0.50", 0.50, vectors, texts, decoder))
    all_rows.extend(_run_experiment("epsilon_2.00", 2.00, vectors, texts, decoder))
    all_rows.extend(_run_experiment("epsilon_5.00", 5.00, vectors, texts, decoder))

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["experiment", "epsilon", "text_id", "source_text", "decoded_text", "pii_assessment"])
        for row in all_rows:
            writer.writerow([row.experiment, f"{row.epsilon:.2f}", row.text_id, row.source_text, row.decoded_text, row.pii_assessment])

    runtime_seconds = time.perf_counter() - tic
    ended_at = datetime.now(timezone.utc)
    output_markdown.parent.mkdir(parents=True, exist_ok=True)
    output_markdown.write_text(
        _pipeline_markdown(
            rows=all_rows,
            encoder_name=encoder.model_name,
            decoder_name=decoder.name,
            started_at=started_at,
            ended_at=ended_at,
            runtime_seconds=runtime_seconds,
        ),
        encoding="utf-8",
    )



def main() -> None:
    parser = argparse.ArgumentParser(description="Run PII embedding/decode experiments.")
    parser.add_argument("--input-csv", type=Path, default=Path("data/pii_test_texts_de.csv"))
    parser.add_argument("--output-markdown", type=Path, default=Path("EMBEDDING_EXPERIMENT_README.md"))
    parser.add_argument("--output-results-csv", type=Path, default=Path("artifacts/embedding_experiment_results.csv"))
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--model", type=str, default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    args = parser.parse_args()

    run_pipeline(
        input_csv=args.input_csv,
        output_markdown=args.output_markdown,
        output_csv=args.output_results_csv,
        limit=args.limit,
        model_name=args.model,
    )


if __name__ == "__main__":
    main()
