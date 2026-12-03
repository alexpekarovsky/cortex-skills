# Security Policy

Report vulnerabilities privately from the repository’s Security tab. Use [Report a vulnerability](https://github.com/alexpekarovsky/cortex-skills-public/security/advisories/new) and omit tenant data or credentials.

## Secure usage

- The CLI requires HTTPS, verifies the server certificate, and refuses redirects.
- Keep `.env` out of version control. Use a key with only the permissions you need.
- Review the tenant, target, and effect before changing tenant state. Pass `--confirm` where required only after the operator approves.
- Select a ZIP containing only the playbook YAML files you intend to upload.
- Use named scripts already reviewed and approved in your tenant.

The current release on `main` is supported.
