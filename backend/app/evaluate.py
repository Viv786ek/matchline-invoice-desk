"""Run the bundled evaluation against a fresh, temporary workspace."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from .main import create_app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        url = "sqlite:///" + (Path(directory) / "evaluation.db").as_posix()
        with TestClient(create_app(url)) as client:
            report = client.post("/api/evaluations/run").json()
    content = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content + "\n", encoding="utf-8")
    else:
        print(content)


if __name__ == "__main__":
    main()
