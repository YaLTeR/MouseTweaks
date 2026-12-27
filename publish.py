#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["requests"]
# ///

import argparse
import json
import os
import re
import shlex
import subprocess
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import requests

USER_AGENT = "YaLTeR/MouseTweaks/publish.py"
MODRINTH = "https://api.modrinth.com/v2"
CURSEFORGE = "https://minecraft.curseforge.com/api"
MODRINTH_PROJECT_ID = "aC3cM3Vq"
CURSEFORGE_PROJECT_ID = 60089
LOADERS = {"fabric": "Fabric", "forge": "Forge", "neoforge": "NeoForge"}


MODRINTH_FABRIC_DEPS = [
    # Fabric API: https://modrinth.com/project/P7dR8mSH
    {"project_id": "P7dR8mSH", "dependency_type": "required"},
    # Mod Menu: https://modrinth.com/project/mOgUt4GM
    {"project_id": "mOgUt4GM", "dependency_type": "optional"},
]
CURSEFORGE_FABRIC_DEPS = [
    # Fabric API: https://www.curseforge.com/minecraft/mc-mods/fabric-api
    {"slug": "fabric-api", "type": "requiredDependency"},
    # Mod Menu: https://www.curseforge.com/minecraft/mc-mods/modmenu
    {"slug": "modmenu", "type": "optionalDependency"},
]


def read_artifact(path, include_extras):
    pattern = re.compile(r"MouseTweaks-(fabric|forge|neoforge)-mc(\d+\.\d+(?:\.\d+)?)-(\d+(?:\.\d+)+)\.jar")
    with ZipFile(path) as archive:
        matches = [m for name in archive.namelist() if (m := pattern.fullmatch(name))]
        if len(matches) != 1:
            raise SystemExit("Expected one main Mouse Tweaks JAR in the artifact ZIP.")
        match = matches[0]
        loader, minecraft, version = match.groups()
        names = {"main": match[0]}
        if include_extras:
            stem = match[0].removesuffix(".jar")
            for suffix in ("api", "src", "source", "sources"):
                name = f"{stem}-{suffix}.jar"
                if name in archive.namelist():
                    names[suffix] = name
        jars = {
            part: (name, archive.read(name), "application/java-archive")
            for part, name in names.items()
        }
        return loader, minecraft, version, jars


def java_version(jar):
    with ZipFile(BytesIO(jar)) as archive:
        name = next(n for n in archive.namelist() if n.startswith("yalter/mousetweaks/") and n.endswith(".class"))
        # Class file bytes 6–7 contain the major version (e.g. 69 for Java 25).
        major = int.from_bytes(archive.read(name)[6:8], "big")
        return f"Java {major - 44}"


def token(platform):
    try:
        result = subprocess.run(
            ["secret-tool", "lookup", "application", "mousetweaks", "platform", platform],
            stdout=subprocess.PIPE, text=True, check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except FileNotFoundError:
        pass

    variable = f"{platform.upper()}_TOKEN"
    value = os.environ.get(variable, "").strip()
    if not value:
        raise SystemExit(f"Set {variable} or store the token in the keyring. See --help for setup.")
    return value


def version_key(version):
    return tuple(map(int, version.split(".")))


def choose_versions(build, available):
    start = version_key(build)
    suggested = sorted(
        (v for v in available if re.fullmatch(r"\d+\.\d+(?:\.\d+)?", v)
         and version_key(v)[:2] == start[:2] and version_key(v) >= start),
        key=version_key,
    )
    if build not in available:
        print(f"Minecraft {build} is unavailable on Modrinth. Enter the supported versions manually.")
        suggested = []
    while True:
        answer = input(f"Minecraft versions [{', '.join(suggested)}]: ").strip()
        if not answer and suggested:
            return suggested
        selected = [v.strip() for v in answer.split(",")]
        if all(v in available for v in selected):
            return selected
        print("Enter comma-separated Minecraft releases available on Modrinth.")


def read_changelog(path):
    if path is None:
        path = Path("changelog.md")
        editor = shlex.split(os.environ.get("EDITOR", ""))
        if not editor:
            raise SystemExit("Set $EDITOR or pass --changelog FILE.")
        subprocess.run([*editor, path], check=True)
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise SystemExit("The changelog is empty.")
    return text


def check_response(response):
    if response.headers.get("cf-mitigated") == "challenge":
        raise SystemExit(f"Cloudflare blocked {response.url} with a browser challenge. "
                         f"Ray ID: {response.headers.get('cf-ray', 'unknown')}")
    response.raise_for_status()


def fetch_versions():
    url = f"{MODRINTH}/tag/game_version"
    print("Fetching Minecraft versions from Modrinth...", flush=True)
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30, allow_redirects=False)
    if 300 <= response.status_code < 400:
        raise SystemExit(f"Unexpected HTTP {response.status_code} from {url}")
    check_response(response)
    return {v["version"] for v in response.json() if v["version_type"] == "release"}


def main():
    parser = argparse.ArgumentParser(
        description="Publish a Mouse Tweaks GitHub Actions .zip to Modrinth and CurseForge.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Store tokens in the keyring (paste each at the prompt):
  https://modrinth.com/settings/pats (VERSION_CREATE)
  secret-tool store --label='Mouse Tweaks Modrinth' application mousetweaks platform modrinth

  https://authors.curseforge.com/#/settings/api-tokens
  secret-tool store --label='Mouse Tweaks CurseForge' application mousetweaks platform curseforge

If keyring lookup fails, the script reads MODRINTH_TOKEN or CURSEFORGE_TOKEN.""",
    )
    parser.add_argument("zip", type=Path)
    parser.add_argument("--changelog", type=Path, metavar="FILE",
                        help="read Markdown instead of opening changelog.md in $EDITOR")
    parser.add_argument("--modrinth", action="store_true", help="select Modrinth")
    parser.add_argument("--curseforge", action="store_true", help="select CurseForge")
    args = parser.parse_args()

    modrinth = args.modrinth or not args.curseforge
    curseforge = args.curseforge or not args.modrinth
    loader, minecraft, version, jars = read_artifact(args.zip, modrinth)
    title = f"[{minecraft} {LOADERS[loader]}] Mouse Tweaks {version}"
    number = f"{minecraft}-{version}-{loader}"
    print(title)

    targets = []
    if modrinth:
        targets.append("Modrinth")
        mr_headers = {"User-Agent": USER_AGENT, "Authorization": token("modrinth")}
    if curseforge:
        targets.append("CurseForge")
        java = java_version(jars["main"][1])
        cf_headers = {"User-Agent": USER_AGENT, "X-Api-Token": token("curseforge")}

    versions = choose_versions(minecraft, fetch_versions())
    changelog = read_changelog(args.changelog)
    print(f"\nRelease: {title}\nMinecraft: {', '.join(versions)}\nEnvironment: Client")
    if loader == "fabric":
        print("Dependencies: Fabric API (required), Mod Menu (optional)")
    else:
        print("Dependencies: none")

    if modrinth:
        print(f"Modrinth: {number}")
        for part, (name, _, _) in jars.items():
            print(f"  {name} ({part})")
        metadata = {
            "project_id": MODRINTH_PROJECT_ID,
            "name": title,
            "version_number": number,
            "version_type": "release",
            "featured": False,
            "environment": "client_only",
            "game_versions": versions,
            "loaders": [loader],
            "changelog": changelog,
            "dependencies": MODRINTH_FABRIC_DEPS if loader == "fabric" else [],
            "file_parts": list(jars),
            "primary_file": "main",
            "file_types": {
                part: "dev-jar" if part == "api" else "sources-jar"
                for part in jars if part != "main"
            },
        }
        mr_files = {"data": (None, json.dumps(metadata), "application/json"), **jars}

    if curseforge:
        print(f"CurseForge ({java}):\n  {jars['main'][0]} (main)")
        metadata = {
            "displayName": title,
            "releaseType": "release",
            "gameVersionNames": [*versions, LOADERS[loader], "Client", java],
            "changelog": changelog,
            "changelogType": "markdown",
            # Omitting relations inherits the project's default Fabric dependencies.
            "relations": {"projects": CURSEFORGE_FABRIC_DEPS if loader == "fabric" else []},
        }
        cf_files = {"metadata": (None, json.dumps(metadata), "application/json"), "file": jars["main"]}

    print(f"\nChangelog:\n{changelog}\n")
    if input(f"Publish to {' and '.join(targets)}? [y/N] ").strip().lower() not in ("y", "yes"):
        return

    if modrinth:
        version_id = upload("Modrinth", f"{MODRINTH}/version", mr_headers, mr_files)
        print(f"https://modrinth.com/mod/mouse-tweaks/version/{version_id}")
    if curseforge:
        url = f"{CURSEFORGE}/projects/{CURSEFORGE_PROJECT_ID}/upload-file"
        file_id = upload("CurseForge", url, cf_headers, cf_files)
        print(f"https://www.curseforge.com/minecraft/mc-mods/mouse-tweaks/files/{file_id}")


def upload(platform, url, headers, files):
    print(f"Uploading to {platform}...", flush=True)
    try:
        response = requests.post(url, headers=headers, files=files, timeout=90, allow_redirects=False)
        check_response(response)
        return response.json()["id"]
    except (requests.RequestException, KeyError) as error:
        print(f"Stopped. Check {platform} before retrying. No further uploads attempted.")
        if isinstance(error, requests.HTTPError):
            if error.response.status_code == 401:
                print(f"Check the stored {platform} API token. See --help for setup.")
            print(error.response.text[:1000])
        raise SystemExit(str(error))


if __name__ == "__main__":
    try:
        main()
    except (OSError, BadZipFile, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("Cancelled.")
