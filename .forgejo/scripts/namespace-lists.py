#!/usr/bin/env python3
#
# Checks the controllers' namespace lists against what's in those namespaces. Each controller has
# access only to the namespaces in its list: one missing is that controller silently ignoring what's
# there, one too many is access nothing uses. The lists are exactly:
# - Reloader's (infrastructure/controllers/reloader/release.yaml): the namespaces with a
#   Deployment, StatefulSet or DaemonSet annotated for it, or a HelmRelease whose values set such
#   an annotation (on a chart's workload, in the release's namespace).
# - Envoy Gateway's (infrastructure/controllers/envoy-gateway/release.yaml): the namespaces with
#   Gateway API or Envoy Gateway objects. A reference into another namespace lands on one of
#   those too: the Gateway's, or one with a ReferenceGrant.
#
# Lint runs it on the Flux Kustomizations' builds, where the namespaces are set.
#
# Usage:
# namespace-lists.py BUILD.yaml...

import sys

import yaml

WORKLOADS = {"Deployment", "StatefulSet", "DaemonSet"}
GATEWAY_GROUPS = {"gateway.networking.k8s.io", "gateway.envoyproxy.io"}


def keys(tree) -> set[str]:
    """Every mapping key in a YAML tree."""
    if isinstance(tree, dict):
        return set(tree).union(*map(keys, tree.values()))
    if isinstance(tree, list):
        return set().union(*map(keys, tree))
    return set()


def for_reloader(doc: dict) -> bool:
    if doc["kind"] in WORKLOADS:
        annotations = doc["metadata"].get("annotations", {})
    elif doc["kind"] == "HelmRelease":
        annotations = keys(doc["spec"].get("values", {}))
    else:
        return False
    return any("reloader.stakater.com/" in key for key in annotations)


def for_envoy_gateway(doc: dict) -> bool:
    return doc["apiVersion"].split("/")[0] in GATEWAY_GROUPS and "namespace" in doc["metadata"]


# Each controller: its HelmRelease, the list in its values, and which objects need it.
CONTROLLERS = {
    "Reloader": ("reloader", lambda values: values["reloader"]["namespaces"], for_reloader),
    "Envoy Gateway": (
        "envoy-gateway",
        lambda values: values["config"]["envoyGateway"]["provider"]["kubernetes"]["watch"]["namespaces"],
        for_envoy_gateway,
    ),
}


def main(builds: list[str]) -> None:
    docs = [doc for build in builds for doc in yaml.safe_load_all(open(build, encoding="utf-8")) if doc]
    releases = {doc["metadata"]["name"]: doc for doc in docs if doc["kind"] == "HelmRelease"}

    failed = False
    for controller, (release, namespaces, needs) in CONTROLLERS.items():
        needed = {doc["metadata"]["namespace"] for doc in docs if needs(doc)}
        listed = set(namespaces(releases[release]["spec"]["values"]))
        for namespace in sorted(needed - listed):
            print(f"namespace-lists: {namespace} needs {controller}, add it to its list", file=sys.stderr)
        for namespace in sorted(listed - needed):
            print(f"namespace-lists: {namespace} is in {controller}'s list but has nothing for it", file=sys.stderr)
        failed |= needed != listed
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
