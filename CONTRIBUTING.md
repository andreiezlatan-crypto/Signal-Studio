# Contributing to Signal Studio

This is a private repository. Collaborators need access to clone the code, download releases and submit changes.

## Get started

1. Follow [Developer setup](Signal%20Studio/docs/DEVELOPMENT.md) to install the environment and run the application.
2. Read the [engineering conventions](Signal%20Studio/docs/CONTRIBUTING.md) and [repository file organization](AGENTS.md).
3. Create a branch for your change, keep its scope focused, and run checks relevant to the affected behavior.
4. Update the relevant guides and describe the behavior, validation and remaining limitations in your pull request.

Keep tokens, local environments, runtime files and personal measurement data out of commits. Use generated or approved demonstration inputs for reproducible checks.

## Report a problem

Include the application version, operating system, steps to reproduce, expected behavior and observed behavior. Attach a minimal example or screenshot when useful; remove credentials and confidential data first.

## Releases

Changes to application code on `main` can trigger the release workflow. If the application version has not already been published, that workflow prepares installers. Coordinate version and changelog changes using [Release packaging](Signal%20Studio/docs/RELEASING.md).
