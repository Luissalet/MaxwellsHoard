"""Start the workbench with its saved-study pages."""

import argparse

import uvicorn

from .app import app
from .saved_studies_ui import install_saved_studies


def main():
    parser = argparse.ArgumentParser(description="Maxwell's Hoard")
    parser.add_argument("--port", type=int, default=5243)
    args = parser.parse_args()
    install_saved_studies(app)
    uvicorn.run(app, host="localhost", port=args.port)


if __name__ == "__main__":
    main()
