# Publishing FORGE

The repository is prepared for a public **portfolio lab**. The validation document
records the remaining live checks; do not describe it as production-ready or fully
verified until those pass.

1. Review `git diff` and `git status`; keep local inventory, tokens, keys, realm
   files and raw logs out of the commit. The previous history uses a GitHub
   noreply author address. Git ignore patterns are safeguards, not a secret audit.
2. Run the full checks where dependencies and VMs are available. Preserve accurate
   validation status if you publish before the live checks are complete.
3. Commit the intended source and docs locally. Create an empty GitHub repository
   named `forge-ops` and add its actual URL as `origin`. Do not overwrite another
   remote or publish unrelated project files.
4. Push the branch. Confirm the **Validate FORGE** Actions workflow runs and passes.
5. Pin the repository to your profile; add a short deployment/failure/recovery
   recording when the live matrix is complete.

Suggested repository description:

> Linux operations lab with Ansible, Rundeck, Python, and Bash: versioned deployment,
> health checks, diagnostics, explicit rollback, and operator access controls.

Suggested topics: `ansible`, `rundeck`, `linux`, `automation`, `devops`, `python`,
`portfolio`.

No license has been selected on the author's behalf. A public repository can be
viewed without granting an open-source reuse license. Choose a license explicitly
if you want others to reuse the code under defined terms.
