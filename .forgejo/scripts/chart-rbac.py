#!/usr/bin/env python3
#
# Writes, or with --check compares, each Helm chart's roles in .forgejo/chart-rbac/: every
# HelmRelease rendered with helm as Flux renders it (its chart at the pinned version or digest,
# its values, hooks included, before any postRenderer), keeping the ClusterRoles, Roles and their
# bindings. Lint fails when they differ from what's stored, so a change to what a controller is
# granted (a chart upgrade, a values change) can't merge unseen, and a role replaced by a
# postRenderer gets compared with upstream's new one. It prints the permissions each role gained (+)
# and lost (-), then the files' diff, folded in the job's log.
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
from collections import Counter, defaultdict
from pathlib import Path

import yaml

STORE = Path(".forgejo/chart-rbac")
LINT = Path(".forgejo/workflows/lint.yml")
RBAC = {"ClusterRole", "ClusterRoleBinding", "Role", "RoleBinding"}
VERBS = ["get", "list", "watch", "create", "update", "patch", "delete", "deletecollection"]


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


def permissions(role: dict) -> set[tuple[str, str, str, str]]:
    """What a role grants, or whom a binding grants its role to: one (API group, resource, object
    name, verb) each, the group and name empty when there's none."""
    found = set()
    for rule in role.get("rules") or []:
        for verb in rule["verbs"]:
            found |= {
                (group, resource, name, verb)
                for group in rule.get("apiGroups") or []
                for resource in rule.get("resources") or []
                for name in rule.get("resourceNames") or [""]
            }
            found |= {("", url, "", verb) for url in rule.get("nonResourceURLs") or []}
    if "aggregationRule" in role:
        found.add(("", "ClusterRoles matching " + json.dumps(role["aggregationRule"]), "", "included"))
    for subject in role.get("subjects") or []:
        who = f"{subject['kind']} {subject['namespace']}/" if "namespace" in subject else f"{subject['kind']} "
        found.add(("", who + subject["name"], "", f"{role['roleRef']['kind']} {role['roleRef']['name']}"))
    return found


def lines(sign: str, found: set[tuple[str, str, str, str]]) -> list[str]:
    """The permissions, a line for the resources with the same verbs."""
    verbs = defaultdict(set)
    for group, resource, name, verb in found:
        verbs[group, resource, name].add(verb)
    resources = defaultdict(list)
    for (group, resource, name), allowed in sorted(verbs.items()):
        ordered = sorted(allowed, key=lambda verb: (VERBS.index(verb) if verb in VERBS else len(VERBS), verb))
        resources[group, name, ", ".join(ordered)].append(resource)
    return [
        f"    {sign} {allowed}: {', '.join(names)}{f' ({group})' if group else ''}{f' named {name}' if name else ''}"
        for (group, name, allowed), names in resources.items()
    ]


def summary(stored: list[dict], expected: list[dict]) -> list[str]:
    """What the rendered roles grant that the stored ones don't (+), and the reverse (-)."""
    old, new = (
        {f"{doc['kind']} {'/'.join(reversed(doc['metadata'].values()))}": doc for doc in docs}
        for docs in (stored, expected)
    )
    found = []
    for title in sorted(old | new):
        if old.get(title) == new.get(title):
            continue
        before, after = permissions(old.get(title, {})), permissions(new.get(title, {}))
        change = "New" if title not in old else "Gone" if title not in new else "Changed"
        found.append(f"  {change}: {title}")
        found += lines("+", after - before) + lines("-", before - after)
        if before == after:
            found.append("    the same permissions, written differently")
    return found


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
        diff = difflib.unified_diff(
            dump(stored or []).splitlines(), dump(expected or []).splitlines(),
            f"{path} (stored)", f"{path} (rendered)", lineterm="",
        )
        print("A chart's roles changed (+ added, - no longer there)", f"  File to update: {path}",
              *summary(stored or [], expected or []), "::group::Diff", *diff, "::endgroup::", "", sep="\n")
    if failed:
        print("If the changes are fine, regenerate the files to update (.forgejo/scripts/chart-rbac.py's header has the command).")
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
