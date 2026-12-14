# Logging

How logs get into VictoriaLogs (``apps/base/monitoring``): Vector (``apps/base/vector``) reads or receives them and maps them to ECS fields. Each config file's header has the detail.

## Two Vectors

- **The collectors** (``daemonset.yaml``, ``config/collector/``), one on each node, read that node's own logs.
- **vector-aggregator** (``aggregator.yaml``, ``config/aggregator/``), one pod, receives what other machines send, so the collectors only ever read their own node.

Both load ``config/common/`` with their own side's files and end in the same pipeline (``config/common/pipeline.yaml``), which writes to VictoriaLogs.

## Sources

| Source | Vector | How it arrives | Parsed by |
| --- | --- | --- | --- |
| Every pod's log lines, with their namespace, pod, container and labels | collectors | read from ``/var/log/pods`` | ``config/collector/pods.yaml``, then an app's own file or ``generic.yaml`` |
| kube-apiserver's audit log (``kubernetes.audit``), what's audited set by iac-homelab's ``terraform/modules/talos-cluster/audit-policy.yaml`` | collectors on the control planes | read from ``/var/log/audit/kube`` | ``config/collector/kubernetes-audit.yaml`` |
| Kubernetes events | collectors | ``kubectl``'s watch (``apps/base/kubectl``), as pod lines | ``config/collector/kubernetes-events.yaml`` |
| The nodes' own Talos logs and the kernel's audit records | collectors | sent by Talos to the ``talos-logs`` Service (``service.yaml``), local to each node | ``config/collector/talos.yaml``, ``talos-audit.yaml`` |
| The LAN's syslog | aggregator | relayed by rsyslog (``apps/base/rsyslog``) to the ``syslog`` Service | ``config/aggregator/syslog.yaml`` |
| The Proxmox hosts' journals | aggregator | through rsyslog, like the syslog | ``config/aggregator/journald.yaml`` |
| The prx-999 VMs' journals | aggregator | sent by their own Vector (iac-homelab's ``vector`` role) through the Gateway (``journald-route.yaml``) | ``config/aggregator/journald.yaml`` |
| Envoy's access log | collectors, then aggregator | parsed by the collectors (``config/collector/envoy.yaml``), handed over through the ``collectors`` Service | ``config/aggregator/collectors.yaml`` |

## Enrichment

The aggregator adds two things to the lines it handles, before the common pipeline:

- **Where public addresses are** (``config/aggregator/geo.yaml``): DB-IP's City and ASN Lite, fetched by ``scripts/geodata.sh``.
- **What's known-bad** (``config/aggregator/threat-intel.yaml``): abuse.ch's ThreatFox and URLhaus (with the account's key, ``ABUSECH_AUTH_KEY`` in Vault's ``production/vector``), and Spamhaus's DROP, fetched by ``scripts/threatintel.py``.

Both are fetched when the aggregator starts and every 6 hours after that, and Vector reloads them in place. The security detections on these logs are vmalert-logs' rules (``apps/base/monitoring/vmalert-logs/rules/``).

## Field names

Every line's fields have ECS names (https://www.elastic.co/guide/en/ecs/current/), written as flat dotted keys so they can't clash with an app's own field of the same top-level name (the same field in VictoriaLogs either way). ``config/common/pipeline.yaml`` sets the common ones:

| Field | What |
| --- | --- |
| ``event.dataset`` | Which source: its own name (``envoy.access``, ...) or ``<namespace>.<container>`` |
| ``event.provider`` | What wrote it: the dataset's first part (``envoy``, ...) or the image's name (``source-controller``, ...), else the container's |
| ``host.hostname`` | The node's hostname (its name): the pod's, or for a Kubernetes event the node it happened on (none for a cluster-wide one) |
| ``host.name`` | The node's FQDN, ``<hostname>.<NODE_DOMAIN>`` (``daemonset.yaml``, ``aggregator.yaml``) |
| ``log.level`` | The app's level as ``debug``, ``info``, ``notice``, ``warning``, ``error`` or ``critical`` |
| ``event.kind`` | ``event``, ``alert`` (Falco's), or ``pipeline_error``: a line Vector couldn't parse (``error.type`` ``remap_error`` or ``format_mismatch``, ``error.message`` why), kept as it is |
| ``tags`` | ``generic`` added for a line without a parser of its own |
| ``related.ip``, ``related.user`` | Every address and user the event names |
| ``event.ingested`` | When it left for VictoriaLogs (minus ``_time``: how long the line took) |

The stream fields are ``event.dataset``, ``event.kind``, ``host.name``, ``kubernetes.namespace``, ``kubernetes.pod.name`` and ``kubernetes.container.name``.

- Each source with an Elastic integration (Envoy, Falco, the audit log) is mapped as it maps it, unless noted. The level is the exception: ``log.level`` is always one vocabulary.
- A source's own field that has an ECS field is dropped once it's been moved (Envoy's ``downstream_remote_address``, ``:authority``, ...; Authelia's ``remote_ip``; Falco's rule, priority and output fields with an ECS home; the audit event's verb, ``requestURI``, ...; a JSON line's level, logger, error and zap's caller). A value that doesn't parse stays where it was.
- A field with no ECS field is a custom field: capitalised under a generic concept (Envoy's response flags as ``Proxy.ResponseFlags``, the audit event's stage as ``Orchestrator.Audit.Stage``, ...), as ECS recommends: ECS names are lower case, so these can't clash with a future ECS field. Maps that are a source's own data (Falco's leftover output fields under ``Sensor.Fields``, the audit event's request and response bodies and annotations) keep their keys.

## Tests

``apps/base/vector/tests/`` has unit tests for each source, a file per source under the side that parses it. CI runs them when ``apps/base/vector/`` changes. ``tests/README.md`` says how to run them locally.
