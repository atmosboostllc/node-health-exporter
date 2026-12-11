# Security policy

## Supported versions

Only the latest release of node-health-exporter is supported. Fixes are
published as new releases; there are no backports to older versions.

## Reporting a vulnerability

Please report vulnerabilities through the contact form at
https://atmosboost.com/contact rather than opening a public issue.

Include what you found, the version you tested, and steps to reproduce
if you have them. We will acknowledge the report and follow up there.

## Notes for operators

The exporter is read-only, but its payload describes the machine it runs
on. In server mode it binds to 127.0.0.1 by default; if you bind it to
another interface with `--host`, put it on a private network or behind
access control, like any other internal metric.
