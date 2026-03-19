from __future__ import annotations

import argparse
import logging

from .pipeline import analyze_classes, build_canonical_dataset, build_taxonomy, crawl_details, crawl_listings, run_stage1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Stage 1 board-game pipeline')
    parser.add_argument('--log-level', default='INFO')
    subparsers = parser.add_subparsers(dest='command', required=True)

    crawl_listings_parser = subparsers.add_parser('crawl-listings')
    crawl_listings_parser.add_argument('--site', default='all', choices=['all', 'planeta', 'desktopgames', 'gameland'])

    crawl_details_parser = subparsers.add_parser('crawl-details')
    crawl_details_parser.add_argument('--site', default='all', choices=['all', 'planeta', 'desktopgames', 'gameland'])

    subparsers.add_parser('build-taxonomy')
    subparsers.add_parser('build-canonical')
    subparsers.add_parser('analyze-classes')
    subparsers.add_parser('run-stage1')
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format='%(levelname)s %(message)s')
    if args.command == 'crawl-listings':
        crawl_listings(site=args.site)
    elif args.command == 'crawl-details':
        crawl_details(site=args.site)
    elif args.command == 'build-taxonomy':
        build_taxonomy()
    elif args.command == 'build-canonical':
        build_canonical_dataset()
    elif args.command == 'analyze-classes':
        analyze_classes()
    elif args.command == 'run-stage1':
        run_stage1()


if __name__ == '__main__':
    main()
