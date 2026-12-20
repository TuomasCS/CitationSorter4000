# CitationSorter4000

On the main page, choose how to sort references by author, page count, type, or
publication year. Page ranges such as `10--15` are sorted by their number of
pages; references without a value for the selected criterion appear last.
Use **Export all** to view all saved references as BibTeX and copy them together.

The **AI helper** page provides an optional chat interface 
The model used is `gpt-6-luna`
Prompt is defined in [src/prompt.md] 
AI cannot access or change saved references.

Definition of done:

1. Functionality: The feature works according to requirements without fatal errors.
2. Testing: The functionality has been manually tested in the browser (or with automated tests, if available).
3. Reviewed: Approved by at least one peer via a Pull Request.
4. Clean & Documented: Passes all style/linter checks and documentation is updated.

[Ryhmän pelisäännöt](pelisaannot.md)

[Raportti](raportti.md)


## Unit tests and coverage

The relevant parts of the application are tested with unit tests. Run them from
the repository root:

```bash
uv run pytest src/tests
```

See the [coverage report](coverage.txt).

## Style and lint checks

Run the configured Pylint checks locally from the repository root:

```bash
uv run pylint src
```

The CI pipeline runs the same check. The current Pylint configuration rejects
unused imports and variables, undefined variables, variables that shadow an
outer scope, and broadly caught exceptions.

Product backlog:
https://github.com/users/TuomasCS/projects/1

## Deployment

- [OKD deployment instructions](DEPLOYMENT.md)

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
