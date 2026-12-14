#!/usr/bin/env python3
#
# Writes, or with --check compares, each Helm chart's roles in .forgejo/chart-rbac/: every
# HelmRelease rendered with helm as Flux renders it (its chart at the pinned version or digest,
# its values, hooks included, before any postRenderer), keeping the ClusterRoles, Roles and their
# bindings. Lint fails when they differ from what's stored, so a change to what a controller is
# granted (a chart upgrade, a values change) can't merge unseen, and a role replaced by a
# postRenderer gets compared with upstream's new one.
#
# Regenerate after such a change and review the diff with it, from the repo's root, with helm and
# kustomize at the versions lint.yml pins (tools-bin's context-setup installs them):
#   for dir in $(python3 .forgejo/scripts/flux-paths.py); do kustomize build "$dir"; echo ---; done |
#     python3 .forgejo/scripts/chart-rbac.py /dev/stdin
#
# Usage (from the repo's root, on the Flux Kustomizations' builds):
# chart-rbac.py [--check] BUILD.yaml...

import difflib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

STORE = Path(".forgejo/chart-rbac")
LINT = Path(".forgejo/workflows/lint.yml")
RBAC = {"ClusterRole", "ClusterRoleBinding", "Role", "RoleBinding"}


def chart_args(release: dict, sources: dict) -> list[str]:
    """helm template's chart arguments: a repository's chart and version, or an OCI chart by its
    digest."""
    spec, namespace = release["spec"], release["metadata"]["namespace"]
    chart = spec.get("chart", {}).get("spec", {})
    ref = spec.get("chartRef") or chart["sourceRef"]
    source = sources[ref["kind"], ref.get("namespace", namespace), ref["name"]]["spec"]
    if "chartRef" in spec:
        return [f"{source['url']}@{source['ref']['digest']}"]
    return [chart["chart"], "--repo", source["url"], "--version", chart["version"]]


def roles(rendered: str, namespace: str) -> list[dict]:
    """The rendered roles and bindings, only what they grant (no chart-version labels). One the
    chart stamps into several namespaces (a namespace list: Reloader's, Envoy Gateway's) is kept
    once without them, namespace-lists.py checks the lists."""
    found = []
    for doc in yaml.safe_load_all(rendered):
        if not doc or doc.get("kind") not in RBAC:
            continue
        grants = {k: doc[k] for k in ("rules", "aggregationRule", "roleRef", "subjects") if k in doc}
        role = {"kind": doc["kind"], "metadata": {"name": doc["metadata"]["name"]}} | grants
        role_namespace = doc["metadata"].get("namespace", namespace) if doc["kind"].startswith("Role") else None
        found.append((role, role_namespace))
    copies = Counter(json.dumps(role, sort_keys=True) for role, _ in found)
    kept = []
    for role, role_namespace in found:
        if role_namespace and copies[json.dumps(role, sort_keys=True)] == 1:
            role["metadata"]["namespace"] = role_namespace
        if role not in kept:
            kept.append(role)
    return sorted(kept, key=lambda doc: (doc["kind"], doc["metadata"].get("namespace", ""), doc["metadata"]["name"]))


def render(release: dict, sources: dict, kube_version: str) -> list[dict]:
    name, namespace = release["metadata"]["name"], release["metadata"]["namespace"]
    if unread := {"targetNamespace", "releaseName", "valuesFrom"} & set(release["spec"]):
        sys.exit(f"chart-rbac: {namespace}/{name} sets {', '.join(sorted(unread))}, which this doesn't read")
    helm = subprocess.run(
        ["helm", "template", name, *chart_args(release, sources), "--namespace", namespace,
         "--kube-version", kube_version, "--values", "-"],
        input=json.dumps(release["spec"].get("values", {})), capture_output=True, text=True, encoding="utf-8",
    )
    if helm.returncode:
        sys.exit(f"chart-rbac: {namespace}/{name}: {helm.stderr}")
    return roles(helm.stdout, namespace)


def dump(docs: list[dict]) -> str:
    return yaml.safe_dump_all(docs, sort_keys=False, explicit_start=True)


def main(args: list[str]) -> None:
    check = args[:1] == ["--check"]
    docs = [doc for build in args[check:] for doc in yaml.safe_load_all(open(build, encoding="utf-8")) if doc]
    sources = {
        (doc["kind"], doc["metadata"]["namespace"], doc["metadata"]["name"]): doc
        for doc in docs
        if doc["kind"] in ("HelmRepository", "OCIRepository")
    }
    kube_version = yaml.safe_load(LINT.read_text(encoding="utf-8"))["env"]["KUBERNETES_VERSION"]
    rendered = {
        STORE / f"{doc['metadata']['namespace']}-{doc['metadata']['name']}.yaml": render(doc, sources, kube_version)
        for doc in docs
        if doc["kind"] == "HelmRelease"
    }

    if not check:
        STORE.mkdir(exist_ok=True)
        for stale in set(STORE.glob("*.yaml")) - set(rendered):
            stale.unlink()
        for path, kept in rendered.items():
            path.write_text(dump(kept), encoding="utf-8", newline="\n")
        return

    failed = False
    for path in sorted(set(STORE.glob("*.yaml")) | set(rendered)):
        stored = [doc for doc in yaml.safe_load_all(path.read_text(encoding="utf-8")) if doc] if path.exists() else None
        expected = rendered.get(path)
        if stored == expected:
            continue
        failed = True
        print(f"chart-rbac: {path} differs from the chart's roles, regenerate it and review:", file=sys.stderr)
        sys.stderr.writelines(difflib.unified_diff(
            dump(stored or []).splitlines(keepends=True), dump(expected or []).splitlines(keepends=True),
            f"{path} (stored)", f"{path} (rendered)",
        ))
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
