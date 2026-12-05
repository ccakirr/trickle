import json
from pathlib import Path


def generate_dataset(path: Path, size: int) -> dict[str, int]:
    accepted = 0
    rejected = 0

    with path.open("w", encoding="utf-8") as f:
        for i in range(size):
            category = i % 20

            if category == 0:
                f.write("invalid json\n")
                rejected += 1

            elif category == 1:
                f.write("\n")
                rejected += 1

            elif category == 2:
                f.write(json.dumps({
                    "id": i,
                    "text": 123
                }) + "\n")
                rejected += 1

            elif category == 3:
                f.write("[1, 2, 3]\n")
                rejected += 1

            else:
                f.write(json.dumps({
                    "id": i,
                    "text": "Synthetic benchmark record."
                }) + "\n")
                accepted += 1

    return {
        "total": size,
        "accepted": accepted,
        "rejected": rejected
    }
