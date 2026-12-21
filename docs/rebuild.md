# Rebuilding a cluster

What runs on a new, empty cluster (built by iac-homelab's ``./build.sh clusters``, see its ``docs/rebuild.md`` for the order around it): Flux applies everything here, it needs Vault's secrets to be there, and the apps' data comes back from Longhorn's backups on the NAS.

## Before Flux

- Vault is unsealed and has every secret below (restored from its snapshot, or put back by hand).
- iac-homelab's ``terraform/vault`` has the new cluster's CA (``terraform/vault/clusters/``) and has been applied: External Secrets Operator logs in with it.
- ``flux`` and the kube context on the management VM (``context-setup``).
- Cilium installed (below).

## Cilium

Talos deploys no network (iac-homelab's ``terraform/modules/talos-cluster``), so a new cluster's nodes stay NotReady and Flux's controllers can't start until Cilium runs. Install it once, with the HelmRelease's own chart and values: ``bash infrastructure/controllers/cilium/install.sh`` (helm on the machine running the build, as in iac-homelab's ``docs/rebuild.md``; PyYAML comes with Ansible). It stops if the chart's digest isn't ``repository.yaml``'s, and ends once every node is Ready, within a few minutes.

Flux takes the release over on its first reconcile: ``helm history cilium -n kube-system`` shows the install and then an upgrade, not a reinstall. That upgrade restarts the agents once, one node at a time (Flux's chart version carries the OCI digest, which is in the pods' labels).

## Flux

1. Bootstrap, as in [Flux](flux.md#bootstrap). It also has to be run again for a rebuilt git VM.
2. Straight away, before the infrastructure is ready (Longhorn and the rest take a few minutes): ``flux suspend kustomization apps``. The apps would otherwise start on new, empty volumes.
3. Wait for the infrastructure: ``flux get kustomizations`` shows ``infra-controllers``, ``infra-configs``, and ``infra-operators`` Ready. ``rabbitmq-topology`` fails until the apps are resumed: its users' Secrets come with them. ``kubectl -n longhorn-system get secret longhorn-backup`` exists (ESO, from ``production/longhorn``), and Longhorn's UI (Settings > Backup Target) shows the NAS share available.
4. Restore the volumes (below).
5. ``flux resume kustomization apps``. The StatefulSets find their restored PVCs by name, and ``apps`` is Ready once they and everything else are up. ``rabbitmq-topology`` applies once ``apps`` has created its users' Secrets.

## Volumes

Longhorn backs up every volume to ``cifs://192.168.111.6/longhorn-backups`` each night at 03:00 (``infrastructure/configs/longhorn``, the newest 5 kept). For each volume to bring back, in Longhorn's UI: Backup > the volume > restore its latest backup with **Use Previous Name**, wait for it to finish, then Volume > the restored volume > **Create PV/PVC** with **Use Previous PVC** (the backup knows the PVC's namespace and name). Volumes left out start empty.

| PVC | Namespace | Holds | Restore |
| --- | --- | --- | --- |
| ``data-vaultwarden-0`` | ``vaultwarden`` | The vault itself. | Yes. |
| ``data-authelia-0`` | ``authelia`` | 2FA registrations, consents. Encrypted with ``AUTHELIA_STORAGE_ENCRYPTION_KEY``: Vault's must be the one it was written with. | Yes. |
| ``mealie-data`` | ``mealie`` | Recipes. | Yes. |
| ``overleaf-data``, ``data-mongo-0`` | ``overleaf`` | Projects: their files and history on the first, users and projects in MongoDB on the second. Restore both from the same night. | Yes. |
| ``data-redis-0`` | ``overleaf`` | Overleaf's sessions and edits not yet written to MongoDB (the AOF). | If wanted. |
| ``opencloud-data`` | ``opencloud`` | Files, shares and accounts (its built-in user directory, whose service passwords are Vault's). | Yes. |
| ``data-lldap-0`` | ``lldap`` | Users and groups. Its hourly bootstrap recreates what's in git (``apps/base/lldap/bootstrap``) with Vault's passwords, anything made only in the UI needs the backup. Password hashes depend on ``LLDAP_KEY_SEED``. | Yes. |
| ``advisory-map-vex`` | ``advisory-map`` | Verdicts on the findings, made by hand. Without them every finding is unassessed again. | Yes. |
| ``data-grafana-0`` | ``monitoring`` | Users, preferences, anything made in the UI. Dashboards and data sources are provisioned from git. | If wanted. |
| ``data-victoriametrics-0``, ``data-victorialogs-0`` | ``monitoring`` | Metrics and logs history. | If wanted. |
| ``data-redis-0..2`` | ``redis`` | contentbot's data (the AOF). | If wanted. |
| ``data-rabbitmq-0..2`` | ``rabbitmq`` | Queued messages. Users and permissions are in git. | No. |
| ``vector-aggregator`` | ``vector`` | Its buffer and downloaded geo data and threat intel, fetched again on start. | No. |
| ``advisory-map-data`` | ``advisory-map`` | The advisory feeds, fetched again on start (the CVE List takes a few minutes). | No. |

## Vault's secrets

Under ``labv2/`` (kv v2), what each ExternalSecret reads. Where an ExternalSecret has a comment on top, it says what each key is for and how to make one; a secret made anew needs whatever uses it changed too (a client's password, an OIDC digest).

| Path | Read by | Keys |
| --- | --- | --- |
| ``production/cert-manager`` | The ClusterIssuers (DNS-01) | ``api-token`` (Cloudflare, Zone:DNS:Edit) |
| ``production/longhorn`` | Longhorn's backup target | ``CIFS_USERNAME``, ``CIFS_PASSWORD`` (the NAS user of ``longhorn-backups``) |
| ``production/flux-system`` | Flux's commit statuses | ``token`` (flux-bot's, see [Flux](flux.md#commit-statuses)) |
| ``production/alertmanager`` | Alertmanager | ``HEALTHCHECKS_URL``, ``NTFY_TOPIC`` |
| ``production/authelia`` | Authelia, LLDAP's bootstrap | ``AUTHELIA_JWT_SECRET``, ``AUTHELIA_SESSION_SECRET``, ``AUTHELIA_STORAGE_ENCRYPTION_KEY``, ``AUTHELIA_LDAP_PASSWORD``, ``AUTHELIA_OIDC_HMAC_SECRET``, ``AUTHELIA_OIDC_JWKS_KEY``, ``AUTHELIA_OIDC_GRAFANA_CLIENT_SECRET_DIGEST``, ``AUTHELIA_OIDC_MEALIE_CLIENT_SECRET_DIGEST`` |
| ``production/lldap`` | LLDAP | ``LLDAP_JWT_SECRET``, ``LLDAP_KEY_SEED``, ``LLDAP_ADMIN_PASS``, ``HIREDNOOBS_PASSWORD`` |
| ``production/grafana`` | Grafana | ``GRAFANA_ADMIN_PASS``, ``GRAFANA_OIDC_CLIENT_SECRET`` |
| ``production/mealie`` | Mealie | ``OIDC_CLIENT_SECRET`` |
| ``production/overleaf`` | Overleaf | ``OVERLEAF_SESSION_SECRET``, ``OVERLEAF_INVITE_TOKEN_SECRET`` |
| ``production/opencloud`` | OpenCloud | ``OC_SYSTEM_USER_ID``, ``OC_SERVICE_ACCOUNT_ID``, ``GRAPH_APPLICATION_ID``, ``STORAGE_USERS_MOUNT_ID``, ``OC_JWT_SECRET``, ``OC_TRANSFER_SECRET``, ``OC_URL_SIGNING_SECRET``, ``OC_MACHINE_AUTH_API_KEY``, ``OC_SYSTEM_USER_API_KEY``, ``OC_SERVICE_ACCOUNT_SECRET``, ``IDM_SVC_PASSWORD``, ``IDM_REVASVC_PASSWORD``, ``IDM_IDPSVC_PASSWORD``, ``COLLABORATION_WOPI_SECRET`` |
| ``production/collabora`` | Collabora | ``PROOF_KEY`` |
| ``production/homepage`` | Homepage's widgets | ``HOMEPAGE_VAR_*`` (the ones ``apps/base/homepage/config/services.yaml`` uses) |
| ``production/pihole`` | Pi-hole | ``PIHOLE_WEB_ADMIN_PASS``, ``PIHOLE_API_APP_PWHASH``, ``ABUSECH_AUTH_KEY`` |
| ``production/vector`` | Vector's aggregator, for its threat intel | ``ABUSECH_AUTH_KEY`` |
| ``production/redis`` | Redis, the redis-ca ClusterIssuer | ``REDIS_ADMIN_PASSWORD``, ``REDIS_REPLICA_PASSWORD``, ``REDIS_SENTINEL_PASSWORD``, ``REDIS_EXPORTER_PASSWORD``, ``ca.crt``, ``ca.key`` |
| ``production/rabbitmq`` | RabbitMQ, its Topology Operator, the rabbitmq-ca ClusterIssuer | ``RABBITMQ_DEFAULT_USER``, ``RABBITMQ_DEFAULT_PASS``, ``RABBITMQ_ERLANG_COOKIE``, ``ca.crt``, ``ca.key`` |
| ``production/contentbot`` | contentbot, its Redis and RabbitMQ users | ``CYTUBE_USER``, ``CYTUBE_PASS``, ``REDIS_PASSWORD``, ``RABBITMQ_PASSWORD`` |

Redis' and RabbitMQ's CAs signed the certificates of their clients outside the cluster: a new CA means new certificates for them. ``vsecret`` (tools-bin) sets keys and forces the ExternalSecrets reading them to sync.

## Checks

- ``flux get kustomizations``: all Ready. ``kubectl get externalsecrets -A``: all ``SecretSynced``.
- ``deployment status`` (tools-bin): every pod running, no restarts climbing.
- Logging in through Authelia works (Grafana), Vaultwarden has its vault, Pi-hole answers on ``192.168.111.100``.
- Grafana's Overview fills; vmalert shows no rule errors.
- The next night's Longhorn backup runs (Backup in its UI).
