import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).parent.parent
cave_utils = root / "cave_utils" / "__init__.py"

VERSION = "3.7.1"
OLD_DOC_VERSIONS = [
    "3.7.0",
    "3.6.0",
    "3.5.7",
    "3.4.4",
    "3.3.0",
    "3.2.0",
    "3.1.0",
    "3.0.0",
    "2.3.0",
    "2.2.1",
    "2.1.2",
    "2.0.5",
    "1.6.1",
]

logo_url = "https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/e/2085/files/2022/12/MIT-CTL-CAVE-logo@4x-e1702410588429-768x136.png"
logo_link = "https://github.com/MIT-CAVE/cave_app"


def update_versions_manifest():
    """Write all available documentation versions to docs/versions.json and docs/versions.js."""
    versions = [VERSION] + OLD_DOC_VERSIONS
    versions_json = root / "docs" / "versions.json"
    versions_json.write_text(json.dumps(versions, indent=2) + "\n")

    versions_js = root / "docs" / "versions.js"
    versions_js.write_text(
        f"window.DOC_VERSIONS = {json.dumps(versions, indent=2)};\n"
    )


def generate_docs(version):
    out_dir = str(root / "docs" / version)
    template_dir = str(root / "doc_template")

    if version != "./" and version != VERSION:
        # One-time rebuild of older versions from dist/ tarballs
        tarball = str(root / "dist" / f"cave_utils-{version}.tar.gz")
        subprocess.run(
            [
                "uv",
                "run",
                "--isolated",
                "--with",
                tarball,
                "--with",
                "pdoc",
                "pdoc",
                "-o",
                out_dir,
                "-t",
                template_dir,
                "cave_utils",
                "--logo",
                logo_url,
                "--logo-link",
                logo_link,
            ],
            check=True,
            cwd=str(root),
        )
    else:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pdoc",
                "-o",
                out_dir,
                "-t",
                template_dir,
                "cave_utils",
                "--logo",
                logo_url,
                "--logo-link",
                logo_link,
            ],
            check=True,
        )


# Build __init__.py from README
readme = (root / "README.md").read_text()

imports = """
from .log import LogObject, LogHelper
from .socket import Socket
from .api_utils.validator import Validator
from .arguments import Arguments
from .geo_utils import GeoUtils
from .custom_coordinates import CustomCoordinateSystem
"""

cave_utils.write_text(f'"""\n{readme}\n"""\n{imports}\n')

# Update the versions manifest loaded dynamically by client-side JS
update_versions_manifest()

# Generate current docs
generate_docs("./")
generate_docs(VERSION)

# Rebuild old versions if '--rebuild-old' is passed
if "--rebuild-old" in sys.argv:
    for version in OLD_DOC_VERSIONS:
        print(f"Rebuilding docs for version {version}...")
        generate_docs(version)
