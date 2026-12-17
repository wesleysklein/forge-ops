# Contributing

FORGE is a portfolio lab. Keep changes understandable and limited to lab targets.

1. Explain the operational problem and expected behavior.
2. Add a regression test for changed validation, import, or failure behavior.
3. Run the checks in README.md. Report checks you could not run.
4. For changes to Ansible/Rundeck, rerun the live validation matrix on disposable
   VMs. Unit tests and syntax checks do not replace that evidence.
5. Update setup/runbooks with behavior changes. Never commit credentials, real
   realm files, private keys, unredacted execution logs, or personal inventories.

Do not claim compliance or successful tests without evidence. No open-source
license is currently selected; discuss reuse or contributions with the author.
