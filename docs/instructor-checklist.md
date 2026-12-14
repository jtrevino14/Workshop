# Instructor checklist

## Before participants join

- Allocate independent AAP environments or isolated organizations and dedicated nodes per team.
- Verify RHEL repos, sudo, DNS, SSH, HTTP, trusted CA, runner access and EDA source support.
- Supply repository, EE/DE images and credential values through secure lab mechanisms.
- Rehearse all scenarios in README against the same infrastructure. Remove all participant-created
  objects afterward; restore clean node snapshots and stop any monitor before the session.
- Decide whether API access and Mattermost are available. Manual handoff and log-only failure
  handler are the fallback paths; neither substitutes for an actual automatic CI integration.

## Suggested 90-minute schedule

| Time | Exercise |
|---|---|
| 0–5 | Mission and architecture |
| 5–20 | Project, inventory, machine credential |
| 20–40 | Job templates and workflow |
| 40–50 | GitLab handoff and deployment |
| 50–60 | Drift and deployment failure scenarios |
| 60–85 | EDA project, credentials, stream, activation and outage |
| 85–90 | Recap and enterprise mapping |

This compressed agenda requires prewritten code, known-good infrastructure and very little
troubleshooting. Prefer 120 minutes if participants are building independently.

## Acceptance tests

- [ ] Both hosts reachable; project synced and playbook list available.
- [ ] GitLab lint and syntax stages pass.
- [ ] Initial workflow is successful (drift on blank hosts handled by remediation).
- [ ] Website shows actual AAP SCM revision; API mode matches CI SHA.
- [ ] Healthy run bypasses remediation; introduced drift on node02 is corrected.
- [ ] Controlled deploy failure alerts or logs and workflow ends failed.
- [ ] Recovery template targets only node02 and validates application content.
- [ ] Event Stream accepts a test event; rule audit confirms matching action.
- [ ] Stop HTTPD on node02; automated recovery restores HTTP 200.
- [ ] Both nodes healthy; idempotent rerun reports zero changes.

## Troubleshooting

- HTTP 401: token/credentials, protected GitLab variables, gateway host, token expiry.
- HTTP 400: inspect response and GET launch requirements; enable workflow variables prompt.
- HTTP 403: verify token write scope and execute/read RBAC.
- Revision mismatch: sync the project, confirm branch and intended CI revision.
- Template missing: use playbooks/templates/index.html.j2 and src: index.html.j2.
- File already exists: demo_web_root is /var/www/html, not index.html.
- Missing target hosts: check webservers group, aliases and real connection addresses.
- HTTP header is not Apache: check loaded directives and includes; reload after config validation.
- No events: check monitor connectivity, event stream authentication, forwarding and CA trust.
- Event received but no action: inspect payload and rule audit, source mapping, activation and credential.
- Event matched but no recovery: verify template name, organization, permissions and node02 limit.
- No browser access but local HTTP works: check lab firewall/routing; do not disable security controls globally.
