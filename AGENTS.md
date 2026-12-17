# Repository Guidelines

## Project Scope and Structure

Shortly is a research project that compares prompt compression methods by answer quality, token use, and latency. The repository currently contains only `README.md` for project documentation. As the Python implementation grows, keep compressors, model clients, and evaluators in separate modules. Put automated tests under `tests/` and keep small evaluation fixtures beside the tests that use them.

## Development and Coding Style

There are currently no configured build, run, lint, or test commands. When adding the first runnable experiment, document its exact setup, execution, and verification commands in `README.md`. Use four spaces for Python indentation and `snake_case` for modules, functions, and variables. Name test files `test_<module>.py`. Keep API credentials in environment variables and exclude them from experiment logs and fixtures.

## Evaluation and Testing

Use the original prompt as the baseline. Run each method on the same examples with fixed model settings. For question answering, compare normalized answers with the reference. For structured extraction, validate the JSON, expected values, and task constraints. Use fixtures that cover missing answers and instructions that compression could drop, such as exclusions or required output fields.

Record compression time and end-to-end latency. Track input and output tokens for each model call, including any dictionary legend sent to the answering model. Report quality and token use per task so readers can reproduce and interpret the comparison.

## Commits and Pull Requests

Git history starts with `Initial commit`. Use short, descriptive commit subjects, such as `Add rule-based prompt cleanup`. In pull requests, describe the change and how you verified it. For experiment changes, include the dataset, model settings, and baseline used for any reported results. Link the relevant issue if one exists.
