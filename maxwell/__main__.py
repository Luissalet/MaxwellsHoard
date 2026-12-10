"""Start the workbench with its saved-study pages."""

import argparse

import uvicorn

from .app import app


def main():
    parser = argparse.ArgumentParser(description="Maxwell's Hoard")
    parser.add_argument("--port", type=int, default=5243)
    args = parser.parse_args()
    uvicorn.run(app, host="localhost", port=args.port)


if __name__ == "__main__":
    main()
