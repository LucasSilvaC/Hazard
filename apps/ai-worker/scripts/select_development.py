import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from hazard_worker.corpus import load_benchmark


root = Path(__file__).resolve().parents[3]
runtime = root / "apps/ai-worker/.runtime"
corpus = load_benchmark(root / "evaluation/datasets/asrs-maintenance-v1.json")
selected = corpus.development[:6]
longest = max(corpus.development, key=lambda document: len(document.narrative))
if longest not in selected:
    selected.append(longest)
manifest = {"selection": "First six development ACNs in textual order plus longest development narrative; no labels used",
            "manifest_sha256": corpus.metadata["manifest_sha256"],
            "examples": [{key: entry for key, entry in asdict(document).items() if key != "narrative"}
                         | {"characters": len(document.narrative)} for document in selected]}
for name, content in (("development-selection-v3.json", manifest),
                      ("development-inputs-v3.json", [asdict(document) for document in selected])):
    with (runtime / name).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(content, ensure_ascii=False, indent=2) + "\n")
snapshot = runtime / "pre-functional-v3-source"
snapshot.mkdir(exist_ok=False)
hashes = {}
for path in sorted((root / "apps/ai-worker/hazard_worker").glob("*.py")):
    encoded = path.read_bytes()
    (snapshot / path.name).write_bytes(encoded)
    hashes[path.name] = hashlib.sha256(encoded).hexdigest()
(snapshot / "sha256.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, indent=2))
