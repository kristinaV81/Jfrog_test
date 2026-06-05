# pipeline draft

Analyst request + MODEL_DEFINITIONS.md context → LLM-generated dbt SQL/YAML → validation → generated files.

## Context

The pipeline uses `MODEL_DEFINITIONS.md` from Task 1 as the main modeling context.

## Project structure

* `agents/prompt.md` — main LLM prompt for generating dbt model drafts.
* `pipeline/generate_model.py` — runs the generation pipeline.
* `pipeline/utils.py` — helper functions for reading files, parsing JSON, validation, and saving output.
* `requests/test_user_request.md` — sample analyst request used for testing.
* `output/` — generated dbt SQL and YAML files.
* `diagram.png` — project flow diagram.

## Run

pip install -r requirements.txt
export OPENAI_API_KEY="your_key_here"

python pipeline/generate_model.py \
  --request requests/request.md

## Limitations
- Schema loaded from static context/, not live Redshift
- No multi-turn chat with analyst
- Explanation only for a new table generation, no modification queries

## Next steps and ideas

* Improve validation rules, find what we definetely do not wanna see in our request:

  * check required fields
  * validate model name and grain
  * detect unsupported columns
  * check SQL style: no `select *`, explicit final select, valid `ref()` usage
  * check YAML structure and required column descriptions

* Add a second LLM validation agent:

  * review generated SQL/YAML before saving files
  * compare output against `MODEL_DEFINITIONS.md`
  * flag invented columns, wrong grain, missing assumptions
  * return reviewer notes separately from the generator output

* compare generated models against actual warehouse schema

* Add RAG over existing dbt models:

  * search current dbt models before generation
  * reuse existing naming patterns, tests, tags, and SQL style

* Add auto PR creation via GitHub API:

  * create model files automatically
  * open a PR with generated SQL, YAML, and review notes

* Add feedback loop from rejected PRs:

  * store reviewer comments
  * use them to improve future prompts, validation rules, and agent behavior

* we can also create several samples for specific cases and for regular ones and introduce the desired resuld to LLM


It would also be a good practice to create a validation set — a small “golden dataset” with different examples of analyst requests and expected outputs. We can use it to test how the system generates different types of queries and add a separate `pytest` module for validation. This can include mock tests and, later, integration tests.  This approach will help us keep the system stable. Every change can be checked automatically, for example in CI/CD, so the user cannot push changes if the tests fail.

