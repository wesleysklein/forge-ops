# Architecture and design decisions

The control VM runs Rundeck and Ansible. Two application VMs run a FastAPI service
under systemd. Application source is stored in numbered release directories,
with a separate virtual environment per release and a `current` symlink.

Rundeck's twelve fixed jobs invoke `scripts/run-job.sh`, which validates action,
argument count, target membership, release syntax/manifest, and rollback eligibility
before invoking the shared playbooks. There is no separate UI-specific deployment
implementation. Fixed jobs keep the small lab's allowed operations visible.

Deployments make desired state changes and then check HTTP health and the running
version. Failed releases are not silently declared successful; operators use a
separate rollback action. A rollback redeploys a chosen healthy release and runs
the same gate. It does not preserve uptime during the transition.

The Python app is intentionally small so the project concentrates on operations.
The two release copies make the healthy and faulty artifacts easy to inspect.
Runtime dependencies use pinned direct versions; OS packages and transitive Python
dependencies still depend on repositories at installation time. This is procedural
reproducibility, not a hermetic build or a fully locked supply chain.

Rundeck controls an administrative deployment key, while the application account
cannot write deployment directories. Operator permissions constrain the UI/API,
not root access on the control VM. See [security](security.md) for the boundaries.

Future work should follow observed needs: an actual fresh-install recording,
Windows automation, or a separate OpenShift deployment lab. None is claimed here.
