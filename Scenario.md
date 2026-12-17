# Capstone & Innovation: Automated Enterprise Application Lifecycle

## Business Scenario

You are part of an enterprise automation engineering team responsible for deploying and maintaining a business-critical web application across two Linux servers.

Currently, the organization relies on manual processes to deploy application updates, validate system configurations, identify configuration drift, and recover from unexpected service outages. These processes introduce operational delays, inconsistent configurations, and unnecessary administrator intervention.

Leadership has tasked your team with developing a proof of concept (PoC) using Red Hat Ansible Automation Platform (AAP) to automate the application's lifecycle, from initial deployment through ongoing operations and recovery.

## Your Mission

Using the knowledge gained throughout the previous workshops, your team must design and implement an integrated automation solution that satisfies the organization's operational requirements.

You have been provided with:

- A clean Ansible Automation Platform 2.6 environment
- Two RHEL managed nodes
- A GitLab repository containing automation content
- An Apache HTTPD-based web application

## Business Requirements

| Requirement | Expected Outcome |
|---|---|
| Automated Deployment | Application changes in GitLab initiate an AAP deployment workflow. |
| Configuration Validation | The application and infrastructure are validated against an established baseline. |
| Drift Remediation | Configuration changes outside the established baseline are detected and automatically corrected during workflow execution. |
| Failure Handling | Unsuccessful deployments follow a designated failure path and notify operators through job output or an integrated notification system. |
| Event-Driven Automation | Application outages generate events that are received and evaluated by Event-Driven Ansible. |
| Automated Recovery | The application is restored without manual intervention. |
| Operational Visibility | Deployment and recovery activities are traceable through pipeline history, AAP job output, and EDA rule audits. |

## Operational Challenges

### Challenge 1: Application Deployment

A developer has committed a new version of the application to GitLab.

Implement a pipeline that validates the automation content and initiates an AAP workflow to deploy and validate the application across both managed nodes.

### Challenge 2: Configuration Drift

An administrator has modified the approved Apache HTTPD security configuration outside of the established automation process.

Demonstrate how AAP detects the configuration drift, executes the appropriate remediation, and revalidates the application.

### Challenge 3: Deployment Failure

An unexpected error occurs during an application deployment.

Demonstrate how the workflow responds to the failure, executes the appropriate failure-handling process, and prevents an unsuccessful deployment from being reported as successful.

### Challenge 4: Automated Self-Healing

Outside of a scheduled deployment, the HTTPD service on node02 becomes unavailable.

Implement an event-driven solution that automatically:

1. Detects the application outage.
2. Generates and delivers an event to AAP.
3. Evaluates the event against a predefined rule.
4. Launches the appropriate recovery job template.
5. Restores and validates the application.

The recovery process must occur without manual intervention.

## Success Criteria

The proof of concept is considered successful when:

- [ ] Both managed nodes are accessible through AAP.
- [ ] The application is successfully deployed across both nodes.
- [ ] GitLab is integrated with the AAP deployment workflow.
- [ ] The deployed application revision is traceable to source control.
- [ ] Configuration drift is detected and remediated.
- [ ] Deployment failures are handled appropriately.
- [ ] The health monitoring service is deployed through Ansible.
- [ ] Event-Driven Ansible successfully receives and evaluates outage events.
- [ ] HTTPD is automatically restored on node02.
- [ ] Automated recovery does not unnecessarily impact node01.

## Innovation and Enterprise Discussion

After completing the proof of concept, evaluate how this architecture could be applied within your organization's existing environment.

Consider the following questions:

- Which manual operational processes could benefit from this automation pattern?
- How could existing monitoring platforms integrate with Event-Driven Ansible?
- Which infrastructure or application events would be suitable for automated remediation?
- What additional safeguards would be required before implementing this solution in production?
- How could this solution integrate with existing ITSM, security, and change management processes?

## Capstone Objective

The objective of this capstone is not to introduce new Ansible Automation Platform capabilities, but to apply the knowledge gained throughout the previous workshops to solve a realistic enterprise automation challenge.

By the end of the session, your team should have built a functional, end-to-end proof of concept demonstrating how source control, CI/CD pipelines, workflow orchestration, configuration management, and Event-Driven Ansible work together to automate an application's operational lifecycle.
