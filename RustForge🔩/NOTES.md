# RustForge — Code Notes

This is a walkthrough of how RustForge actually works under the hood — not the Week 4 course concepts (those are in [`../week4-notes.md`](../week4-notes.md)), just this specific codebase, function by function. Writing this mostly so future-me can come back in a few months and remember why I built it this way.

There are three files: `app.py` (the app itself), `system_info.py` (hardware/toolchain detection), and `styles.py` (just CSS). I'll go through them in the order the code actually runs.

---

## 1. Loading API keys

```python
load_dotenv(override=True)

openai_api_key = os.getenv('OPENAI_API_KEY')
anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
...
```

`load_dotenv(override=True)` reads the `.env` file and pulls the values into environment variables. `override=True` means if a key already exists in the actual environment (say, from a previous run in the same terminal session), the `.env` file's value wins instead of the stale one. Then it's just a chain of `os.getenv()` calls with `if/else` prints so I can see at a glance which keys actually loaded without printing the whole key (only the first several characters get shown).

## 2. Setting up clients for six different providers with one class

```python
openai = OpenAI()

anthropic = OpenAI(api_key=anthropic_api_key, base_url="https://api.anthropic.com/v1/")
gemini = OpenAI(api_key=google_api_key, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
grok = OpenAI(api_key=grok_api_key, base_url="https://api.x.ai/v1")
groq = OpenAI(api_key=groq_api_key, base_url="https://api.groq.com/openai/v1")
ollama = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1")
openrouter = OpenAI(api_key=openrouter_api_key, base_url="https://openrouter.ai/api/v1")
```

This is the trick that makes the whole multi-provider setup possible: every one of these providers exposes an **OpenAI-compatible** endpoint, meaning they accept the same request shape (`chat.completions.create(...)`) even though they're not actually OpenAI. So instead of writing separate integration code for Anthropic, Google, xAI, Groq, Ollama, and OpenRouter, I just create six `OpenAI` client objects and point each one's `base_url` at the right provider. Ollama doesn't even need a real API key since it's running locally — `"ollama"` is just a placeholder string so the client doesn't complain about a missing key.

The `models` list and `clients` dict then map each model name to whichever client object it needs:

```python
clients = {
    "gpt-5": openai,
    "claude-sonnet-4-5-20250929": anthropic,
    ...
}
```

So later in the code, `clients[model]` gets you the right client for whatever the user picked in the dropdown, without a giant if/elif chain.

## 3. Gathering system info before writing any prompt

```python
system_info = retrieve_system_info()
rust_info = rust_toolchain_info()
```

Both of these come from `system_info.py` (more on that file below). The idea is: before asking the model to write optimized Rust/C++, tell it exactly what machine it's optimizing for. A model that doesn't know the target CPU can't safely use CPU-specific instructions, and doesn't know whether `rustc` is even installed, or which version. So this info gets baked directly into the prompt.

## 4. The language switch

```python
language = "Rust"  # or "C++"
extension = "rs" if language == "Rust" else "cpp"

if language == "Rust":
    compile_command = [...]
else:
    compile_command = [...]

run_command = ["./main"]
```

This is the one variable that controls everything downstream. Because `system_prompt`, `user_prompt_for()`, `write_output()`, and the UI labels all reference `language` and `extension` as variables rather than hardcoded strings, flipping this one line at the top changes:
- which language the model is asked to write
- what file extension the generated code gets saved as (`main.rs` vs `main.cpp`)
- which compile command runs
- the button/panel labels in the UI (`"Port to Rust"` vs `"Port to C++"`)

The two `compile_command` lists are worth comparing since they show how differently Rust and C++ approach "make this as fast as possible":

- **Rust**: `opt-level=3`, `target-cpu=native` (compile specifically for this CPU), `codegen-units=1` (compile as one unit instead of parallel chunks — slower to compile, but lets the compiler optimize across the whole program instead of chunk by chunk), `lto=fat` (the most aggressive form of link-time optimization), `panic=abort` (skip Rust's unwinding machinery on a panic, since we're not trying to gracefully recover), `strip=symbols` (smaller binary)
- **C++**: `-Ofast` (aggressive optimization, similar spirit to `opt-level=3`), `-mcpu=native` (same idea as `target-cpu=native`), `-flto=thin` (a faster, slightly less aggressive LTO variant than "fat" LTO), `-fvisibility=hidden`, `-DNDEBUG` (strips out any debug assertions)

Both are chasing the same goal — maximum runtime speed, compile time be damned — just with each language's own compiler flags.

## 5. Prompt construction

```python
system_prompt = f"""
Your task is to convert Python code into high performance {language} code.
Respond only with {language} code. Do not provide any explanation other than occasional comments.
The {language} response needs to produce an identical output in the fastest possible time.
"""

def user_prompt_for(python):
    return f"""
Port this Python code to {language} with the fastest possible implementation that produces identical output in the least time.
The system information is:
{system_info}
Your response will be written to a file called main.{extension} and then compiled and executed; the compilation command is:
{compile_command}
Respond only with {language} code.
Python code to port:

```python
{python}
```
"""
```

Standard system-prompt / user-prompt split — the system prompt sets the rules of engagement (only code, no explanation, must match output exactly), and the user prompt carries the actual task-specific content (the system info, the compile command, and the Python code itself). Handing the model the exact compile command it'll be tested against means it can write code that's specifically compatible with those flags, rather than generic Rust/C++ that might not play nicely with, say, `panic=abort`.

`messages_for()` just wraps both into the list-of-dicts shape the OpenAI-style API expects:

```python
def messages_for(python):
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt_for(python)}
    ]
```

## 6. The actual porting call

```python
def port(model, python):
    client = clients[model]
    reasoning_effort = "high" if 'gpt' in model else None
    response = client.chat.completions.create(
        model=model, messages=messages_for(python), reasoning_effort=reasoning_effort
    )
    reply = response.choices[0].message.content
    reply = reply.replace('```cpp', '').replace('```rust', '').replace('```', '')
    return reply
```

A few things worth noting here:
- `reasoning_effort` is a parameter specific to OpenAI's reasoning-capable models (like GPT-5) — it's not a universal parameter every provider understands, so it's only set when `'gpt'` shows up in the model name, and left as `None` otherwise so non-GPT providers just ignore it.
- Even though the system prompt says "respond only with code," models still sometimes wrap their answer in a markdown code fence out of habit. The three `.replace()` calls strip those fences off (covering ` ```cpp `, ` ```rust `, and a bare ` ``` ` in case the model didn't tag the language) so the file that gets written is pure source code, not markdown.

## 7. Running the Python side safely-ish

```python
def run_python(code):
    globals_dict = {"__builtins__": __builtins__}

    buffer = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = buffer

    try:
        exec(code, globals_dict)
        output = buffer.getvalue()
    except Exception as e:
        output = f"Error: {e}"
    finally:
        sys.stdout = old_stdout

    return output
```

This runs whatever Python is in the left-hand panel using `exec()`. The tricky part is capturing what it prints: `sys.stdout` gets temporarily swapped out for an in-memory `io.StringIO()` buffer, so any `print()` calls inside the executed code write into that buffer instead of the terminal. Once execution finishes (or throws), stdout gets put back (the `finally` block guarantees this happens even if something goes wrong), and whatever ended up in the buffer gets returned to show in the UI. It's worth being honest that `exec()` on arbitrary code is not a real sandbox — this is fine for testing code I generated myself, but it's not something I'd expose to untrusted input.

## 8. Compiling and running the generated code

```python
def compile_and_run(code):
    write_output(code)
    try:
        subprocess.run(compile_command, check=True, text=True, capture_output=True)
        run_result = subprocess.run(run_command, check=True, text=True, capture_output=True)
        return run_result.stdout
    except subprocess.CalledProcessError as e:
        return f"An error occurred:\n{e.stderr}"
```

Straightforward: write the generated code to `main.rs`/`main.cpp`, compile it, then run the resulting binary — both as `subprocess.run()` calls. `check=True` means a non-zero exit code raises `CalledProcessError` instead of silently continuing, which gets caught so the compiler's actual error message (`e.stderr`) shows up in the UI instead of the app just crashing. This is the same pattern used to compile the C++ version in the earlier days of the week — it didn't need to change for Rust at all, since both languages produce a plain executable that runs the same way.

## 9. The test case: `python_hard`

I kept the harder of the two test cases from the course (a max-subarray-sum problem using a custom linear congruential generator instead of Python's built-in `random`) as the default value in the Python panel, rather than the simpler pi-estimation one. The LCG matters because it makes the random sequence fully reproducible and specified — a model can't just call a language's own random library and hope it lines up; it actually has to replicate the exact generator logic. That's a much better test of whether a model understands the algorithm versus just recognizing "this is a math loop, throw optimization flags at it."

## 10. The Gradio UI

```python
with gr.Blocks(css=CSS, theme=gr.themes.Monochrome(), title=f"Port from Python to {language}") as ui:
    with gr.Row(equal_height=True):
        with gr.Column(scale=6):
            python = gr.Code(label="Python (original)", value=python_hard, language="python", lines=26)
        with gr.Column(scale=6):
            cpp = gr.Code(label=f"{language} (generated)", value="", language="cpp", lines=26)
    ...
    convert.click(fn=port, inputs=[model, python], outputs=[cpp])
    python_run.click(fn=run_python, inputs=[python], outputs=[python_out])
    cpp_run.click(fn=compile_and_run, inputs=[cpp], outputs=[cpp_out])
```

`gr.Blocks` is the more flexible/manual Gradio layout API (as opposed to `gr.Interface`, which auto-generates a layout from a single function) — it lets me control exactly where each panel, button, and output box sits. Two `gr.Code` components hold the Python and generated code side by side with syntax highlighting, `gr.Row`/`gr.Column` with `scale=6` each keeps them evenly split, and the three `.click()` calls at the bottom are what actually wire buttons to functions: each one says "when this button is clicked, take these components' current values as input, run this function, and put the result into that output component." No manual state management needed — Gradio handles reading the current textbox contents and updating the output box automatically.

The `elem_classes=[...]` on each component (`"run-btn"`, `"convert-btn"`, `"py-out"`, `"cpp-out"`) are hooks for `styles.py` to target with custom CSS — that's covered below.

## 11. `system_info.py` — how it detects your machine

This file has one big job: build a dictionary describing the machine well enough that an LLM can write genuinely optimized, compatible code for it, without me having to type any of that out by hand.

- **`_run()`** — a safe wrapper around `subprocess.check_output()` that swallows errors and returns an empty string instead of crashing, since a lot of these commands (like checking for `nasm` or `lscpu`) might not exist on every OS.
- **`_os_block()`** — figures out the OS name, architecture, kernel version, and (on Linux) parses `/etc/os-release` for the distro name. It also checks for WSL (by looking for "microsoft" in `/proc/version`) and Rosetta 2 translation on Apple Silicon Macs, since both affect what "native" performance actually means.
- **`_cpu_block()`** — grabs the CPU brand string (different command per OS: `/proc/cpuinfo` on Linux, `sysctl` on macOS, PowerShell/WMIC on Windows), logical vs physical core counts, and a best-effort list of SIMD instruction sets available (AVX2, AVX512, NEON, etc.) — this is exactly the kind of detail that lets a model justify using `target-cpu=native` safely.
- **`_toolchain_block()`** — checks which compilers (`gcc`, `g++`, `clang`, MSVC's `cl`) and build tools (`cmake`, `ninja`, `make`) are actually installed and reports their version strings.
- **`retrieve_system_info()`** — the main entry point that bundles all of the above into one dict.
- **`rust_toolchain_info()`** — a separate, Rust-specific function that checks for `rustc`/`cargo`/`rustup`, the active and default toolchains, and which compile targets are installed. This one only gets called for the Rust path, since it doesn't matter at all when porting to C++.

All the individual `_run()` calls are wrapped in try/except internally, so if a command isn't available on a given OS, the info dict just has an empty string for that field instead of crashing the whole app.

## 12. `styles.py` — just CSS

This one's simple: a single `CSS` string full of CSS variables (`--py-color`, `--cpp-color`, etc.) and rules that get passed straight into `gr.Blocks(css=CSS, ...)`. The main effect is colour-coding — the Python output panel tints blue, the generated-code panel tints amber/gold, and the convert/run buttons get a subtle highlight on hover matching their colour. Nothing here talks to the model or affects behavior, purely visual polish so the two sides of the UI are easy to tell apart at a glance.

---

## Things I'd want to change if I extend this later

- Right now if compilation fails, the error just gets shown to me — an "agentic" version would feed that stderr back into a new prompt and let the model retry on its own.
- `reasoning_effort` is hardcoded to only fire for `'gpt'` in the model name — if I add another reasoning-capable provider later, that check will need to change too.
- `python_hard` is hardcoded as the default value in the UI. Might be nice to let it be a dropdown of a few different test cases (easy / medium / hard) instead of just one.
