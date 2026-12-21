# Adding an app

What an app in ``apps/base/<app>/`` needs beyond its manifests: its namespace, its secrets from Vault, its route through the Gateway, and its network policy.

## Namespace

The app's ``Namespace`` isn't in its directory but in ``infrastructure/controllers/namespaces.yaml``, with its pod security level. Flux applies it with the controllers, so it exists before Reloader and Envoy Gateway put their Roles in it: a namespace on their lists that doesn't exist yet fails their upgrade, and with it every Kustomization after the controllers. Lint fails if a namespace on their lists isn't created there.

An app with a volume: annotate its namespace, and any ``PersistentVolumeClaim`` of its own, with ``kustomize.toolkit.fluxcd.io/prune: disabled``. Without it, removing them from git deletes the volume (its StorageClass' reclaim policy is ``Delete``). A StatefulSet's claims stay when it's removed, they only need the namespace's.

## Secrets

External Secrets Operator syncs them from Vault through the ``vault`` ClusterSecretStore (``infrastructure/configs``). ESO logs in with Vault's ``kubernetes/<cluster>`` auth mount, set up by iac-homelab's ``terraform/vault`` root, and can only read ``labv2/<environment>/*``.

One ``ExternalSecret`` per app, every key of the app's Vault secret becomes a key of the Kubernetes secret:

```yaml
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: <app>
  namespace: <app>
spec:
  refreshInterval: 1h
  secretStoreRef:
    kind: ClusterSecretStore
    name: vault
  target:
    name: <app>
  dataFrom:
    - extract:
        key: production/<app>
```

Annotate the workloads reading it with ``reloader.stakater.com/auto: "true"``, Reloader restarts them when the secret changes. It only watches the namespaces in its list (``infrastructure/controllers/reloader/release.yaml``): add the app's, lint fails until it's there.

## Routing

Everything on ``*.hirednoobs.com`` goes through one Gateway, ``public`` in ``gateway`` (``infrastructure/configs/gateway``), run by Envoy Gateway on the kube-vip IP in its ``EnvoyProxy``. Port 80 only redirects to HTTPS, which uses the wildcard certificate.

An app adds its own ``HTTPRoute``, and its namespace to Envoy Gateway's list (``infrastructure/controllers/envoy-gateway/release.yaml``) and to the same list in Envoy's egress policy (``infrastructure/configs/network-policies/envoy-gateway.yaml``); lint fails until it's in both:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: <app>
  namespace: <app>
spec:
  parentRefs:
    - name: public
      namespace: gateway
      sectionName: https
  hostnames:
    - <app>.hirednoobs.com
  rules:
    - backendRefs:
        - name: <service>
          port: <port>
```

Behind Authelia: a ``SecurityPolicy`` targeting the route (copy ``apps/base/homepage/security-policy.yaml``; one per namespace, listing all its routes, as in ``apps/base/monitoring/security-policy.yaml``), and the app's namespace added to the ``authelia`` ReferenceGrant in ``apps/base/authelia/reference-grant.yaml``.

HTTPS backends in the cluster are verified, never ``insecureSkipVerify``: a certificate from a cert-manager CA (``internal-ca`` for anything only the Gateway talks to), then either a ``BackendTLSPolicy`` on the Service (``apps/base/authelia/certificate.yaml``) or, for a ``Backend``, its ``tls.caCertificateRefs`` and ``sni`` (``apps/base/pihole/routes.yaml``). The CA's ``ca.crt`` comes from the app's own certificate Secret, in its namespace.

Sites outside the cluster (the NAS, Proxmox) and the stacks not migrated yet are in ``infrastructure/configs/gateway/routes``, with a ``Backend`` for the upstream, whose address and port also go in Envoy's egress policy. Move a stack's route to its app when it's migrated.

## Network policy

Each app's namespace has a ``network-policy.yaml`` with two policies, both selecting all its pods. The ``NetworkPolicy`` ``ingress`` drops every connection to them unless a rule allows it. Copy the closest one:

- Routed through the Gateway: the Gateway's Envoy (namespace ``envoy-gateway``, label ``gateway.envoyproxy.io/owning-gateway-name: public``) on the pod's port, as in ``apps/base/homepage/network-policy.yaml``.
- Scraped by vmagent (``prometheus.io/scrape`` or a static target): ``vmagent`` in ``monitoring`` on the metrics port.
- Called by another app: its namespace and pod labels together in one ``from`` entry, as in ``apps/base/redis/network-policy.yaml``.
- Several pods talking to each other (replicas, a job): the namespace's own pods.
- Served to the LAN through a LoadBalancer IP: the port alone, without ``from`` (a LAN client's address isn't a pod's), as in ``apps/base/pihole/network-policy.yaml``.

Ports are the pod's (container port names), not the Service's. A port only some of the namespace's pods have goes in a second policy selecting just those, as in ``apps/base/vector/network-policy.yaml``: Cilium warns about every other pod's missing port, once a minute each. The node's own traffic to its pods (kubelet probes, Talos' logs to Vector) is always allowed. Pods on the host's network (node-exporter) have no policy: they're the node as far as Cilium is concerned. A dropped connection shows up in the Cilium agent's log on the receiving node as a ``DROPPED`` flow with both pods' names.

The ``CiliumNetworkPolicy`` ``egress`` does the same for connections out. It keeps the DNS rule as it is (lookups go through the Cilium agents' proxy, which records each one), then allows what the app reaches: another app's pods (``toEndpoints``, the other side of that app's ingress rule, with container port numbers), names on the internet (``toFQDNs``), the API server (``toEntities: [kube-apiserver]`` on 6443), an address on the LAN (``toCIDR``). A ``*.hirednoobs.com`` name the Gateway serves is Envoy's pods on 10443, as in ``apps/base/mealie/network-policy.yaml``; components that reach different things get a ``specs`` entry each, as in ``apps/base/contentbot/network-policy.yaml``. Two cluster-wide policies also deny the LAN and the nodes, and a deny beats any allow: a pod that needs an address on the LAN gets the label ``network.hirednoobs.com/lan: allowed`` (``infrastructure/configs/network-policies/lan-deny.yaml``), one that needs a node on any port but the API server's gets ``network.hirednoobs.com/nodes: allowed`` (``node-deny.yaml`` beside it).
