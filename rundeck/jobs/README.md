# FORGE jobs

Twelve YAML job definitions: per application host, deploy 1.1.0, deploy faulty
2.0.0, health, diagnose, restart, and rollback to 1.1.0. No schedules or arbitrary
operator-provided script arguments are enabled. Commands run locally on the
control VM and invoke `/opt/forge-ops/scripts/run-job.sh` as the Rundeck service.

Fixed target/release jobs keep the approved operations explicit; they are not a
workaround for a claimed general Rundeck limitation. Updating this set requires
an administrator and review of its executable content.

Follow [Rundeck setup](../../docs/rundeck.md) to install the ACL, create the project,
import the jobs with an API token, and test both successful execution and denial.
