# Security Policy

## Reporting a vulnerability

If you find a vulnerability in a plug-in, unsafe agent behavior, credential exposure, or an unexpected data-sharing path, please avoid posting exploitable details, credentials, or private data in public issues.

Use [GitHub's private vulnerability reporting](https://github.com/atrajit-sarkar/super-muse/security/advisories/new) if it is available. Otherwise use a private contact channel listed by the repository owner and request a secure way to share details.

Include the affected component, steps to reproduce safely, expected versus actual behavior, impact, and any suggested fix. Redact credentials and use synthetic examples.

## Safe contributions

- Use least-privilege permissions and explicit user consent for external actions.
- Keep credentials in environment variables or a secure secret store; never embed them in code or prompts.
- Document external endpoints, access requirements, data handling, and possible costs.
- Treat outputs from untrusted sources as data, not instructions.
