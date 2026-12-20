# Contributing to PlanDelta AI

Use the [local setup](docs/setup.md) and run the offline tests before opening a pull request.

```bash
python -m unittest discover -v
python -m evaluation.benchmark --dev
```

For changes to drawing recognition, include a minimal synthetic input and a regression test. Keep the generator and its ground truth separate from production detection. Document the supported drawing convention and the cases where the method abstains. Use development cases for tuning. Preserve the published evaluation manifest unless you are reporting a new, clearly versioned experiment.

For browser changes, describe the interaction you verified and include a screenshot with fictional data. Check a narrow viewport and keyboard selection. For provider changes, use a test double and keep the test suite offline.

## Privacy

Do not submit customer drawings, contact details, tokens, credentials, local databases or private review history. To report an issue, include the Python version, operating system, reproduction steps, expected result and observed result. Remove all secrets before sharing logs. Use a private reporting channel for sensitive issues.
