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


def release_values(docs: list[dict], name: str) -> dict:
    return next(d for d in docs if d["kind"] == "HelmRelease" and d["metadata"]["name"] == name)["spec"]["values"]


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


# Each list: where it is, and which objects need their namespace in it.
LISTS = {
    "Reloader": (lambda docs: release_values(docs, "reloader")["reloader"]["namespaces"], for_reloader),
    "Envoy Gateway": (envoy_gateway_watch, for_envoy_gateway),
    "Envoy's egress policy": (envoy_egress, for_envoy_gateway),
}


def main(builds: list[str]) -> None:
    docs = [doc for build in builds for doc in yaml.safe_load_all(open(build, encoding="utf-8")) if doc]

    failed = False
    for owner, (namespaces, needs) in LISTS.items():
        needed = {doc["metadata"]["namespace"] for doc in docs if needs(doc)}
        listed = set(namespaces(docs))
        for namespace in sorted(needed - listed):
            print(f"namespace-lists: {namespace} needs {owner}, add it to its list", file=sys.stderr)
        for namespace in sorted(listed - needed):
            print(f"namespace-lists: {namespace} is in {owner}'s list but has nothing for it", file=sys.stderr)
        failed |= needed != listed
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
