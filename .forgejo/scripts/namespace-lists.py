#!/usr/bin/env python3
#
# Checks that Reloader's namespace list (infrastructure/controllers/reloader/release.yaml) is
# exactly the namespaces with a Deployment, StatefulSet or DaemonSet annotated for it. Reloader has
# access only to the namespaces in the list: one missing is reloads silently not happening, one too
# many is access nothing uses.
#
# Lint runs it on the Flux Kustomizations' builds, where the namespaces are set.
#
# Usage:
# namespace-lists.py BUILD.yaml...

import sys

import yaml

WORKLOADS = {"Deployment", "StatefulSet", "DaemonSet"}


def for_reloader(doc: dict) -> bool:
    annotations = doc["metadata"].get("annotations", {})
    return doc["kind"] in WORKLOADS and any("reloader.stakater.com/" in key for key in annotations)


def main(builds: list[str]) -> None:
    docs = [doc for build in builds for doc in yaml.safe_load_all(open(build, encoding="utf-8")) if doc]

    annotated = {doc["metadata"]["namespace"] for doc in docs if for_reloader(doc)}
    (release,) = (doc for doc in docs if doc["kind"] == "HelmRelease" and doc["metadata"]["name"] == "reloader")
    listed = set(release["spec"]["values"]["reloader"]["namespaces"])

    for namespace in sorted(annotated - listed):
        print(f"namespace-lists: {namespace} has workloads annotated for Reloader, add it to the list", file=sys.stderr)
    for namespace in sorted(listed - annotated):
        print(f"namespace-lists: {namespace} is in Reloader's list but has nothing annotated for it", file=sys.stderr)
    sys.exit(annotated != listed)


if __name__ == "__main__":
    main(sys.argv[1:])
