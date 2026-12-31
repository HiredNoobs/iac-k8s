#!/usr/bin/env python3
#
# What the Helm charts' roles allow, as Markdown, for .forgejo/workflows/chart-rbac.yml: every
# HelmRelease rendered with helm and patched with kustomize as Flux does it (its chart at the
# pinned version or digest, its values, hooks included, its postRenderers), keeping the
# ClusterRoles, Roles and their bindings.
#
# Usage (from the repo's root, on the Flux Kustomizations' builds, with helm and kustomize):
# chart-rbac.py page BUILD.yaml               every role, and whom it's given to
# chart-rbac.py changes BEFORE.yaml AFTER.yaml   the permissions the roles gained (+) and lost (-),
#                                             and their diff. Nothing when they're the same.
#
# A build, by hand:
#   for dir in $(python3 .forgejo/scripts/flux-paths.py); do kustomize build "$dir"; echo ---; done

import difflib
import json
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import yaml

LINT = Path(".forgejo/workflows/lint.yml")
RBAC = {"ClusterRole", "ClusterRoleBinding", "Role", "RoleBinding"}
# A ClusterRole with this label and a built-in role's name is part of that role.
AGGREGATE_TO = "rbac.authorization.k8s.io/aggregate-to-"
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


def releases(build: str) -> dict[str, dict]:
    """The build's HelmReleases by namespace/name: what decides their roles."""
    docs = [doc for doc in yaml.safe_load_all(Path(build).read_text(encoding="utf-8")) if doc]
    sources = {
        (doc["kind"], doc["metadata"]["namespace"], doc["metadata"]["name"]): doc
        for doc in docs
        if doc["kind"] in ("HelmRepository", "OCIRepository")
    }
    found = {}
    for doc in docs:
        if doc["kind"] != "HelmRelease":
            continue
        title = f"{doc['metadata']['namespace']}/{doc['metadata']['name']}"
        if unread := {"targetNamespace", "releaseName", "valuesFrom"} & set(doc["spec"]):
            sys.exit(f"chart-rbac: {title} sets {', '.join(sorted(unread))}, which this doesn't read")
        found[title] = {
            "chart": chart_args(doc, sources),
            "values": doc["spec"].get("values", {}),
            "patches": [renderer["kustomize"] for renderer in doc["spec"].get("postRenderers", [])],
        }
    return dict(sorted(found.items()))


def run(title: str, command: list[str], stdin: str = "") -> str:
    done = subprocess.run(command, input=stdin, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"chart-rbac: {title}: {done.stderr}")
    return done.stdout


def roles(rendered: str, namespace: str) -> list[dict]:
    """The rendered roles and bindings, only what they grant (no chart-version labels; partOf is
    the built-in roles a ClusterRole's labels add it to). One the chart stamps into several
    namespaces (a namespace list: Reloader's, Envoy Gateway's) is kept once without them,
    namespace-lists.py checks the lists."""
    found = []
    for doc in yaml.safe_load_all(rendered):
        if not doc or doc.get("kind") not in RBAC:
            continue
        grants = {k: doc[k] for k in ("rules", "aggregationRule", "roleRef", "subjects") if k in doc}
        part_of = sorted(
            label.removeprefix(AGGREGATE_TO)
            for label, value in (doc["metadata"].get("labels") or {}).items()
            if label.startswith(AGGREGATE_TO) and value == "true"
        )
        if part_of:
            grants["partOf"] = part_of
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


def render(title: str, release: dict | None) -> tuple[list[dict], list[dict]]:
    """The release's roles as the chart has them, and as Flux applies them (postRenderers)."""
    if release is None:
        return [], []
    namespace, name = title.split("/")
    kube_version = yaml.safe_load(LINT.read_text(encoding="utf-8"))["env"]["KUBERNETES_VERSION"]
    rendered = run(
        title,
        ["helm", "template", name, *release["chart"], "--namespace", namespace,
         "--kube-version", kube_version, "--values", "-"],
        json.dumps(release["values"]),
    )
    chart = roles(rendered, namespace)
    for patches in release["patches"]:
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "chart.yaml").write_text(rendered, encoding="utf-8")
            Path(directory, "kustomization.yaml").write_text(
                json.dumps({"resources": ["chart.yaml"]} | patches), encoding="utf-8"
            )
            rendered = run(title, ["kustomize", "build", directory])
    return chart, roles(rendered, namespace)


def titled(docs: list[dict]) -> dict[str, dict]:
    return {f"{doc['kind']} {'/'.join(reversed(doc['metadata'].values()))}": doc for doc in docs}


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
    found |= {("", f"ClusterRole {name}", "", "part of") for name in role.get("partOf", [])}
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
        f"{sign} {allowed}: {', '.join(names)}{f' ({group})' if group else ''}{f' named {name}' if name else ''}"
        for (group, name, allowed), names in resources.items()
    ]


def page(build: str) -> list[str]:
    out = [
        "# What the charts' roles allow",
        "",
        "Every role of the Helm charts on master, with their patches, and whom the chart gives it to."
        " Written after each merge by `.forgejo/workflows/chart-rbac.yml`: this branch's history is"
        " every change.",
    ]
    for title, release in releases(build).items():
        out += ["", f"## {title}"]
        docs = titled(render(title, release)[1])
        for name, doc in docs.items():
            if "roleRef" in doc:
                allowed = lines("", permissions(doc))
            else:
                # Its bindings: the same kind and name, and for a Role the same namespace.
                given = sorted(
                    f"{who} in {binding['metadata'].get('namespace', 'each namespace')}"
                    if doc["kind"] == "ClusterRole" and binding["kind"] == "RoleBinding" else who
                    for binding in docs.values()
                    if binding.get("roleRef", {}).get("kind") == doc["kind"]
                    and binding["roleRef"]["name"] == doc["metadata"]["name"]
                    and (doc["kind"] == "ClusterRole"
                         or binding["metadata"].get("namespace") == doc["metadata"].get("namespace"))
                    for _, who, _, _ in permissions(binding)
                )
                allowed = lines("", permissions(doc))
                if given or "partOf" not in doc:
                    allowed.insert(0, f"given to: {', '.join(given) or 'nobody'}")
            out += ["", f"### {name}", "", "```", *(line.strip() for line in allowed), "```"]
    return out


def summary(before: list[dict], after: list[dict]) -> list[str]:
    old, new = titled(before), titled(after)
    found = []
    for title in sorted(old | new):
        if old.get(title) == new.get(title):
            continue
        lost, gained = permissions(old.get(title, {})), permissions(new.get(title, {}))
        change = "New" if title not in old else "Gone" if title not in new else "Changed"
        found.append(f"  {change}: {title}")
        found += lines("+", gained - lost) + lines("-", lost - gained)
        if lost == gained:
            found.append("  the same permissions, written differently")
    return found


def changes(before: str, after: str) -> list[str]:
    old, new = releases(before), releases(after)
    out = []
    for title in sorted(old | new):
        if old.get(title) == new.get(title):
            continue
        old_chart, old_applied = render(title, old.get(title))
        new_chart, new_applied = render(title, new.get(title))
        applied, chart = summary(old_applied, new_applied), summary(old_chart, new_chart)
        if not applied and not chart:
            continue
        out += [f"### {title}", ""]
        out += ["```diff", *applied, "```", ""] if applied else ["Nothing changes in the cluster.", ""]
        if chart != applied:
            out += ["The chart's own roles, before the release's patches (`postRenderers`):", ""]
            out += ["```diff", *chart, "```", ""] if chart else ["No change.", ""]
        diff = difflib.unified_diff(
            *(yaml.safe_dump_all(docs, sort_keys=False).splitlines() for docs in (old_applied, new_applied)),
            "master", "this pull request", lineterm="",
        )
        if applied:
            out += ["<details><summary>Diff</summary>", "", "```diff", *diff, "```", "", "</details>", ""]
    return ["## The charts' roles change", "", "`+` added, `-` no longer there.", "", *out] if out else []


def main() -> None:
    match sys.argv[1:]:
        case ["page", build]:
            out = page(build)
        case ["changes", before, after]:
            out = changes(before, after)
        case _:
            sys.exit("usage: chart-rbac.py page BUILD.yaml | changes BEFORE.yaml AFTER.yaml")
    if out:
        print("\n".join(out))


if __name__ == "__main__":
    main()
