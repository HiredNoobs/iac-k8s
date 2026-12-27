# iac-k8s

What runs on the Kubernetes clusters, reconciled by [Flux](https://fluxcd.io). The clusters themselves (Talos VMs) are built by ``iac-homelab``.

The upstream is ``git@git.hirednoobs.com:hirednoobs/iac-k8s.git``, every push is mirrored to GitHub (read-only).

## How it works

Flux runs in each cluster (``flux-system`` namespace), pulls this repo over SSH with a read-only deploy key and applies it on an interval, pruning whatever was removed. Nothing outside the cluster applies anything: merge to ``master`` and Flux picks it up within ``interval``, or straight away with ``flux reconcile kustomization flux-system --with-source``. Changes made by hand are reverted on the next reconcile, change the repo instead.

CI (``.forgejo/workflows/lint.yml``) only validates, and must pass before a pull request merges: each Flux Kustomization's path is built (every kustomization must be under one) and checked against the Kubernetes and Flux schemas, Vector's config is validated and its unit tests run, the alert rules load in vmalert, the ATT&CK coverage files and the Investigation dashboard's detection filters match the alert rules, Reloader's and Envoy Gateway's namespace lists (and Envoy's egress policy's) match the namespaces using them and are created with the controllers, and the charts' roles match ``.forgejo/chart-rbac/``. Renovate (the renovate repo) opens a pull request for each new chart, image or tool version, a merge is a deploy.

The ``flux`` CLI on the management VM (installed by tools-bin's ``context-setup``) is for the bootstrap, upgrades and troubleshooting (``flux get kustomizations``, ``flux logs``, ``flux suspend``/``resume``).

## Layout

| Path | Contents |
| --- | --- |
| ``clusters/<cluster>/`` | Read by Flux as the cluster's entry point. ``flux-system/`` is written by the bootstrap, don't edit it. |
| ``clusters/<cluster>/infrastructure.yaml`` | ``infra-controllers`` (``infrastructure/controllers``), then ``infra-configs`` (``infrastructure/configs``) and ``infra-operators`` (``infrastructure/operators``) once the controllers are ready. |
| ``clusters/<cluster>/apps.yaml`` | ``apps`` (``apps/<cluster>``), once the infrastructure is ready; Ready when everything it applies is. ``rabbitmq-topology`` (``apps/base/rabbitmq/topology``), RabbitMQ's users and permissions, once the operators are ready, retrying until ``apps``' ExternalSecrets have created their Secrets (the Topology Operator's webhook rejects them until then). |
| ``infrastructure/controllers/`` | Cluster controllers: Cilium (the network), ESO, Reloader, cert-manager, kube-vip, Envoy Gateway, Longhorn, metrics-server, kubelet-serving-cert-approver. |
| ``infrastructure/operators/`` | Controllers whose manifests need the other controllers' CRDs (cert-manager Certificates for their webhooks): RabbitMQ's Topology Operator. |
| ``infrastructure/configs/`` | Cluster-wide config: the admission policies, CoreDNS' disruption budget, and config using the controllers' CRDs (ClusterSecretStore, ClusterIssuer, Longhorn's backups, the Gateway, the controllers' network policies). |
| ``apps/base/<app>/`` | One app: namespace, HelmRelease or manifests, ExternalSecret. |
| ``apps/<cluster>/`` | The apps a cluster runs. |

Clusters are named after their tools-bin context with a ``-`` (``production.core`` -> ``production-core``).

## Conventions

- The namespace is the app's name.
- Upstream Helm charts as a ``HelmRelease`` at an exact chart version, Kustomize manifests otherwise. Images pinned by digest.
- No secrets in git. One ``ExternalSecret`` per app from Vault (``labv2/production/<app>``), see [Adding an app](docs/apps.md).
- Placement with replicas, ``topologySpreadConstraints`` on ``topology.kubernetes.io/zone``, PDBs and resource requests. ``nodeSelector`` only for hardware (the Longhorn disk), no stack labels.
- A network policy per namespace: connections to its pods are dropped except from what it lists. An app's is its ``network-policy.yaml`` (see [Adding an app](docs/apps.md#network-policy)), the controllers' are in ``infrastructure/configs/network-policies`` (``CiliumNetworkPolicy`` where kube-apiserver calls them: it runs on the host network, which only Cilium's entities select).
- Upstream release manifests (no chart) are vendored unmodified, with their URL and checksum in the kustomization, and changed with patches.
- Namespaces (the apps' in ``infrastructure/controllers/namespaces.yaml``) enforce the ``restricted`` pod security standard (``pod-security.kubernetes.io/enforce``), or ``baseline``/``privileged`` with a comment saying what needs it.
- Pods that don't use the Kubernetes API set ``automountServiceAccountToken: false``.
- Admission policies (``infrastructure/configs/admission-policies``) check that workloads have digests and resource requests, and that Services reach the LAN only on a kube-vip LoadBalancer IP: a failure is allowed, and alerted on (KubeAdmissionPolicyViolation). Service account token Secrets are refused (and alerted on): they'd give whatever can create Secrets its namespace's tokens.
- Each chart's roles and bindings, as the chart renders them with its release's values (before any postRenderer), are kept in ``.forgejo/chart-rbac/``, and lint fails when they change (a chart upgrade, a values change). A role stamped into each namespace on a list is kept once, so adding a namespace to Reloader's or Envoy Gateway's list doesn't change them. Regenerate them with ``.forgejo/scripts/chart-rbac.py`` (its header has the command) and review the diff with the change.
- A new controller's CRDs need their schemas added to ``lint.yml`` (download the release's CRDs, pinned by checksum, or pass a vendored manifest, and convert them with ``.forgejo/scripts/crd-schemas.py``), a missing schema fails CI.

## More

| Page | Covers |
| --- | --- |
| [Adding an app](docs/apps.md) | Its namespace, its secrets (an ExternalSecret from Vault), its route (an HTTPRoute, Authelia, HTTPS backends) and its network policy. |
| [Flux](docs/flux.md) | The bootstrap, commit statuses on Forgejo, upgrading Flux. |
| [Logging](docs/logging.md) | Vector's collectors and aggregator, where each log source comes from, its geo data and threat intel. |
| [Rebuilding a cluster](docs/rebuild.md) | Flux on a new cluster, the Vault secrets it needs, restoring the volumes from Longhorn's backups. |
