# Contributing to Super Muse

Thank you for helping make Muse AI and other agents more capable! Everyone is welcome to propose improvements, including plug-in ideas, prompts, integration guides, examples, and fixes.

## How to contribute

1. For significant changes, search existing issues and open a proposal before starting. Small fixes need no prior issue.
2. Fork this repository and create a descriptive branch, such as `plugin/calendar-helper` or `docs/setup-guide`.
3. Make focused changes. Keep each pull request about one idea or improvement.
4. Include relevant setup steps, assumptions, and practical examples. Run any applicable tests and explain what you verified.
5. Open a pull request against `main` and complete the pull request template.
6. Respond to feedback and update your branch as needed. A maintainer reviews contributions before merging.

## Suggested plug-in and prompt format

For new projects, use a descriptive folder (for example, `plugins/calendar-helper/`) with a README explaining:

- Name and purpose.
- Supported agent or platform and required prerequisites.
- Prompt, configuration, or source code and how to install or use it.
- Permissions and external services required, including side effects and any expected costs.
- Example inputs and outputs, limitations, and how you tested it.

For a prompt-only contribution, include the full reusable prompt as a Markdown file. Label untested ideas clearly. Do not imply that an integration exists or works if it has not been verified.

## Contribution checklist

- Use original material or material you have permission to redistribute; preserve applicable notices.
- Never include credentials, personal information, production logs, session data, or private conversation transcripts. Use placeholders such as `YOUR_API_KEY`.
- Do not introduce undocumented data sharing, automatic messages, account changes, or other side effects. Document consent and permission requirements.
- Keep documentation readable and include examples where useful.
- Follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- By submitting a contribution, you agree that it may be distributed under the repository's MIT license.

## Review and merge

The default branch is protected. Contributors should use pull requests instead of requesting direct write access. Maintainers may request changes or decline contributions that do not fit the project or meet its security and quality standards. The repository administrator retains responsibility for final merges.
