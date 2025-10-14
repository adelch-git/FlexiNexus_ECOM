# Blue/Green Ontology Deployment

- Maintain two versions under `ontology/{platform}/{version}`
- Use symlink `ontology/{platform}/current` (or `current.version` on Windows) to indicate active version.
- Preheat new version; route a sticky 10% of traffic by client-hash at the ingress level.
- Promote by updating symlink; backend invalidates LLM cache namespace.
- Rollback by switching symlink back.

