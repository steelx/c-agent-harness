# C agent harness for local oMLX

<!--toc:start-->
- [C agent harness for local oMLX](#c-agent-harness-for-local-omlx)
  - [Start](#start)
  - [Local API](#local-api)
  - [Releases](#releases)
<!--toc:end-->

Start with [chapter 1 of 7](../learn-c-by-building-netowork-project/index.html#bonus/agent-harness) in the sibling guide. Use a terminal in this folder. Keep your gateway in its own project.

[Neural Breakdown with AVB](https://www.youtube.com/watch?v=Lu1UWqVTbQg) demonstrates the agent loop. The [companion repository](https://github.com/avbiswas/neural-code/tree/d55f0fd) uses Python. Here you write the harness in C17. Python provides a local test server and a model picker.

## Start

This checkout uses [simple-c-boilerplate](https://github.com/steelx/simple-c-boilerplate) at `65868f5`. You need Clang, CMake 3.21 or later, Ninja, libcurl and Python 3.11 or later. The template includes cJSON.

```sh
cmake --preset debug
cmake --build --preset debug
./build/debug/harness
ctest --preset debug -N
ctest --preset debug -R '^chat$' --output-on-failure
```

- TODO:

| Feature and test | What you must demonstrate |
| --- | --- |
| [send new chat message] | Read one prompt from argv[1]. Print the final answer. |
| [chat loop] | Read demo.c through read_file. Return the tool result with the matching ID. |
| [guards] | Reject bad responses, denied calls and requests beyond the four-call budget. |
| [context] | Load the ports skill on request. Attach a temporary step=N reminder. |
| [delegate] | Use separate parent and child histories with a shared budget. |

## Local API

The executable receives the full Chat Completions URL in `OMLX_URL`, the model ID in `OMLX_MODEL` and its bearer key in `OMLX_API_KEY`. Send a JSON POST with streaming disabled. Read the first choice. Decode function arguments as a JSON string. Keep diagnostics on stderr. Never print the authorization header.

The tests supply a dummy key and an ephemeral loopback service. Each run starts in a fresh directory with copies of `demo.c` and `ports.md`. You can inspect the expected exchanges in [lab/check.py](lab/check.py). A temporary directory does not isolate a process. Expose only the named read operations.

## Releases

> git tag v0.1.0
> git push c-agent-harness v0.1.0
