"""Command-line entry point, used locally and by the Airflow DAG.

    python -m customer_intelligence ingest --source sample
    python -m customer_intelligence clean --engine spark
    python -m customer_intelligence load
    python -m customer_intelligence all --source sample --engine pandas
"""

from __future__ import annotations

import argparse
import logging
import sys

from . import ingest

ENGINES = ("pandas", "spark")


def _clean(engine: str) -> None:
    if engine == "spark":
        from . import spark_clean

        spark_clean.run()
    else:
        from . import clean

        clean.run()


def _load(engine: str | None) -> None:
    from . import load

    load.run(engine=engine)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="customer_intelligence", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="read the source into data/raw/*.parquet")
    p_ingest.add_argument("--source", choices=ingest.SOURCES, default="auto")

    p_clean = sub.add_parser("clean", help="clean data/raw into data/processed")
    p_clean.add_argument("--engine", choices=ENGINES, default="pandas")

    p_load = sub.add_parser("load", help="load data/processed into Postgres")
    p_load.add_argument("--engine", choices=ENGINES, default=None,
                        help="recorded in raw.load_audit only")

    p_all = sub.add_parser("all", help="ingest, clean and load in sequence")
    p_all.add_argument("--source", choices=ingest.SOURCES, default="auto")
    p_all.add_argument("--engine", choices=ENGINES, default="pandas")
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    args = build_parser().parse_args(argv)

    if args.command in ("ingest", "all"):
        ingest.run(source=args.source)
    if args.command in ("clean", "all"):
        _clean(args.engine)
    if args.command in ("load", "all"):
        _load(args.engine)
    return 0


if __name__ == "__main__":
    sys.exit(main())
