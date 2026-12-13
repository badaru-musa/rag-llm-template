# Patterns in this repository

This file is local. Do not stage it or commit it.

Each entry was checked on 2026-12-11 against commit `d7f493c`. Check an entry
against the code again before you rely on it.

## Request and response schemas

**Rule.** Define every Pydantic schema in `app/schema/__init__.py`. Extend
`pydantic.BaseModel` directly, or extend another class in that file.

**Where it is used.** 46 of the 50 classes in `app/schema/__init__.py` follow
the rule. The other four are the deviation below. Ten tracked modules import
from `app.schema`.

**Deviation.** `BaseSchema`, `TokenData`, `HealthResponse` and
`FileUploadResponse`, at the end of the file, come from the earlier version of
the package. `BaseSchema` sets `use_enum_values`, so an enum field given as
input holds a plain string. Do not extend `BaseSchema` for a new schema.
`app/generation/chat_service.py:129` reads `request.retrieval_mode.value`, and
that read fails on a plain string.

**Trap.** The file `app/schema.py` sits next to the package. It was committed
in `18d271e` on 2026-12-13. Python loads the package and never loads that file:
on 2026-12-13, `find_spec('app.schema')` returned `app/schema/__init__.py`. A
class added only to `app/schema.py` does not exist for the application. The file is a near copy of
the package: on 2026-12-13 all 46 of its class names were also in the package,
which has 4 more (the deviation above), and the two files differed in 40 lines.

## Structured logging helpers

**Rule.** Put a helper in `app/logger.py`. Give it its fixed fields, then
`**kwargs`. Call `logger.info()` with a label, the fixed fields as keyword
arguments, and `**kwargs`.

**Where it is used.** `log_performance`, `log_llm_request`,
`log_vector_operation`, `log_api_request` and `log_document_processing`.
`log_error` is the same but calls `logger.error()`.

**Traps.**

- A keyword argument named `message` raises `TypeError` in every helper,
  because `StructuredLogger.info()` already has a `message` parameter.
- Importing `app.logger` creates a `logs/` directory in the current directory.
  Run a test of it from a scratch directory.

## Reading PDF files

**Rule.** Use `pypdf`. `requirements.txt` pins `pypdf==3.17.1`. Import it inside
the function that reads the file, and raise `DocumentProcessingError` when the
import or the read fails.

**Where it is used.** `_process_pdf()` in `app/ingestion/document_processor.py`.
The processor before the rewrite, at commit `3ab6cc4`, did the same in two
places. One current instance plus the history: treat it as a precedent.

**Do not use** `PyPDF2`. `requirements.txt` does not list it.

## Python dependencies

**Rule.** List every third-party package in `requirements.txt`, pinned with
`==`. Put an extra in brackets on the same line.

**Where it is used.** Four lines carry an extra: `uvicorn[standard]`,
`pydantic[email]`, `python-jose[cryptography]` and `passlib[bcrypt]`.
`pydantic[email]` is there because `EmailStr` needs the `email-validator`
package.

**Deviation.** `dependency-injector` has no version pin. The line is the same as
it was at commit `3ab6cc4`.

**Traps.**

- Do not add `langchain-ollama` while `langchain` is pinned at 0.1.0. Every
  `langchain-ollama` release needs `langchain-core` 0.2.20 or later, and
  `langchain==0.1.0` needs `langchain-core` below 0.2. `OllamaService` in
  `app/generation/llm_factory.py` takes `ChatOllama` from
  `langchain_community.chat_models`. `LocalLLMService` in the same file also
  imports from `langchain_community`.
- Do not add `azure-openai`. PyPI has no project with that name. The Azure
  OpenAI client comes from the `openai` package.
- `langchain-anthropic==0.0.2` exports only `ChatAnthropicMessages`, not
  `ChatAnthropic`. `AnthropicService` builds it with `model_name=` and
  `anthropic_api_key=`. The class refuses `model=`. It ignores `api_key=` with
  no error, because langchain-core sets `extra = "ignore"`, and the key in a
  `.env` file then never reaches the client. Check every keyword against the
  class fields of the pinned version.
- An `ImportError` handler around a `from <package> import <name>` line also
  catches a missing name. The message "library not installed" can then be
  wrong. Check the name against the pinned version first.
- Do not go back to `langchain-anthropic` 0.0.1. Its role table is
  `{"human": "user", "assistant": "ai"}`, so a message list with an earlier
  assistant turn fails with `KeyError 'ai'`. 0.0.2 is the first release with
  `{"human": "user", "ai": "assistant"}`. 0.0.2 calls `client.messages`, not
  `client.beta.messages`.
- To test a client against a stub: `ChatAnthropicMessages` 0.0.2 ignores
  `anthropic_api_url`; the `anthropic` client reads `ANTHROPIC_BASE_URL`.
  Build a new service for each `asyncio.run()`: an async client reused across
  two event loops retries once and sends the request twice.
- Do not add `langchain-chroma` 0.1.0, `langchain-pinecone` 0.0.1 or
  `langchain-weaviate` 0.0.1 back. Each conflicts with another pin, and no code
  imports them. `langchain==0.1.0` and `langchain-community==0.0.10` need
  `langsmith` below 0.1, so `langchain-core` must stay at 0.1.23 or earlier.
- `openai` and `anthropic` are set by the LangChain packages:
  `langchain-openai==0.0.2` needs `openai` 1.6.1 or later, below 2.0.0, and
  `langchain-anthropic==0.0.2` needs `anthropic` 0.16.0 or later, below 1.
- A pin can exist on PyPI and still conflict with another pin. Check the whole
  file with `uv pip compile requirements.txt --python-version 3.11
  --python-platform x86_64-manylinux_2_17`. Python 3.11 on Linux matches the
  `python:3.11-slim` base image in the `Dockerfile`. A `pip install --dry-run`
  works too, but it downloads the 670 MB `torch` wheel and can time out.

## JSON attribute on the database models

**Rule.** Name the attribute `meta` and map it to the column `metadata`:
`meta = Column("metadata", JSON, default={}, nullable=True)`. SQLAlchemy
reserves the attribute name `metadata` on a declarative class. A model that
declares it does not import.

**Where it is used.** Nine models in `app/db/models.py`. The owner chose this
form on 2026-12-10, in place of the column name `meta` that the models at
commit `3ab6cc4` used.

**Traps.**

- `Model(metadata={...})` raises `TypeError`. An `init` listener on `Base` in
  `app/db/models.py` rejects the keyword. Always write `meta=`.
- `row.metadata = {...}` after construction raises no error and stores
  nothing. The listener does not cover an assignment. Always write
  `row.meta = ...`.
- `Base.metadata` is the table registry. Do not confuse it with the JSON value.
- Three tracked files import the models: `app/db/__init__.py`,
  `app/db/database_factory.py` and `migrations/env.py`. No tracked code builds
  or reads a row yet.

## HTTP status code for an application error

**Rule.** 500 for `ConfigurationError`. 503 for `LLMServiceError`,
`EmbeddingServiceError` and `VectorStoreError`. 422 for
`DocumentProcessingError`. 500 for any other `RAGLLMTemplateError`.

**Where it is used.** Two places hold the same table, and they must change
together: the five exception handlers in `app/main.py`, and `STATUS_CODES` in
`app/middleware/error_middleware.py`.

**Deviation.** The application does not register the middleware. No tracked
code imports `app.middleware`. The handlers in `app/main.py` are the ones that
run. The response bodies also differ: the handlers return `error`, `detail` and
`type`; the middleware returns `message`, `details` and `request_id`.

## Answer length (max_tokens) in the LLM services

**Rule.** `BaseLLMService` in `app/generation/llm_factory.py` passes the
caller's `max_tokens` through `_limit_answer()`. The hook returns the model and
the call keywords for one request. A service overrides it when its pinned
LangChain class reads the limit from another place. The hook never changes
`self.llm`, because one service object serves every request.

**Where it is used.** No earlier pattern existed; this is the first instance,
added in commit `d7f493c`.

| Service | How the limit reaches the provider |
| --- | --- |
| OpenAI, Azure OpenAI | call keyword `max_tokens` (the default hook) |
| Anthropic | a copy of the model with `max_tokens` |
| Google | a copy of the model with `max_output_tokens` |
| Ollama | call keyword `num_predict`, which lands in the request `options` |
| Local | not applied; the service logs a warning |

**Traps.**

- Copy a model with `_model_with()`, never with `model.copy(update=...)`.
  pydantic v1 `copy()` drops every field declared with `exclude=True`:
  `callbacks`, `callback_manager`, `tags` and `metadata` on every model
  (langchain-core 0.1.23 declares them so in `BaseChatModel` and `BaseLLM`),
  and also `client` and `async_client` on `ChatOpenAI`. The copy then fails on
  its first call. `construct()` resets the private attribute `_lc_kwargs`,
  which LangChain uses only to serialize a model.
- `ChatAnthropicMessages` 0.0.2 and `ChatGoogleGenerativeAI` 0.0.1 ignore call
  keywords for the limit. `ChatOpenAI` 0.0.2 adds call keywords to the request.
- A request with no `max_tokens` keeps the provider default. For Anthropic that
  is 256. `ChatRequest.max_tokens` in `app/schema/__init__.py` defaults to
  `None`, so a chat request that does not set it still gets 256 tokens.
- `HuggingFacePipeline` in langchain-community 0.0.10 calls the pipeline with
  the prompts only. Do not change the shared pipeline per request.

## Reading an API key

Checked on 2026-12-13 against commit `07bead9`.

**Rule.** Read a provider key through the `Settings` object in `config.py`.
Each key is a `Field` with an `env=` name, for example `openai_api_key` with
`env="OPENAI_API_KEY"`. `Settings` reads the process environment and the `.env`
file. A service takes the key from its config: `self.config.openai_api_key`.

**Where it is used.** `app/embeddings/embedding_factory.py:90`,
`OpenAI(api_key=self.config.openai_api_key)`, and
`app/generation/llm_factory.py:178`, `api_key=self.config.openai_api_key`.

**Deviation.** `app/test.py` calls `os.environ.get("OPENAI_API_KEY")` and stops
when the value is unset or empty. The user asked for the environment variable,
and the script does not import the app. It does not read `.env`. Do not copy
this into app code.

**Trap.** Never write a key into a file. The first version of `app/test.py` had
one; that version was never committed.

## Known problems, not fixed

- `temperature` has the same defect that `max_tokens` had.
  `generate_response()` accepts it and drops it; every service sends its fixed
  0.7. Checked on 2026-12-11 against a stub server: a call with
  `temperature=0.1` sent 0.7 to Anthropic and to OpenAI.
- `GoogleService` fails on every chat request. `chat_service` puts a system
  message first, and `ChatGoogleGenerativeAI` 0.0.1 raises "Message of 'system'
  type not supported by Gemini" before it sends anything. That version has no
  `convert_system_message_to_human` field. Checked on 2026-12-11.

- `AzureChatOpenAI` refuses to start when `OPENAI_API_BASE` is set in the
  environment. Do not set that variable on a deployment that uses Azure OpenAI.
- `app/test.py` calls `client.responses.create()`. The pinned `openai==1.6.1`
  has no `responses` attribute, so the script fails with `AttributeError`
  before it sends a request. Checked on 2026-12-13 in a venv with
  `openai==1.6.1` and `httpx==0.25.2`.
- The host `python3` (miniconda, Python 3.13) has `openai` 2.38.0, not the
  pin. A test run with it says nothing about the pinned version. Install
  `openai==1.6.1` with `httpx==0.25.2`: with the latest `httpx`, `openai` 1.6.1
  fails at client start with "unexpected keyword argument 'proxies'".
