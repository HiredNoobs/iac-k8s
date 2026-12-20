// Initiates MongoDB's replica set (one member; Overleaf requires a replica set) if it isn't yet,
// then waits until the member is the primary. Run before every Overleaf start (deployment.yaml).
try {
  rs.status()
} catch (error) {
  if (error.codeName !== 'NotYetInitialized') throw error
  rs.initiate({
    _id: 'overleaf',
    members: [{ _id: 0, host: 'mongo-0.mongo.overleaf.svc.cluster.local:27017' }],
  })
}
while (!db.hello().isWritablePrimary) sleep(1000)
