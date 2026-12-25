"""Check the learner's executable against a scripted, local oMLX Chat Completions fixture."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import tempfile
from threading import Thread

PROMPT = 'Which port does "demo.c" use?'
ANSWER = "Port 8080."
MODEL = "lab-model"
READ = {"name": "read_file", "arguments": {"path": "demo.c"}}
SKILL = {"name": "read_skill", "arguments": {"name": "ports"}}
CHILD = {"name": "delegate", "arguments": {"task": "Inspect demo.c"}}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def reply(value, idx):
    message = {"role": "assistant", "content": ""}
    if isinstance(value, str):
        message["content"] = value
    else:
        function = {"name": value["name"], "arguments": json.dumps(value["arguments"])}
        message["content"] = None
        message["tool_calls"] = [{"id": f"call_{idx}", "type": "function", "function": function}]
    return message


class Chat(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        try:
            self.connection.settimeout(2)
            require(self.path == "/v1/chat/completions", "use the exact OMLX_URL")
            require(self.headers.get_content_type() == "application/json", "send JSON")
            require(self.headers.get("Authorization") == "Bearer local-test-only",
                    "use the test bearer key from OMLX_API_KEY")
            length = int(self.headers.get("Content-Length", "-1"))
            require(0 < length <= 65536, "send a bounded body with Content-Length")
            body = json.loads(self.rfile.read(length))
            require(body.get("model") == MODEL and body.get("stream") is False,
                    "use OMLX_MODEL and stream=false")
            index = len(self.server.requests)
            self.server.requests.append(body)
            require(index < len(self.server.script), "unexpected extra call")
            step = self.server.script[index]
            status, data = 200, b"{"
            if step == 503:
                status, data = 503, b'{"error":"offline"}'
            elif step is not None:
                choice = {"index": 0, "message": reply(step, index),
                          "finish_reason": "stop" if isinstance(step, str) else "tool_calls"}
                data = json.dumps({"id": "chatcmpl-lab", "object": "chat.completion",
                                   "model": MODEL, "choices": [choice]}).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (ValueError, OSError, AttributeError) as error:
            self.server.errors.append(str(error))
            self.send_error(400)


def run(exe, script, expected=ANSWER):
    with tempfile.TemporaryDirectory() as cwd, HTTPServer(("127.0.0.1", 0), Chat) as server:
        for name in ("demo.c", "ports.md"):
            (Path(cwd) / name).write_bytes(Path(__file__).with_name(name).read_bytes())
        server.requests, server.errors, server.script = [], [], script
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        env = dict(os.environ, OMLX_URL=f"http://127.0.0.1:{server.server_port}/v1/chat/completions",
                   OMLX_MODEL=MODEL, OMLX_API_KEY="local-test-only", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        try:
            process = subprocess.run([exe, PROMPT], env=env, cwd=cwd, stdin=subprocess.DEVNULL,
                                     text=True, capture_output=True, timeout=5)
        finally:
            server.shutdown()
            worker.join()
        require(not server.errors, str(server.errors))
        require(len(server.requests) == len(script),
                f"expected {len(script)} model call(s), got {len(server.requests)}. "
                f"Program output: {process.stdout[:160]} {process.stderr[:160]}")
        if expected is None:
            require(process.returncode > 0 and not process.stdout.strip() and process.stderr.strip(),
                    "stop with a nonzero exit code, a diagnostic on stderr and empty stdout")
        else:
            require(process.returncode == 0 and process.stdout.strip() == expected,
                    f"expected final answer {expected!r}, got {process.stdout[:160]!r}")
        for name in ("demo.c", "ports.md"):
            require((Path(cwd) / name).read_bytes() == Path(__file__).with_name(name).read_bytes(),
                    "the lab files must stay unchanged")
        requests = server.requests
        messages = requests[0]["messages"]
        require(messages[0]["role"] == "system" and any(
            m["role"] == "user" and m["content"] == PROMPT for m in messages),
            "start with a system message and preserve the exact user prompt")
        return requests


def tools(body):
    return {tool["function"]["name"]: tool["function"]["parameters"]
            for tool in body["tools"] if tool["type"] == "function"}


def pair(body, call, result, idx=0):
    messages = body["messages"]
    for previous, current in zip(messages, messages[1:]):
        if (previous == reply(call, idx) and current.get("role") == "tool"
                and current.get("tool_call_id") == f"call_{idx}"):
            require(current["content"].strip() == result.strip(), f"unexpected {call['name']} result")
            return
    raise ValueError(f"preserve the assistant call and append its {call['name']} result")


def verify(case, exe):
    source = Path(__file__).with_name("demo.c").read_text()
    skill = Path(__file__).with_name("ports.md").read_text()
    if case == "chat":
        run(exe, [ANSWER])
    elif case == "loop":
        first, last = run(exe, [READ, ANSWER])
        schema = tools(first)["read_file"]
        require(schema["properties"]["path"]["type"] == "string" and "path" in schema["required"],
                "advertise read_file with one required string path")
        pair(last, READ, source)
    elif case == "guard":
        for turn in (503, None, {"name": "unknown", "arguments": {}},
                     {"name": "read_file", "arguments": {"path": "other.c"}},
                     {"name": "read_file", "arguments": {"path": 2}}):
            run(exe, [turn], None)
        run(exe, [READ] * 4, None)
    elif case == "context":
        start, middle, last = run(exe, [SKILL, READ, ANSWER])
        require("read_skill" in tools(start), "advertise read_skill")
        require(skill.strip() not in json.dumps(start), "load skill text only on demand")
        for i, request in enumerate((start, middle, last), 1):
            messages = request["messages"]
            require(messages[0] == start["messages"][0] and request["tools"] == start["tools"],
                    "keep the system message and tool definitions stable")
            reminders = [m for m in messages if (m.get("content") or "").startswith("step=")]
            require(reminders == [messages[-1]] and messages[-1]["content"] == f"step={i}",
                    "append one temporary step=N reminder to each outgoing request")
        pair(middle, SKILL, skill)
        pair(last, SKILL, skill)
        pair(last, READ, source, 1)
    elif case == "delegate":
        report = "gateway_port returns 8080"
        parent, child, follow, final = run(exe, [CHILD, READ, report, ANSWER])
        require("delegate" in tools(parent), "advertise delegate")
        for request in (child, follow):
            require(set(tools(request)) == {"read_file"}, "give the child only read_file")
            require(PROMPT not in [m["content"] for m in request["messages"]],
                    "the parent prompt leaked into the child")
        require(any(m["content"] == CHILD["arguments"]["task"] for m in child["messages"]),
                "give the child its task")
        pair(follow, READ, source, 1)
        pair(final, CHILD, report)
        require("return 8080;" not in json.dumps(final), "child tool output leaked into parent")
        run(exe, [CHILD, CHILD], None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["chat", "loop", "guard", "context", "delegate"])
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    try:
        verify(args.case, args.executable.resolve())
    except (ValueError, OSError, KeyError, IndexError, AttributeError, TypeError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{args.case}: {exc}\n")
    print(f"{args.case}: passed")
