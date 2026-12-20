#!/usr/bin/env python3
#
# Checks the namespace lists against what's in those namespaces. Each list grants access only to
# its namespaces: one missing is a controller silently ignoring what's there (or Envoy's connections
# to it dropped), one too many is access nothing uses. The lists are exactly:
# - Reloader's (infrastructure/controllers/reloader/release.yaml): the namespaces with a
#   Deployment, StatefulSet or DaemonSet annotated for it, or a HelmRelease whose values set such
#   an annotation (on a chart's workload, in the release's namespace).
# - Envoy Gateway's (infrastructure/controllers/envoy-gateway/release.yaml): the namespaces with
#   Gateway API or Envoy Gateway objects. A reference into another namespace lands on one of
#   those too: the Gateway's, or one with a ReferenceGrant.
# - The Gateway's Envoy's, in Envoy Gateway's egress policy
#   (infrastructure/configs/network-policies/envoy-gateway.yaml): the same namespaces, whose pods
#   are its backends.
#
# Reloader and Envoy Gateway put a Role in each namespace on their list, and their upgrade fails on
# one that doesn't exist yet, so each listed namespace is created in the same build as their
# HelmRelease (Flux applies Namespaces first) and in no other.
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


def is_release(doc: dict, name: str) -> bool:
    return doc["kind"] == "HelmRelease" and doc["metadata"]["name"] == name


def release_values(docs: list[dict], name: str) -> dict:
    return next(d for d in docs if is_release(d, name))["spec"]["values"]


def envoy_gateway_watch(docs: list[dict]) -> list[str]:
    kubernetes = release_values(docs, "envoy-gateway")["config"]["envoyGateway"]["provider"]["kubernetes"]
    return kubernetes["watch"]["namespaces"]


def envoy_egress(docs: list[dict]) -> list[str]:
    """The namespaces in the egress policy's namespace selector (matchExpressions, In)."""
    policy = next(
        d for d in docs
        if d["kind"] == "CiliumNetworkPolicy"
        and (d["metadata"]["name"], d["metadata"].get("namespace")) == ("egress", "envoy-gateway")
    )
    selectors = [to for spec in policy["specs"] for rule in spec["egress"] for to in rule.get("toEndpoints", [])]
    return next(
        expression["values"]
        for selector in selectors
        for expression in selector.get("matchExpressions", [])
        if expression["key"] == "k8s:io.kubernetes.pod.namespace"
    )


def misplaced(builds: dict[str, list[dict]], listed: set[str], release: str):
    """Each listed namespace not created in the release's build, or created in another build too."""
    for path, build in builds.items():
        created = {d["metadata"]["name"] for d in build if d["kind"] == "Namespace"}
        if any(is_release(d, release) for d in build):
            yield from ((namespace, f"isn't created in {path}") for namespace in sorted(listed - created))
        else:
            yield from ((namespace, f"is also created in {path}") for namespace in sorted(listed & created))


# Each list: where it is, which objects need their namespace in it, and the HelmRelease that puts
# a Role in each of its namespaces (None for a list that doesn't).
LISTS = {
    "Reloader": (lambda docs: release_values(docs, "reloader")["reloader"]["namespaces"], for_reloader, "reloader"),
    "Envoy Gateway": (envoy_gateway_watch, for_envoy_gateway, "envoy-gateway"),
    "Envoy's egress policy": (envoy_egress, for_envoy_gateway, None),
}


def main(paths: list[str]) -> None:
    builds = {path: [doc for doc in yaml.safe_load_all(open(path, encoding="utf-8")) if doc] for path in paths}
    docs = [doc for build in builds.values() for doc in build]

    failed = False
    for owner, (namespaces, needs, release) in LISTS.items():
        needed = {doc["metadata"]["namespace"] for doc in docs if needs(doc)}
        listed = set(namespaces(docs))
        for namespace in sorted(needed - listed):
            print(f"namespace-lists: {namespace} needs {owner}, add it to its list", file=sys.stderr)
        for namespace in sorted(listed - needed):
            print(f"namespace-lists: {namespace} is in {owner}'s list but has nothing for it", file=sys.stderr)
        failed |= needed != listed

        problems = list(misplaced(builds, listed, release)) if release else []
        for namespace, problem in problems:
            print(f"namespace-lists: {namespace} is in {owner}'s list but {problem}: create it only with {owner}", file=sys.stderr)
        failed |= bool(problems)
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
