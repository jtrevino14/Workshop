# AAP Capstone: From Deployment to Self-Healing

A complete, source-controlled lab for Red Hat Ansible Automation Platform 2.6,
GitLab CI, and two managed RHEL 9 nodes. The participants start with an installed
but unconfigured AAP platform; they build the AAP objects rather than install AAP.
No Kafka, Prometheus, or additional monitoring server is needed. Mattermost is optional.

## 1. Prerequisites

- One AAP 2.6 environment with Automation Execution and Automation Decisions enabled.
- Two isolated RHEL 9 lab hosts, `node01` and `node02`, with SSH, sudo, package repositories,
  and Python. The AAP execution environment must resolve/reach both nodes on SSH.
- A GitLab repository with a runner (Python container support and access to Python
  packages for CI). AAP must reach the Git repository. The runner needs access to
  the AAP gateway only for API mode. Default branch is assumed to be `main` in the UI examples.
- A supported execution environment and decision environment with `ansible.eda.webhook`
  and Event Stream support. AAP permissions to create the required Controller and EDA objects.
- `node01` must reach `node02` on TCP 80 and the AAP Event Stream HTTPS URL; allow HTTP
  through the lab firewall where necessary. A browser must be able to reach the hosts
  if showing the pages directly. Install the lab CA in trust stores as needed.
- Start with dedicated nodes, not production servers: the lab replaces `/var/www/html/index.html`,
  installs HTTPD, manages `/etc/httpd/conf.d/aap-demo-security.conf`, and stops services during tests.
  Confirm there are no conflicting Apache directives, applications or listeners.

## 2. Repository setup

Extract the archive and commit all files (including dotfiles) to GitLab. From the
repository root:

```bash
git init -b main
git add .
git commit -m 'Initial AAP capstone'
git remote add origin https://gitlab.example.com/YOUR_GROUP/aap-capstone.git
git push -u origin main
```

Replace the example URL. Do not commit secrets. The example inventory uses DNS
names, not loopback IPs. Replace connection targets with the actual node addresses
if names do not resolve from the execution environment.

## 3. Build Automation Controller resources

In Automation Execution, create these resources in the `Default` organization
(or change the organization in the rulebook to match your lab):

| Object | Name/settings |
|---|---|
| Project | `Capstone - Automation`, Git SCM, repository URL, branch `main`, Update Revision on Launch enabled; cache timeout 0 for CI demos |
| Inventory | `Capstone - Infrastructure` |
| Group | `webservers`, with `node01` and `node02` members |
| Hosts | Each inventory name above; set `ansible_host` to its actual IP/DNS if needed |
| Machine Credential | `Capstone - RHEL`, SSH login and privilege escalation credentials |
| Execution Environment | Provided supported EE |

Use an SCM credential if the repository is private. Sync the project. Ensure
SSH host keys are trusted rather than disabling host key checking. Verify connectivity.

Create these Job Templates (all use the project and inventory above):

| Job Template | Playbook | Limit | Credential |
|---|---|---|---|
| Capstone - Deploy Website | `playbooks/deploy_site.yml` | blank | RHEL machine |
| Capstone - Validate HTTPD | `playbooks/validate_httpd.yml` | blank | RHEL machine |
| Capstone - Remediate HTTPD | `playbooks/remediate_httpd.yml` | blank | RHEL machine |
| Capstone - Deployment Failure | `playbooks/deploy_handler.yml` | blank | optional Mattermost custom credential; no SSH required |
| Capstone - Recover HTTPD | `playbooks/recover_httpd.yml` | `node02` | RHEL machine |

Set job type Run. Leave the workflow-level limit empty so that the failure handler
can execute against implicit localhost in the execution environment. For the recovery
template, enable Variables > Prompt on launch to receive event context. Leave its limit
fixed to node02. The standalone `notify_team.yml` is imported by the failure handler;
a separate template for it is not required.

Create Workflow Job Template `Capstone - Application Deployment`. Enable Variables >
Prompt on launch. Optionally add a multiple choice survey `simulate_deployment_failure`
with choices `false` and `true`, default `false` (do not make unrelated fields required).
Create this graph using the Workflow Visualizer:

```mermaid
flowchart TD
    D[Deploy Website] -->|Success| V[Validate HTTPD]
    D -->|Failure| F1[Deployment Failure]
    V -->|Failure| R[Remediate HTTPD]
    R -->|Success| V2[Validate HTTPD again]
    R -->|Failure| F2[Deployment Failure]
    V2 -->|Failure| F3[Deployment Failure]
    V -->|Success| E[Release healthy]
    V2 -->|Success| E
```

`Release healthy` represents the successful end of a branch, not an AAP template.
Use separate workflow nodes for each occurrence of the same template. On the first
validation node, only a failure successor is needed: if it succeeds, the branch ends.
Likewise, final validation has only a failure successor. Do not add a failure edge
from the failure handler. The handler sends/logs an alert and deliberately fails so
that a failed release remains failed at the workflow level. Validate this behavior
in the live AAP instance before the workshop.

The deployment installs HTTPD and publishes content but intentionally does not start
it or change the security baseline. On a blank host, first validation is expected to
fail; remediation starts/enables HTTPD, writes the managed config, and revalidates.
On a healthy host, validation succeeds directly. Workflow remediation runs against
both nodes but only changes nodes needing correction. EDA recovery is explicitly
limited to node02. A validation failure is a general failed job, not necessarily a
known drift condition; this lab tries the bounded remediation once and escalates
if it cannot restore the desired state.

## 4. Optional Mattermost notification

By default, failure notifications appear in AAP job output. To enable a real alert:

1. Create an incoming webhook in your Mattermost lab channel.
2. Create an AAP custom credential type with the following input configuration:

```yaml
fields:
  - id: webhook_url
    type: string
    label: Mattermost incoming webhook URL
    secret: true
required:
  - webhook_url
```

Injector configuration:

```yaml
env:
  MATTERMOST_WEBHOOK_URL: '{{ webhook_url }}'
```

3. Create a credential of that type with the HTTPS webhook URL and attach it to
   `Capstone - Deployment Failure`. Its execution environment must reach Mattermost
   and trust the TLS certificate. Keep the URL out of Git and survey fields.

The failure handler records the workflow job ID and requested Git metadata. Its own
SCM revision is labeled as such (not misrepresented as the failed job's revision).
If notification delivery fails, the release still fails.

## 5. GitLab CI/CD integration

The `.gitlab-ci.yml` validates all playbooks and checks Bash/Python/YAML content.
The default `AAP_TRIGGER_MODE=manual` produces an `aap-deployment.json` artifact
without contacting AAP. Launch the workflow in AAP and paste that JSON into the
Variables prompt if desired. The pipeline's success in manual mode means validation
and preparation succeeded, not that a release occurred.

For real automated handoff, add these GitLab CI/CD variables:

| Variable | Example/value |
|---|---|
| `AAP_TRIGGER_MODE` | `api` |
| `AAP_URL` | `https://aap.example.com` (gateway origin; no API path) |
| `AAP_TOKEN` | OAuth/PAT with write scope and permission to launch/read this workflow; mask and protect |
| `AAP_WORKFLOW_ID` | Numeric workflow template ID, not a job ID |
| `AAP_CA_FILE` | Optional GitLab File-type variable containing trusted CA PEM |
| `SIMULATE_DEPLOYMENT_FAILURE` | Optional `false` or `true`; default false |
| `AAP_TIMEOUT_SECONDS` | Optional; default 600 |

If protected variables are used, the default branch must be protected. Use a trusted
runner. Keep API variables on the deploy job environment and avoid exposing secrets
in CI logs. The Python launcher uses TLS verification, sends JSON extra variables to
`/api/controller/v2/workflow_job_templates/<id>/launch/`, prints the workflow job ID,
and polls until the workflow reaches a terminal state. It fails on ignored launch
fields, HTTP errors, failed workflows, or timeout. A timeout does not cancel AAP.

Set the Project branch to the same branch GitLab deploys. The deploy playbook compares
the CI commit SHA against AAP's actual `awx_project_revision` and stops on mismatch.
This is a safety check, not a full immutable release/pinning solution. Do not push
another change during the demo; if commits race, sync and retry the intended release.
For manual runs without `git_commit`, the revision comparison is skipped and the page
still shows AAP's real SCM revision. CI-specific metadata is not automatically available
when manually launching AAP.

Change the Release value in `playbooks/templates/index.html.j2`, commit, push and
verify the updated page on both hosts. For the controlled failure test, launch the
workflow manually with `simulate_deployment_failure: true`, or run a default-branch
GitLab pipeline with that variable set. Reset it to false afterward.

## 6. Build EDA

Test `Capstone - Recover HTTPD` manually first. It should target only node02 and
verify both HTTP 200 and the expected application content.

In Automation Decisions:

1. Create Project `Capstone - EDA` in Default, using the same Git repository and
   branch; sync it to discover `rulebooks/httpd_self_healing.yml`.
2. Create credential `Capstone - Controller Integration` of type Red Hat Ansible
   Automation Platform. Set Host to `https://<gateway>/api/controller`, use the
   authorized automation account and password, and enable SSL verification. Account
   must have access to execute the recovery template.
3. Create credential `Capstone - Monitoring Credential` of type Basic Event Stream
   using a unique username and password for the lab.
4. Create Event Stream `Capstone - HTTPD Monitoring`, type Basic Event Stream, attach
   the credential, enable forwarding. Copy its actual generated HTTPS URL.
5. Create Rulebook Activation `Capstone - HTTPD Self-Healing`, project Capstone - EDA,
   rulebook httpd_self_healing.yml, supported decision environment, Controller Integration
   credential, restart policy On failure. Map the webhook source to the Event Stream
   (source replacement); do not expose port 5000. Enable and wait for Running.
6. On node01, set the environment values using the interactive commands below.

```bash
read -rp 'EDA Event Stream URL: ' EDA_EVENT_URL
read -rp 'Event Stream username: ' EDA_USERNAME
read -rsp 'Event Stream password: ' EDA_PASSWORD; echo
export EDA_EVENT_URL EDA_USERNAME EDA_PASSWORD
```

Send a manual test event (this triggers recovery):

```bash
curl --fail-with-body --user "$EDA_USERNAME:$EDA_PASSWORD" \
  -H 'Content-Type: application/json' \
  -X POST "$EDA_EVENT_URL" \
  -d '{"application":"httpd","hostname":"node02","status":"down"}'
```

Verify the Event Stream receives it, Rule Audit shows a match, and Automation
Execution Jobs shows a successful recovery job. Inspect the actual Event Stream
payload and Rule Audit if the rule does not match `event.payload`. Do not assume
that HTTP 2xx from an event stream proves a recovery job completed.

Copy the monitor onto node01 (or clone the repo). In the same terminal:

```bash
export TARGET_URL=http://node02/
bash monitoring/health_monitor.sh
```

Keep the terminal running. The monitor checks every 5 seconds after each request,
requires two failed checks, retries failed event deliveries, and sends one accepted
event per continuous outage. It does not retry a failed recovery after an accepted
event; stop/restart the monitor or manually recover after investigating. This is a
lab-only monitor, not a production monitoring service. A process with access to the
monitor environment may read its credentials; use an isolated lab account.

## 7. Live scenarios

### A. Initial deployment and update

Keep the EDA monitor stopped until initial deployment is complete. Launch the workflow.
If the nodes were blank, validation fails once, remediation runs, and revalidation
passes. Verify each page and `curl -I http://node02/` returns `Server: Apache`.

### B. Configuration drift on node02

Keep the monitor stopped. On node02 only, as an authorized lab user:

```bash
sudo sed -i 's/ServerTokens Prod/ServerTokens Full/; s/ServerSignature Off/ServerSignature On/' /etc/httpd/conf.d/aap-demo-security.conf
sudo httpd -t && sudo systemctl reload httpd
curl -I http://127.0.0.1/
```

Rerun the workflow. Validation fails on node02, remediation restores the file and
reloads HTTPD, and final validation passes. On node01 remediation should be unchanged.
Do not modify unrelated Apache config files for this demonstration.

### C. Unexpected deployment failure

Launch with `simulate_deployment_failure: true`. The deploy task fails before changing
host state, the normal release branch stops, and the failure handler logs or sends the
Mattermost alert, then fails intentionally. Reset the flag to false.

### D. Event-driven recovery

Enable the activation and start the monitor on node01 only after the sites are healthy.
On node02, `sudo systemctl stop httpd`. Observe the outage event, Rule Audit, and recovery
job. Confirm HTTP 200 returns on node02 and node01 remains unaffected. Stop the monitor
with Ctrl-C after the exercise and disable the activation to avoid interference with
other tests. Clear secrets with `unset EDA_EVENT_URL EDA_USERNAME EDA_PASSWORD`.

### E. Idempotency

With both hosts compliant, manually launch `Capstone - Remediate HTTPD` twice and
verify no changes on the second run. Use the same SCM revision and metadata if testing
website deployment idempotency, because the template displays deployment metadata and
will correctly change when a new commit or pipeline ID is passed.

## 8. Development and test status

Local validation (from repository root):

```bash
python -m pip install -r requirements-ci.txt
ansible-lint playbooks/
for p in playbooks/*.yml; do ansible-playbook -i inventory/hosts.ini --syntax-check "$p" || break; done
python -m unittest discover -s tests -v
python scripts/check_content.py
bash -n monitoring/health_monitor.sh
```

The archive was checked for YAML parsing, Bash syntax, Python compilation, mocked
launcher tests and ZIP integrity. Ansible Core and ansible-lint were not available in
the packaging environment. Live AAP, GitLab, HTTPD, Mattermost, and Event Stream tests
remain required. See `docs/instructor-checklist.md` for timing and verification.

## References

- [AAP 2.6: external event streams](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.6/administer-assembly_simplified_event_routing)
- [AAP 2.6: Red Hat AAP credentials](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.6/secure-assembly_eda_set_up_rhaap_credential)
- [AAP 2.6: job variables](https://docs.redhat.com/en/documentation/red_hat_ansible_automation_platform/2.6/develop-proc_controller_launch_job_template)
- [Ansible Rulebook actions](https://docs.ansible.com/projects/rulebook/en/latest/actions.html)
- [GitLab CI rules](https://docs.gitlab.com/ci/jobs/job_rules/)
