import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from hazard_worker.inference import PROMPT_SHA256


parser = argparse.ArgumentParser()
parser.add_argument('--candidate', required=True)
parser.add_argument('--config', type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[3]
runtime = root / 'apps/ai-worker/.runtime'
result = runtime / f'development-functional-v3-{args.candidate}.jsonl'
assert not result.exists()
snapshot = runtime / f'development-{args.candidate}-source'
snapshot.mkdir(exist_ok=False)
hashes = {}
for path in sorted((root / 'apps/ai-worker/hazard_worker').glob('*.py')):
    content = path.read_bytes()
    (snapshot / path.name).write_bytes(content)
    hashes[path.name] = hashlib.sha256(content).hexdigest()
registration = {
    'registered_at_utc': datetime.now(timezone.utc).isoformat(),
    'candidate': args.candidate,
    'configuration': json.loads(args.config.read_text(encoding='utf-8')),
    'prompt_sha256': PROMPT_SHA256,
    'source_sha256': hashes,
    'selection_sha256': hashlib.sha256((runtime / 'development-selection-v3.json').read_bytes()).hexdigest(),
    'results_file': result.relative_to(root).as_posix(),
    'hypothesis': 'Extractive factor statements preserve attribution better than paraphrases; classification uncertainty remains legitimate.',
}
with (snapshot / 'registration.json').open('x', encoding='utf-8') as stream:
    json.dump(registration, stream, ensure_ascii=False, indent=2)
print(json.dumps(registration, ensure_ascii=False, indent=2))
