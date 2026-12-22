import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
from zipfile import ZipFile

REPOSITORY = "https://github.com/ogfrench/fpe-agentic-workflow"
NOTICE = "skills/humanizer/LICENSE"


def checksums(data):
    return [
        {"algorithm": "SHA1", "checksumValue": hashlib.sha1(data).hexdigest()},
        {"algorithm": "SHA256", "checksumValue": hashlib.sha256(data).hexdigest()},
    ]


def verification_code(files):
    hashes = sorted(file["checksums"][0]["checksumValue"] for file in files)
    return {"packageVerificationCodeValue": hashlib.sha1("".join(hashes).encode()).hexdigest()}


def build_sbom(archive):
    archive = Path(archive)
    identity = re.fullmatch(r"agentic-workflow-(claude|chatgpt)-v(20[0-9]{2}\.[0-9]+\.[0-9]+)\.zip", archive.name)
    if identity is None:
        raise ValueError("Unexpected plugin archive name")
    host, version = identity.groups()
    archive_checksums = checksums(archive.read_bytes())
    anchor = archive_checksums[1]["checksumValue"]
    files = []
    with ZipFile(archive) as package:
        entries = sorted(package.infolist(), key=lambda entry: entry.filename)
        seen = set()
        for entry in entries:
            name = entry.filename
            if (name in seen or name != PurePosixPath(name).as_posix() or name.startswith("/")
                    or ".." in PurePosixPath(name).parts or "\\" in name or entry.is_dir()
                    or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)):
                raise ValueError(f"Invalid or duplicate archive file: {name}")
            seen.add(name)
            data = package.read(entry)
            files.append({
                "SPDXID": f"SPDXRef-File-{len(files) + 1}",
                "fileName": "./" + name,
                "checksums": checksums(data),
                "licenseConcluded": "NOASSERTION",
                "licenseInfoInFiles": ["NOASSERTION"],
                "copyrightText": "NOASSERTION",
            })
        manifest_path = ".claude-plugin/plugin.json" if host == "claude" else "plugin.json"
        manifest = json.loads(package.read(manifest_path))
        if manifest.get("name") != "agentic-workflow" or manifest.get("version") != version:
            raise ValueError("Archive identity differs from manifest")
        if not package.read(NOTICE).startswith(b"MIT License\n"):
            raise ValueError("Humanizer notice missing or changed; review its declared license")
        provenance = package.read("skills/humanizer/README.md").decode("utf-8")
        tag = re.search(r"(?m)^\| Upstream tag \| `v([^`]+)` \|$", provenance)
        commit = re.search(r"(?m)^\| Upstream commit \| `([0-9a-f]{40})` \|$", provenance)
        if tag is None or commit is None:
            raise ValueError("Humanizer upstream provenance missing")
    humanizer = [file for file in files if file["fileName"].startswith("./skills/humanizer/")]
    packages = [
        {
            "SPDXID": "SPDXRef-Plugin",
            "name": f"agentic-workflow-{host}",
            "versionInfo": version,
            "packageFileName": archive.name,
            "downloadLocation": f"{REPOSITORY}/releases/download/v{version}/{archive.name}",
            "filesAnalyzed": True,
            "checksums": archive_checksums,
            "packageVerificationCode": verification_code(files),
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "licenseInfoFromFiles": ["NOASSERTION"],
            "copyrightText": "NOASSERTION",
        },
        {
            "SPDXID": "SPDXRef-Humanizer",
            "name": "humanizer",
            "versionInfo": tag.group(1),
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": True,
            "packageVerificationCode": verification_code(humanizer),
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "MIT",
            "licenseInfoFromFiles": ["NOASSERTION"],
            "copyrightText": "NOASSERTION",
            "comment": f"Adapted from recorded upstream commit {commit.group(1)}; declared MIT notice is preserved. See the bundled provenance for local changes and unresolved license questions.",
        },
    ]
    relationships = [
        {"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES", "relatedSpdxElement": "SPDXRef-Plugin"},
        {"spdxElementId": "SPDXRef-Plugin", "relationshipType": "CONTAINS", "relatedSpdxElement": "SPDXRef-Humanizer"},
    ]
    for component, members in (("SPDXRef-Plugin", files), ("SPDXRef-Humanizer", humanizer)):
        relationships.extend({"spdxElementId": component, "relationshipType": "CONTAINS", "relatedSpdxElement": file["SPDXID"]} for file in members)
    created = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": archive.name,
        "documentNamespace": f"{REPOSITORY}/spdx/{anchor}/{created}",
        "creationInfo": {"created": created, "creators": ["Tool: agentic-workflow-release"]},
        "comment": "Inventory of shipped files and the bundled licensed skill; excludes host runtimes, optional Marketplace plugins and build tools. License conclusions are not asserted.",
        "packages": packages,
        "files": files,
        "relationships": relationships,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate SPDX inventory for each verified plugin ZIP")
    parser.add_argument("archives", nargs="+", type=Path)
    for archive in parser.parse_args().archives:
        document = build_sbom(archive)
        archive.with_suffix(".spdx.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
