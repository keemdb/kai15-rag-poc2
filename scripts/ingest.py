"""Index data/raw/*.pdf. Usage: python -m scripts.ingest [--dry-run] [file name part ...]"""
import sys

from rag.config import ROOT
from rag.ingest import index_file, read_pdf
from rag.services import create_services


def main(args):
    dry_run = "--dry-run" in args
    wanted = [a for a in args if not a.startswith("--")]
    files = [f for f in sorted((ROOT / "data" / "raw").glob("*.pdf")) if not wanted or any(w in f.name for w in wanted)]
    if not files:
        sys.exit("data/raw 에 해당하는 PDF가 없습니다.")
    if not dry_run:
        _, store, llm, _ = create_services()
    for file in files:
        if dry_run:
            chunks, skipped = read_pdf(file.read_bytes())
            print(f"{file.name}: {len(chunks)} chunks, {sum(len(c) for _, c in chunks):,} chars, skipped {skipped}")
        else:
            count, skipped = index_file(file.name, file.read_bytes(), store, llm.embed)
            print(f"{file.name}: {f'{count} chunks' if count else 'already indexed or empty'}, skipped {skipped}")


if __name__ == "__main__":
    main(sys.argv[1:])
