# What the charts' roles allow

Every role of the Helm charts on master, with their patches, and whom the chart gives it to. Written after each merge by `.forgejo/workflows/chart-rbac.yml`: this branch's history is every change.

## cert-manager/cert-manager

### ClusterRole cert-manager-cainjector

```
given to: ServiceAccount cert-manager/cert-manager-cainjector
get, create, update, patch: events
get, list, watch: secrets
get, list, watch, update, patch: mutatingwebhookconfigurations, validatingwebhookconfigurations (admissionregistration.k8s.io)
get, list, watch, update, patch: customresourcedefinitions (apiextensions.k8s.io)
get, list, watch, update, patch: apiservices (apiregistration.k8s.io)
get, list, watch: certificates (cert-manager.io)
```

### ClusterRole cert-manager-controller-approve:cert-manager-io

```
given to: ServiceAccount cert-manager/cert-manager
approve: signers (cert-manager.io) named clusterissuers.cert-manager.io/*
approve: signers (cert-manager.io) named issuers.cert-manager.io/*
```

### ClusterRole cert-manager-controller-certificates

```
given to: ServiceAccount cert-manager/cert-manager
create, patch: events
get, list, watch, create, update, patch, delete: secrets
get, list, watch, create, delete: orders (acme.cert-manager.io)
get, list, watch, update, patch: certificaterequests, certificates (cert-manager.io)
update: certificaterequests/finalizers, certificates/finalizers (cert-manager.io)
update, patch: certificaterequests/status, certificates/status (cert-manager.io)
get, list, watch: clusterissuers, issuers (cert-manager.io)
```

### ClusterRole cert-manager-controller-certificatesigningrequests

```
given to: ServiceAccount cert-manager/cert-manager
create: subjectaccessreviews (authorization.k8s.io)
get, list, watch, update: certificatesigningrequests (certificates.k8s.io)
update, patch: certificatesigningrequests/status (certificates.k8s.io)
sign: signers (certificates.k8s.io) named clusterissuers.cert-manager.io/*
sign: signers (certificates.k8s.io) named issuers.cert-manager.io/*
```

### ClusterRole cert-manager-controller-challenges

```
given to: ServiceAccount cert-manager/cert-manager
create, patch: events
get, list, watch: pods, secrets, services
get, list, watch, update, patch: challenges (acme.cert-manager.io)
update: challenges/finalizers (acme.cert-manager.io)
update, patch: challenges/status (acme.cert-manager.io)
get, list, watch: clusterissuers, issuers (cert-manager.io)
get, list, watch: httproutes (gateway.networking.k8s.io)
get, list, watch: ingresses (networking.k8s.io)
```

### ClusterRole cert-manager-controller-clusterissuers

```
given to: ServiceAccount cert-manager/cert-manager
create, patch: events
get, list, watch, create, update, delete: secrets
get, list, watch, update, patch: clusterissuers (cert-manager.io)
update, patch: clusterissuers/status (cert-manager.io)
```

### ClusterRole cert-manager-controller-ingress-shim

```
given to: ServiceAccount cert-manager/cert-manager
create, patch: events
get, list, watch, create, update, delete: certificaterequests, certificates (cert-manager.io)
get, list, watch: clusterissuers, issuers (cert-manager.io)
get, list, watch: gateways, httproutes, listenersets (gateway.networking.k8s.io)
update: gateways/finalizers, httproutes/finalizers, listenersets/finalizers (gateway.networking.k8s.io)
get, list, watch: ingresses (networking.k8s.io)
update: ingresses/finalizers (networking.k8s.io)
```

### ClusterRole cert-manager-controller-issuers

```
given to: ServiceAccount cert-manager/cert-manager
create, patch: events
get, list, watch, create, update, delete: secrets
get, list, watch, update, patch: issuers (cert-manager.io)
update, patch: issuers/status (cert-manager.io)
```

### ClusterRole cert-manager-controller-orders

```
given to: ServiceAccount cert-manager/cert-manager
create, patch: events
get, list, watch: secrets
get, list, watch, create, delete: challenges (acme.cert-manager.io)
get, list, watch, update, patch: orders (acme.cert-manager.io)
update: orders/finalizers (acme.cert-manager.io)
update, patch: orders/status (acme.cert-manager.io)
get, list, watch: clusterissuers, issuers (cert-manager.io)
update: clusterissuers/finalizers, issuers/finalizers (cert-manager.io)
```

### ClusterRole cert-manager-edit

```
given to: nobody
update, patch, delete, deletecollection: challenges (acme.cert-manager.io)
delete, deletecollection: orders (acme.cert-manager.io)
create, update, patch, delete, deletecollection: certificaterequests, certificates, issuers (cert-manager.io)
update: certificates/status (cert-manager.io)
```

### ClusterRole cert-manager-view

```
given to: nobody
get, list, watch: challenges, orders (acme.cert-manager.io)
get, list, watch: certificaterequests, certificates, issuers (cert-manager.io)
```

### ClusterRole cert-manager-webhook:subjectaccessreviews

```
given to: ServiceAccount cert-manager/cert-manager-webhook
create: subjectaccessreviews (authorization.k8s.io)
```

### ClusterRoleBinding cert-manager-cainjector

```
ClusterRole cert-manager-cainjector: ServiceAccount cert-manager/cert-manager-cainjector
```

### ClusterRoleBinding cert-manager-controller-approve:cert-manager-io

```
ClusterRole cert-manager-controller-approve:cert-manager-io: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-certificates

```
ClusterRole cert-manager-controller-certificates: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-certificatesigningrequests

```
ClusterRole cert-manager-controller-certificatesigningrequests: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-challenges

```
ClusterRole cert-manager-controller-challenges: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-clusterissuers

```
ClusterRole cert-manager-controller-clusterissuers: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-ingress-shim

```
ClusterRole cert-manager-controller-ingress-shim: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-issuers

```
ClusterRole cert-manager-controller-issuers: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-controller-orders

```
ClusterRole cert-manager-controller-orders: ServiceAccount cert-manager/cert-manager
```

### ClusterRoleBinding cert-manager-webhook:subjectaccessreviews

```
ClusterRole cert-manager-webhook:subjectaccessreviews: ServiceAccount cert-manager/cert-manager-webhook
```

### Role cert-manager/cert-manager-cainjector:leaderelection

```
given to: ServiceAccount cert-manager/cert-manager-cainjector
create: leases (coordination.k8s.io)
get, update, patch: leases (coordination.k8s.io) named cert-manager-cainjector-leader-election
```

### Role cert-manager/cert-manager-webhook:dynamic-serving

```
given to: ServiceAccount cert-manager/cert-manager-webhook
create: secrets
get, list, watch, update: secrets named cert-manager-webhook-ca
```

### Role cert-manager/cert-manager:leaderelection

```
given to: ServiceAccount cert-manager/cert-manager
create: leases (coordination.k8s.io)
get, update, patch: leases (coordination.k8s.io) named cert-manager-controller
```

### RoleBinding cert-manager/cert-manager-cainjector:leaderelection

```
Role cert-manager-cainjector:leaderelection: ServiceAccount cert-manager/cert-manager-cainjector
```

### RoleBinding cert-manager/cert-manager-webhook:dynamic-serving

```
Role cert-manager-webhook:dynamic-serving: ServiceAccount cert-manager/cert-manager-webhook
```

### RoleBinding cert-manager/cert-manager:leaderelection

```
Role cert-manager:leaderelection: ServiceAccount cert-manager/cert-manager
```

## envoy-gateway/envoy-gateway

### ClusterRole envoy-gateway-gateway-helm-envoy-gateway-role

```
given to: ServiceAccount envoy-gateway/envoy-gateway
get, list, watch: namespaces, nodes
get, list, watch, update, patch: gatewayclasses (gateway.networking.k8s.io)
update: gatewayclasses/status (gateway.networking.k8s.io)
get, list, watch: serviceimports (multicluster.x-k8s.io)
```

### ClusterRoleBinding envoy-gateway-gateway-helm-envoy-gateway-rolebinding

```
ClusterRole envoy-gateway-gateway-helm-envoy-gateway-role: ServiceAccount envoy-gateway/envoy-gateway
```

### Role envoy-gateway-gateway-helm-envoy-gateway-role

```
given to: ServiceAccount envoy-gateway/envoy-gateway
get, list, watch: configmaps, secrets, services
get, list, watch: daemonsets, deployments (apps)
get, list, watch: endpointslices (discovery.k8s.io)
get, list, watch: backends, backendtrafficpolicies, clienttrafficpolicies, envoyextensionpolicies, envoypatchpolicies, envoyproxies, httproutefilters, securitypolicies (gateway.envoyproxy.io)
update: backends/status, backendtrafficpolicies/status, clienttrafficpolicies/status, envoyextensionpolicies/status, envoypatchpolicies/status, envoyproxies/status, securitypolicies/status (gateway.envoyproxy.io)
get, list, watch: backendtlspolicies, gateways, grpcroutes, httproutes, listenersets, referencegrants, tcproutes, tlsroutes, udproutes (gateway.networking.k8s.io)
update: backendtlspolicies/status, gateways/status, grpcroutes/status, httproutes/status, listenersets/status, tcproutes/status, tlsroutes/status, udproutes/status (gateway.networking.k8s.io)
```

### Role envoy-gateway/envoy-gateway-gateway-helm-certgen

```
given to: ServiceAccount envoy-gateway/envoy-gateway-gateway-helm-certgen
get, create, update: secrets
```

### Role envoy-gateway/envoy-gateway-gateway-helm-infra-manager

```
given to: ServiceAccount envoy-gateway/envoy-gateway
get, list, watch, create, patch, delete, deletecollection: configmaps, serviceaccounts, services
get, list, watch: secrets
get, list, watch, create, patch, delete, deletecollection: daemonsets, deployments (apps)
get, list, watch, create, patch, delete, deletecollection: horizontalpodautoscalers (autoscaling)
get, list, watch: clustertrustbundles (certificates.k8s.io)
get, list, watch: endpointslices (discovery.k8s.io)
get, list, watch, create, patch, delete, deletecollection: poddisruptionbudgets (policy)
```

### Role envoy-gateway/envoy-gateway-gateway-helm-leader-election-role

```
given to: ServiceAccount envoy-gateway/envoy-gateway
get, list, watch, create, update, patch, delete: configmaps
create, patch: events
get, list, watch, create, update, patch, delete: leases (coordination.k8s.io)
```

### RoleBinding envoy-gateway-gateway-helm-envoy-gateway-rolebinding

```
Role envoy-gateway-gateway-helm-envoy-gateway-role: ServiceAccount envoy-gateway/envoy-gateway
```

### RoleBinding envoy-gateway/envoy-gateway-gateway-helm-certgen

```
Role envoy-gateway-gateway-helm-certgen: ServiceAccount envoy-gateway/envoy-gateway-gateway-helm-certgen
```

### RoleBinding envoy-gateway/envoy-gateway-gateway-helm-infra-manager

```
Role envoy-gateway-gateway-helm-infra-manager: ServiceAccount envoy-gateway/envoy-gateway
```

### RoleBinding envoy-gateway/envoy-gateway-gateway-helm-leader-election-rolebinding

```
Role envoy-gateway-gateway-helm-leader-election-role: ServiceAccount envoy-gateway/envoy-gateway
```

## external-secrets/external-secrets

### ClusterRole external-secrets-controller

```
given to: ServiceAccount external-secrets/external-secrets
get, list, watch: configmaps, namespaces, serviceaccounts
create, patch: events
get, list, watch, create, update, patch, delete: secrets
get, list, watch, update, patch: clustersecretstores, externalsecrets, secretstores (external-secrets.io)
get, update, patch: clustersecretstores/finalizers, clustersecretstores/status, externalsecrets/finalizers, externalsecrets/status, secretstores/finalizers, secretstores/status (external-secrets.io)
get, list, watch: acraccesstokens, beyondtrustworkloadcredentialsdynamicsecrets, cloudsmithaccesstokens, ecrauthorizationtokens, fakes, gcraccesstokens, githubaccesstokens, gitlabdeploytokens, grafanas, mfas, passwords, quayaccesstokens, sshkeys, stssessiontokens, uuids, vaultdynamicsecrets, webhooks (generators.external-secrets.io)
get, list, watch, create, update, patch, delete, deletecollection: generatorstates (generators.external-secrets.io)
```

### ClusterRole external-secrets-edit

```
given to: nobody
create, update, patch, delete, deletecollection: externalsecrets (external-secrets.io)
```

### ClusterRole external-secrets-platform-admin

```
given to: nobody
get, list, watch, create, update, patch, delete, deletecollection: clustersecretstores, secretstores (external-secrets.io)
get, list, watch, create, update, patch, delete, deletecollection: acraccesstokens, beyondtrustworkloadcredentialsdynamicsecrets, cloudsmithaccesstokens, ecrauthorizationtokens, fakes, gcraccesstokens, githubaccesstokens, gitlabdeploytokens, grafanas, mfas, passwords, quayaccesstokens, sshkeys, stssessiontokens, uuids, vaultdynamicsecrets, webhooks (generators.external-secrets.io)
get, list, watch, patch, delete: generatorstates (generators.external-secrets.io)
```

### ClusterRole external-secrets-servicebindings

```
given to: nobody
get, list, watch: externalsecrets (external-secrets.io)
```

### ClusterRole external-secrets-view

```
given to: nobody
get, list, watch: clustersecretstores, externalsecrets, secretstores (external-secrets.io)
get, list, watch: acraccesstokens, beyondtrustworkloadcredentialsdynamicsecrets, cloudsmithaccesstokens, ecrauthorizationtokens, fakes, gcraccesstokens, generatorstates, githubaccesstokens, gitlabdeploytokens, grafanas, mfas, passwords, quayaccesstokens, sshkeys, stssessiontokens, uuids, vaultdynamicsecrets, webhooks (generators.external-secrets.io)
```

### ClusterRoleBinding external-secrets-auth-delegator

```
ClusterRole system:auth-delegator: ServiceAccount external-secrets/external-secrets
```

### ClusterRoleBinding external-secrets-controller

```
ClusterRole external-secrets-controller: ServiceAccount external-secrets/external-secrets
```

### Role external-secrets/external-secrets-leaderelection

```
given to: ServiceAccount external-secrets/external-secrets
create: configmaps
get, update, patch: configmaps named external-secrets-controller
get, create, update, patch: leases (coordination.k8s.io)
```

### RoleBinding external-secrets/external-secrets-leaderelection

```
Role external-secrets-leaderelection: ServiceAccount external-secrets/external-secrets
```

## falco/falco

## kube-system/cilium

### ClusterRole cilium

```
given to: ServiceAccount kube-system/cilium
get, list, watch: namespaces, nodes, pods, services
get, list, watch: customresourcedefinitions (apiextensions.k8s.io)
list, watch: ciliumbgpadvertisements, ciliumbgpnodeconfigs, ciliumbgppeerconfigs, ciliumcidrgroups, ciliumclusterwideenvoyconfigs, ciliumclusterwidenetworkpolicies, ciliumdatapathplugins, ciliumegressgatewaypolicies, ciliumendpointslices, ciliumenvoyconfigs, ciliuml2announcementpolicies, ciliumloadbalancerippools, ciliumlocalredirectpolicies, ciliumnetworkpolicies, ciliumnodeconfigs, ciliumpodippools (cilium.io)
patch: ciliumbgpnodeconfigs/status, ciliumendpoints/status, ciliuml2announcementpolicies/status (cilium.io)
get, list, watch, create, patch, delete: ciliumendpoints (cilium.io)
list, watch, create, update: ciliumidentities (cilium.io)
get, list, watch, create, update: ciliumnodes (cilium.io)
get, update: ciliumnodes/status (cilium.io)
get, list, watch: endpointslices (discovery.k8s.io)
get, list, watch: networkpolicies (networking.k8s.io)
```

### ClusterRole cilium-operator

```
given to: ServiceAccount kube-system/cilium-operator
patch: configmaps named cilium-config
get, list, watch: namespaces, secrets, serviceaccounts, services
list, watch, patch: nodes
patch: nodes/status
get, list, watch, delete: pods
update, patch: services/status
get, list, watch, create: customresourcedefinitions (apiextensions.k8s.io)
update: customresourcedefinitions, customresourcedefinitions/status (apiextensions.k8s.io) named ciliumbgpadvertisements.cilium.io
update: customresourcedefinitions, customresourcedefinitions/status (apiextensions.k8s.io) named ciliumbgpclusterconfigs.cilium.io
update: customresourcedefinitions, customresourcedefinitions/status (apiextensions.k8s.io) named ciliumbgpnodeconfigoverrides.cilium.io
update: customresourcedefinitions, customresourcedefinitions/status (apiextensions.k8s.io) named ciliumbgpnodeconfigs.cilium.io
update: customresourcedefinitions, customresourcedefinitions/status (apiextensions.k8s.io) named ciliumbgppeerconfigs.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumcidrgroups.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumclusterwideenvoyconfigs.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumclusterwidenetworkpolicies.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumdatapathplugins.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumegressgatewaypolicies.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumendpoints.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumendpointslices.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumenvoyconfigs.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumgatewayclassconfigs.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumidentities.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliuml2announcementpolicies.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumloadbalancerippools.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumlocalredirectpolicies.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumnetworkpolicies.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumnodeconfigs.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumnodes.cilium.io
update: customresourcedefinitions (apiextensions.k8s.io) named ciliumpodippools.cilium.io
get, list, watch, create, update, patch, delete: ciliumbgpadvertisements, ciliumbgpclusterconfigs, ciliumbgpnodeconfigoverrides, ciliumbgpnodeconfigs, ciliumbgppeerconfigs, ciliumcidrgroups, ciliumenvoyconfigs (cilium.io)
update: ciliumbgpclusterconfigs/status, ciliumbgppeerconfigs/status, ciliumnodes/status (cilium.io)
get, list, watch, create, update, patch, deletecollection: ciliumclusterwidenetworkpolicies, ciliumnetworkpolicies (cilium.io)
update, patch: ciliumclusterwidenetworkpolicies/status, ciliumnetworkpolicies/status (cilium.io)
get, list, watch: ciliumdatapathplugins, ciliumloadbalancerippools (cilium.io)
list, watch, delete: ciliumendpoints (cilium.io)
get, list, watch, create, update, patch, delete, deletecollection: ciliumendpointslices (cilium.io)
list, watch, update, delete: ciliumidentities (cilium.io)
patch: ciliumloadbalancerippools/status (cilium.io)
get, list, watch, create, update, delete: ciliumnodes (cilium.io)
get, list, watch, create: ciliumpodippools (cilium.io)
get, create, update: leases (coordination.k8s.io)
get, list, watch: endpointslices (discovery.k8s.io)
```

### ClusterRoleBinding cilium

```
ClusterRole cilium: ServiceAccount kube-system/cilium
```

### ClusterRoleBinding cilium-operator

```
ClusterRole cilium-operator: ServiceAccount kube-system/cilium-operator
```

### Role cilium-secrets/cilium-operator-tlsinterception-secrets

```
given to: ServiceAccount kube-system/cilium-operator
create, update, patch, delete: secrets
```

### Role cilium-secrets/cilium-tlsinterception-secrets

```
given to: ServiceAccount kube-system/cilium
get, list, watch: secrets
```

### Role kube-system/cilium-config-agent

```
given to: ServiceAccount kube-system/cilium
get, list, watch: configmaps
```

### Role kube-system/cilium-operator-ztunnel

```
given to: ServiceAccount kube-system/cilium-operator
get, list, watch: serviceaccounts
get, list, watch, create, delete: daemonsets (apps)
```

### RoleBinding cilium-secrets/cilium-operator-tlsinterception-secrets

```
Role cilium-operator-tlsinterception-secrets: ServiceAccount kube-system/cilium-operator
```

### RoleBinding cilium-secrets/cilium-tlsinterception-secrets

```
Role cilium-tlsinterception-secrets: ServiceAccount kube-system/cilium
```

### RoleBinding kube-system/cilium-config-agent

```
Role cilium-config-agent: ServiceAccount kube-system/cilium
```

### RoleBinding kube-system/cilium-operator-ztunnel

```
Role cilium-operator-ztunnel: ServiceAccount kube-system/cilium-operator
```

## kube-vip/kube-vip

### ClusterRole kube-vip

```
given to: ServiceAccount kube-vip/kube-vip
get, list, watch, update: services
update: services/status
get, list, create, update: leases (coordination.k8s.io)
watch: endpointslices (discovery.k8s.io)
```

### ClusterRoleBinding kube-vip

```
ClusterRole kube-vip: ServiceAccount kube-vip/kube-vip
```

## longhorn-system/longhorn

### ClusterRole longhorn-csi-role

```
given to: ServiceAccount longhorn-system/longhorn-csi-service-account
create, patch: events
list, watch: nodes
get, list, watch, update: persistentvolumeclaims
patch: persistentvolumeclaims/status
get, list, watch, create, patch, delete: persistentvolumes
list, watch: volumesnapshotclasses (snapshot.storage.k8s.io)
get, list, watch, patch: volumesnapshotcontents (snapshot.storage.k8s.io)
update, patch: volumesnapshotcontents/status (snapshot.storage.k8s.io)
get, list, watch, update: volumesnapshots (snapshot.storage.k8s.io)
list, watch: csinodes, storageclasses (storage.k8s.io)
list, watch, patch: volumeattachments (storage.k8s.io)
patch: volumeattachments/status (storage.k8s.io)
```

### ClusterRole longhorn-role

```
given to: ServiceAccount longhorn-system/longhorn-service-account
get, list, watch: configmaps, endpoints, nodes, pods/log, serviceaccounts, services
*: events, persistentvolumeclaims, persistentvolumeclaims/status, persistentvolumes
get, list: namespaces
get, list, watch, delete, deletecollection: pods
get, list, create, patch, delete: mutatingwebhookconfigurations, validatingwebhookconfigurations (admissionregistration.k8s.io)
get, list, watch: customresourcedefinitions (apiextensions.k8s.io)
list, watch: apiservices (apiregistration.k8s.io)
get, list, watch: daemonsets, deployments, replicasets, statefulsets (apps)
get, list, watch: cronjobs, jobs (batch)
get, list, watch: leases (coordination.k8s.io)
get, list, watch: endpointslices (discovery.k8s.io)
*: volumegroupsnapshotclasses, volumegroupsnapshotcontents, volumegroupsnapshotcontents/status, volumegroupsnapshots (groupsnapshot.storage.k8s.io)
*: backingimagedatasources, backingimagedatasources/status, backingimagemanagers, backingimagemanagers/status, backingimages, backingimages/status, backupbackingimages, backupbackingimages/status, backups, backups/status, backuptargets, backuptargets/status, backupvolumes, backupvolumes/status, enginefrontends, enginefrontends/status, engineimages, engineimages/status, engines, engines/status, instancemanagers, instancemanagers/status, instancemanagerupgradecontrols, instancemanagerupgradecontrols/status, instancemanagerupgrades, instancemanagerupgrades/status, nodes, nodes/status, orphans, orphans/status, recurringjobs, recurringjobs/status, replicas, replicas/status, settings, settings/status, shardgroups, shardgroups/status, shards, shards/status, sharemanagers, sharemanagers/status, snapshotgroups, snapshotgroups/status, snapshots, snapshots/status, supportbundles, supportbundles/status, systembackups, systembackups/status, systemrestores, systemrestores/status, volumeattachments, volumeattachments/status, volumes, volumes/status (longhorn.io)
get, list: nodes, pods (metrics.k8s.io)
get, list, watch: poddisruptionbudgets (policy)
get, list, watch: clusterrolebindings, clusterroles, rolebindings, roles (rbac.authorization.k8s.io)
list, watch: priorityclasses (scheduling.k8s.io)
*: volumesnapshotclasses, volumesnapshotcontents, volumesnapshotcontents/status, volumesnapshots (snapshot.storage.k8s.io)
*: csidrivers, csinodes, csistoragecapacities, storageclasses, volumeattachments, volumeattachments/status, volumeattributesclasses (storage.k8s.io)
```

### ClusterRoleBinding longhorn-bind

```
ClusterRole longhorn-role: ServiceAccount longhorn-system/longhorn-service-account
```

### ClusterRoleBinding longhorn-csi-bind

```
ClusterRole longhorn-csi-role: ServiceAccount longhorn-system/longhorn-csi-service-account
```

### Role longhorn-system/longhorn

```
given to: ServiceAccount longhorn-system/longhorn-service-account
*: configmaps, endpoints, events, persistentvolumeclaims, persistentvolumeclaims/status, pods, pods/log, secrets, serviceaccounts, services
*: daemonsets, deployments, replicasets, statefulsets (apps)
*: cronjobs, jobs (batch)
*: leases (coordination.k8s.io)
*: endpointslices (discovery.k8s.io)
*: poddisruptionbudgets (policy)
get, list, watch: rolebindings, roles (rbac.authorization.k8s.io)
```

### Role longhorn-system/longhorn-csi-role

```
given to: ServiceAccount longhorn-system/longhorn-csi-service-account
get: pods
get: replicasets (apps)
create: leases (coordination.k8s.io)
get, update: leases (coordination.k8s.io) named driver-longhorn-io
get, update: leases (coordination.k8s.io) named external-attacher-leader-driver-longhorn-io
get, update: leases (coordination.k8s.io) named external-resizer-driver-longhorn-io
get, update: leases (coordination.k8s.io) named external-snapshotter-leader-driver-longhorn-io
list, watch, create, update, delete: csistoragecapacities (storage.k8s.io)
```

### RoleBinding longhorn-system/longhorn

```
Role longhorn: ServiceAccount longhorn-system/longhorn-service-account
```

### RoleBinding longhorn-system/longhorn-csi-bind

```
Role longhorn-csi-role: ServiceAccount longhorn-system/longhorn-csi-service-account
```

## metrics-server/metrics-server

### ClusterRole system:metrics-server

```
given to: ServiceAccount metrics-server/metrics-server
get, list, watch: configmaps, namespaces, nodes, pods
get: nodes/metrics
```

### ClusterRole system:metrics-server-aggregated-reader

```
part of: ClusterRole admin, ClusterRole edit, ClusterRole view
get, list, watch: nodes, pods (metrics.k8s.io)
```

### ClusterRoleBinding metrics-server:system:auth-delegator

```
ClusterRole system:auth-delegator: ServiceAccount metrics-server/metrics-server
```

### ClusterRoleBinding system:metrics-server

```
ClusterRole system:metrics-server: ServiceAccount metrics-server/metrics-server
```

### RoleBinding kube-system/metrics-server-auth-reader

```
Role extension-apiserver-authentication-reader: ServiceAccount metrics-server/metrics-server
```

## monitoring/blackbox-exporter

## monitoring/kube-state-metrics

### ClusterRole kube-state-metrics

```
given to: ServiceAccount monitoring/kube-state-metrics
list, watch: limitranges, namespaces, nodes, persistentvolumeclaims, persistentvolumes, pods, replicationcontrollers, resourcequotas, services
list, watch: mutatingwebhookconfigurations, validatingwebhookconfigurations (admissionregistration.k8s.io)
list, watch: customresourcedefinitions (apiextensions.k8s.io)
list, watch: daemonsets, deployments, replicasets, statefulsets (apps)
list, watch: horizontalpodautoscalers (autoscaling)
list, watch: cronjobs, jobs (batch)
list, watch: certificatesigningrequests (certificates.k8s.io)
list, watch: leases (coordination.k8s.io)
list, watch: endpointslices (discovery.k8s.io)
list, watch: * (helm.toolkit.fluxcd.io)
list, watch: * (kustomize.toolkit.fluxcd.io)
list, watch: ingresses, networkpolicies (networking.k8s.io)
list, watch: poddisruptionbudgets (policy)
list, watch: * (source.toolkit.fluxcd.io)
list, watch: storageclasses, volumeattachments (storage.k8s.io)
```

### ClusterRoleBinding kube-state-metrics

```
ClusterRole kube-state-metrics: ServiceAccount monitoring/kube-state-metrics
```

## reloader/reloader

### Role reloader-reloader-role

```
given to: ServiceAccount reloader/reloader-reloader
get, list, watch: configmaps, secrets
create, patch: events
get, list, update, patch: daemonsets, deployments, statefulsets (apps)
get, list: cronjobs (batch)
get, list, create, delete: jobs (batch)
```

### Role reloader/reloader-reloader-metadata-role

```
given to: ServiceAccount reloader/reloader-reloader
get, list, watch, create, update: configmaps
```

### RoleBinding reloader-reloader-role-binding

```
Role reloader-reloader-role: ServiceAccount reloader/reloader-reloader
```

### RoleBinding reloader/reloader-reloader-metadata-role-binding

```
Role reloader-reloader-metadata-role: ServiceAccount reloader/reloader-reloader
```
