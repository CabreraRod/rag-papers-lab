"""Shrink the two models so a browser can run them. The README has the command.

Most of each multilingual model is a table with one row per word piece of 100 languages. This keeps
the pieces the papers and questions use plus the most common Latin-script ones, which cover Spanish
and English, and stores the weights as 8-bit integers. A rare word still works: it is split into
smaller pieces. Weights of the kept pieces are not retrained or changed before rounding.
"""

import argparse
import json
import re
import tempfile
from pathlib import Path

import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from tokenizers import Tokenizer
from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

from rag.embeddings import EMBEDDING_MODEL, EMBEDDING_REVISION
from rag.rerank import RERANKING_MODEL, RERANKING_REVISION

SPECIAL = 4  # <s>, <pad>, </s> and <unk> keep ids 0 to 3
LATIN = re.compile(r"▁?[\x21-\x7e¡-ÿ–—‘’“”…€]*")


def pieces_to_keep(vocabulary: list[list], used: set[int], size: int) -> list[int]:
    """Special ids first, then every used piece, then the likeliest Latin ones up to `size`."""
    keep = set(range(SPECIAL)) | used
    latin = [i for i, (piece, _) in enumerate(vocabulary) if LATIN.fullmatch(piece)]
    for i in sorted(latin, key=lambda i: -vocabulary[i][1]):
        if len(keep) >= size:
            break
        keep.add(i)
    return sorted(keep)


def shrink_tokenizer(state: dict, keep: list[int]) -> dict:
    vocabulary = state["model"]["vocab"]
    small = {**state, "truncation": None, "padding": None}
    small["model"] = {**state["model"], "vocab": [vocabulary[i] for i in keep]}
    small["added_tokens"] = [token for token in state["added_tokens"] if token["id"] < SPECIAL]
    return small


class Encoder(torch.nn.Module):
    """Mean pooling and normalization happen inside, so the browser gets one vector."""

    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask):
        states = self.model(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        mask = attention_mask.unsqueeze(-1).to(states.dtype)
        return torch.nn.functional.normalize((states * mask).sum(1) / mask.sum(1), dim=1)


class Scorer(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask):
        return self.model(input_ids=input_ids, attention_mask=attention_mask).logits[:, 0]


def export(module: torch.nn.Module, keep: list[int], path: Path) -> None:
    table = module.model.get_input_embeddings()
    small = torch.nn.Embedding(len(keep), table.embedding_dim, padding_idx=table.padding_idx)
    small.weight.data = table.weight.data[keep].clone()
    module.model.set_input_embeddings(small)
    ids = torch.tensor([[0, 5, 6, 2], [0, 7, 2, 1]])
    with tempfile.TemporaryDirectory() as folder:
        full = Path(folder) / "full.onnx"
        torch.onnx.export(
            module.eval(),
            (ids, (ids != 1).long()),
            str(full),
            input_names=["input_ids", "attention_mask"],
            output_names=["output"],
            dynamic_axes={name: {0: "batch", 1: "length"} for name in ("input_ids", "attention_mask")},
            opset_version=17,
            dynamo=False,
        )
        quantize_dynamic(str(full), str(path), weight_type=QuantType.QInt8, per_channel=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("site/models"))
    parser.add_argument("--data", type=Path, default=Path("site/data"), help="written by rag export-site")
    parser.add_argument("--size", type=int, default=40_000)
    args = parser.parse_args()

    corpus = json.loads((args.data / "corpus.json").read_text(encoding="utf-8"))
    evaluation = json.loads((args.data / "evaluation.json").read_text(encoding="utf-8"))
    texts = [text for *_, text in corpus["passages"]]
    for question in evaluation["questions"]:
        texts += question["text"].values()

    embedder_tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL, revision=EMBEDDING_REVISION)
    reranker_tokenizer = AutoTokenizer.from_pretrained(RERANKING_MODEL, revision=RERANKING_REVISION)
    state = json.loads(embedder_tokenizer.backend_tokenizer.to_str())
    other = json.loads(reranker_tokenizer.backend_tokenizer.to_str())
    if state["model"]["vocab"] != other["model"]["vocab"]:
        raise SystemExit("the two models no longer share a vocabulary")

    tokenizer = Tokenizer.from_str(json.dumps(state))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    prefixed = [prefix + text for text in texts for prefix in ("", "query: ", "passage: ")]
    used = {i for encoding in tokenizer.encode_batch(prefixed) for i in encoding.ids}
    keep = pieces_to_keep(state["model"]["vocab"], used, args.size)

    args.out.mkdir(parents=True, exist_ok=True)
    small = json.dumps(shrink_tokenizer(state, keep), ensure_ascii=False, separators=(",", ":"))
    Tokenizer.from_str(small)  # refuses a broken file
    (args.out / "tokenizer.json").write_text(small, encoding="utf-8", newline="\n")
    embedder = AutoModel.from_pretrained(
        EMBEDDING_MODEL, revision=EMBEDDING_REVISION, attn_implementation="eager", dtype=torch.float32
    )
    export(Encoder(embedder), keep, args.out / "embedder.onnx")
    reranker = AutoModelForSequenceClassification.from_pretrained(
        RERANKING_MODEL, revision=RERANKING_REVISION, attn_implementation="eager", dtype=torch.float32
    )
    export(Scorer(reranker), keep, args.out / "reranker.onnx")
    print(f"kept {len(keep)} of {len(state['model']['vocab'])} word pieces ({len(used)} used here)")
    for path in sorted(args.out.iterdir()):
        print(f"{path.name}  {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
