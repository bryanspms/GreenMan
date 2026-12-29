# <span style="color: #2f6b3f;">Green Man</span>

|                         |                                |
|-------------------------|--------------------------------|
|<img src="assets/greenMan.png" alt="Green Man" width="600">|Green Man is a local Linux desktop assistant that connects to a local Ollama server and helps you interact with your desktop, files, and applications through a simple graphical interface. It is designed for privacy-conscious, local-first workflows. Built-in file tools are scoped to a selected workspace. Desktop input and window actions require approval, as do shell commands that are not plain file operations inside the workspace; file writes and simple file commands that stay inside the workspace run without prompts. Approvals can optionally be remembered until the app closes. |

## <span style="color: #2f6b3f;">Table of Contents</span>

- [Features](#features)
- [Architecture](#architecture)
- [Screen Shots](#screen-shots)
- [Requirements](#requirements)
  - [Wayland Requirements](#wayland-requirements)
- [Quick Start](#quick-start)
- [GNOME Wayland Window Control (optional)](#gnome-wayland-window-control-optional)
- [Microphone Dictation](#microphone-dictation)
- [Usage](#usage)
  - [Input Text Box Switches](#input-text-box-switches)
  - [Response Formatting with Markdown](#response-formatting-with-markdown)
  - [Dataset Recording, Export, and Fine-Tuning](#dataset-recording-export-and-fine-tuning)
  - [Animated face](#animated-face)
  - [Performance](#performance)
  - [Operational Limits](#operational-limits)
- [Project Layout](#project-layout)
- [Safety and Privacy](#safety-and-privacy)
- [Testing](#testing)
- [Versioning](#versioning)
- [Contributing](#contributing)
- [Help Me Help You](#help-me-help-you)
- [Currently In Development](#currently-in-development)
- [License](#license)
- [Attribution](#attribution)

## <span style="color: #2f6b3f;">Features</span>

- Local chat with Ollama
- Screenshot capture for desktop inspection
- User-approved desktop control for clicks and typing
- Workspace-scoped file tools, plus user-selected file attachments
- Read, write, and inspect files within a chosen folder
- Run shell commands with approval (simple file commands confined to the workspace, such as `mkdir`, are automatic)
- Optional spoken assistant responses with Markdown formatting support and saved volume, speed, and voice-pitch settings
- Markdown-formatted response text with bold, italic, code, headings, and blockquotes
- Collapsible Document Reader section for efficient screen space management
- Offline tic-tac-toe against Green Man, plus launchable Pong and Chess games
- Optional AI study dropdown (None/Pong/Chess) for vision-model game observation
- Optional **Record approved actions** toggle to save approved `(screenshot, prompt, tool_call)` pairs as a local JSONL dataset, plus `export_dataset.py` for stats, fine-tuning export, and Ollama evaluation
- Animated Green Man face that looks around, and speaks with a lip-synced mouth and expressive eyebrows, with status cues for loading, waiting, and recording (can be turned off)
- Optional spoken "Ready" after the Ollama model loads, including at startup
- Current-step highlighting for multi-line Desktop control requests
- Editable, persistent system prompt
- Support for both X11 and Wayland sessions
- Persistent local preferences for model, mode, workspace, voice setting, and face animations

The standalone Pong game is separate from Green Man. See the [Pong guide](./pong.md)
for installation, controls, rules, and tests.

Chess runs from `chess_game.py` next to `app.py` (legacy names `chess_py.py`/
`chess.py` are also accepted) and requires the optional `chess` package
(python-chess) in Green Man's Python environment:

```bash
.venv/bin/python -m pip install chess
```

Do not rename the game file to `chess.py` if it shadows the `chess` library
import; `chess_game.py` is the recommended name. Chess needs no Ollama model
to play manually; the AI Chess study does.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Architecture</span>

```mermaid
flowchart TB
    User[User]
    subgraph App[Green Man]
        UI[Tkinter interface]
        Markdown[Markdown transcript]
        Reader[Document reader]
        Face[Animated face]
        Visitors[Visitor animation plugins]
        Speech[Speech player]
        VisitorAudio[Visitor sound player]
        VisitorAssets[Visitor WAVs<br/>animation_plugins/audio/]
        Turn[Turn coordinator]
        Policy[Modes, tool policy, and approvals]
        Tools[Workspace and desktop tools]
        Memory[Persistent memory and action lessons]
        Preferences[User preferences]
        Recorder[Approved-action recorder]
        Apps[Application discovery and launch]
        Windows[GNOME and accessibility window adapters]
        Portal[Wayland portal adapter]
        Status[Progress, model, and system status]
    end
    Ollama[Local Ollama API]
    Workspace[Selected workspace]
    Data[Local XDG data]
    XDG[XDG Desktop Portal]
    PipeWire[PipeWire]
    SystemAudio[System audio output]
    Desktop[Linux desktop and installed applications]

    User --> UI
    UI --> Reader
    Reader --> Speech
    UI --> Markdown
    UI --> Turn
    UI --> Face
    Face --> Visitors
    Visitors -- sound requests --> VisitorAudio
    VisitorAudio -- reads --> VisitorAssets
    Turn --> Speech
    Speech -- audio levels --> Face
    Speech --> SystemAudio
    VisitorAudio --> SystemAudio
    UI --> Preferences
    Preferences --> UI
    UI -- /remember, /forget, /memories --> Memory
    Memory --> Turn
    Turn <--> Ollama
    Turn --> Policy
    Policy -- approved tool calls --> Tools
    Tools <--> Workspace
    Tools --> Apps
    Tools --> Windows
    Tools --> Portal
    Apps --> Desktop
    Windows --> Desktop
    Portal <--> XDG
    XDG <--> PipeWire
    XDG <--> Desktop
    Tools -- outcomes and reusable lessons --> Memory
    Policy -- approved examples, when recording is enabled --> Recorder
    Memory <--> Data
    Preferences <--> Data
    Recorder <--> Data
    Turn --> Markdown
    Status --> UI
```

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Screen Shots</span>

These examples use sample data. File pickers and message dialogs can look
different depending on the desktop environment.

### Main window

The main window shows the speech volume, speed, and voice pitch sliders. The
expanded Document Reader appears between Assistant mode and the conversation.

![Green Man main window with the Document Reader expanded](assets/screenshots/main.png)

### Eye Guide

![Eye Guide window showing the face's eye states](assets/screenshots/eye-guide.png)

### Edit system prompt

![System prompt editor](assets/screenshots/system-prompt.png)

### Request history

![Request history window](assets/screenshots/history.png)

### Confirm assistant action

![Example action approval dialog](assets/screenshots/approval.png)

### File and folder dialogs

**Choose a workspace**

![Workspace folder chooser](assets/screenshots/select-workspace.png)

**Choose a Piper voice model folder**

![Voice model folder chooser](assets/screenshots/select-voice-folder.png)

**Open a document**

![Document file chooser](assets/screenshots/select-document.png)

**Save output**

![Save output file dialog](assets/screenshots/save-output.png)

### Example error

![Unsupported document format error](assets/screenshots/document-error.png)

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Requirements</span>

- Python 3.10 or newer
- Tkinter
- A local Ollama server
- A Linux graphical session
- A model with vision for image analysis; Screenshot and Desktop control also
  require tool-calling support
- Microphone dictation uses Vosk and the default English speech model (setup below)

On Ubuntu, install Tkinter for the Python interpreter you use to run Green Man
if it is not already available:

```bash
sudo apt install python3-tk
```

Qwen3-VL requires Ollama 0.12.7 or newer. Check the installed version with
`ollama --version` and update Ollama only if it is older than that; restart the
Ollama server after updating.

### <span style="color: #2f6b3f;">Wayland Requirements</span>

On Wayland, Green Man uses the XDG Desktop Portal and PipeWire. If needed, install the required packages on Ubuntu:

```bash
sudo apt install gstreamer1.0-tools gstreamer1.0-pipewire gstreamer1.0-plugins-good pipewire-bin
```

For basic spoken responses, install `espeak-ng` or Speech Dispatcher:

```bash
sudo apt install espeak-ng
# Alternatively:
sudo apt install speech-dispatcher python3-speechd
```

For more natural, local neural speech, install Piper into Green Man's virtual
environment. Run these commands from the project folder after completing the
Quick Start setup; using `python3 -m pip` outside the virtual environment may fail
on Debian/Ubuntu with an externally-managed-environment error:

```bash
.venv/bin/python -m pip install piper-tts
```

Download one or more Piper `.onnx` voice models and their matching `.onnx.json`
configuration files with Piper's downloader. For example:

```bash
mkdir -p ~/.local/share/piper-voices
.venv/bin/python -m piper.download_voices en_US-lessac-medium \
  --data-dir ~/.local/share/piper-voices
```

By default, Green Man looks for models in `~/.local/share/piper-voices/` (or
`$XDG_DATA_HOME/piper-voices`). Select **Voice Model Folder** beside the **Voice** dropdown
to choose a different folder; the selection is remembered between sessions.
The dropdown lists the folder's `.onnx` files, with **System voice** as the first
and default choice, and refreshes when opened. Changing folders resets an
unavailable selected model to **System voice**. Launch Green Man with that same
environment so it can find Piper:

```bash
.venv/bin/python app.py
```

Browse [Piper voice models](https://huggingface.co/rhasspy/piper-voices) and
check the selected voice's license before using it. Green Man does not download
voice models automatically. Install an audio player (`pw-play`, `paplay`, `aplay`,
or `ffplay`) to play the generated speech. See Piper's
[CLI documentation](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md)
for additional options.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Quick Start</span>

```bash
git clone https://github.com/bryanspms/GreenMan.git
cd GreenMan
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull llama3.1:8b
ollama pull qwen3-vl:8b-instruct
python app.py
```

### Run from Visual Studio Code

Open the repository folder in VS Code and complete the setup above first so
`.venv` exists and has the required packages. The workspace configuration uses
`.venv/bin/python` and provides a **Run GreenMan** launch profile for
**Run > Run Without Debugging**. If the profile is not available, make sure
you opened the repository root and have the Python and Python Debugger
extensions enabled.

The default model is `llama3.1:8b`. Use a Qwen3-VL `-instruct` model for image
understanding and desktop control. The regular Qwen3-VL tags are thinking
variants; Ollama's API `think: false` setting does not disable their thinking.
If the 8B model is too slow, pull the smaller, typically faster 4B instruct model:

```bash
ollama pull qwen3-vl:4b-instruct
```

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">GNOME Wayland Window Control (optional)</span>

On GNOME Wayland, accessibility activation may be refused. The optional shell
extension enables reliable activation and closing by window title. Install it,
then log out and back in once:

```bash
cp -r gnome_extension/greenman-windows@greenman.local ~/.local/share/gnome-shell/extensions/
gnome-extensions enable greenman-windows@greenman.local
```

When the extension is running, Green Man uses it to close or activate the window
with the approved exact title. Without it, Green Man attempts to activate the
window through accessibility and uses a keyboard shortcut to close it. GNOME
Wayland may refuse accessibility activation, so title-based activation and
closing may not work without the extension.

After updating an existing installation, copy the updated `extension.js` into
the installed extension directory and reload the extension. GNOME may cache
the old JavaScript module until you log out and back in:

```bash
cp gnome_extension/greenman-windows@greenman.local/extension.js ~/.local/share/gnome-shell/extensions/greenman-windows@greenman.local/extension.js
gnome-extensions disable greenman-windows@greenman.local
sleep 2
gnome-extensions enable greenman-windows@greenman.local
```

The opt-in **AI study** dropdown (`None`/`Pong`/`Chess`) requires this updated
helper to check the game process and window focus. Pong study checks the Pong
process and keyboard focus; Chess study checks the Chess process and window
focus. See [pong.md](./pong.md#desktop-control-experiments) for the Pong
setup and limitations.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Microphone Dictation</span>

The microphone button beside the message field starts live, offline English
dictation. Click it again to stop; recognized phrases are added to the message
field as you speak. Audio is processed locally by Vosk.

Install the Python dependencies from the project folder:

```bash
.venv/bin/python -m pip install -r requirements.txt
sudo apt install libportaudio2 unzip
```

Download and extract the default small English model:

```bash
mkdir -p ~/.local/share
cd ~/.local/share
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip -q vosk-model-small-en-us-0.15.zip
rm vosk-model-small-en-us-0.15.zip
```

The app looks for the extracted model at
`~/.local/share/vosk-model-small-en-us-0.15`. Other languages can be used by
downloading a Vosk model and placing its extracted folder at that path.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Usage</span>

1. Choose a workspace folder. The chooser opens in the last selected workspace
   when it is still available, or in your home folder otherwise.
2. Select an assistant mode from the **Assistant mode** dropdown:
   - Questions only
   - Screenshot
   - Desktop control
   - Workspace files
   - Run command
   - Coding project

   Green Man remembers the last selected mode; the default is **Questions only**.
   **Screenshot** and **Desktop control** are available when the selected
   model supports both vision and tool calling.

   In **Workspace files** mode, file tool paths are relative to the selected
   workspace; `.` means the workspace root. Paths outside it are blocked.
   If the model tries to read or write a directory as a file, Green Man reports
   the mistake to the model so it can list the directory or choose a file.

   **Workspace approvals:** `write_file` and `write_files` run without a prompt
   because every path is resolved and must stay inside the workspace (symlinks
   that lead outside are rejected). A shell command runs without a prompt only
   when it is a single `mkdir`, `touch`, `cp`, `mv`, `rm`, `rmdir`, `ls`, `cat`,
   or `pwd` whose every path resolves inside the workspace, with no pipes,
   redirects, `&&`, `;`, variables, wildcards, or `--option=value` flags, and
   `rm`, `rmdir`, and `mv` never target the workspace root itself. Everything
   else, including interpreters, installers, network tools, and any path
   outside the workspace, still shows the approval dialog. Desktop actions are
   unchanged.

   Invalid `write_files` batches are blocked before approval or file changes,
   and the model receives the reason so it can retry with valid files.
   Clearly malformed Python and Markdown writes with literal `\n` sequences
   where line breaks belong are also blocked, without changing valid escapes.
   When a turn that wrote files finishes normally, the response lists the paths
   actually written; this receipt does not verify the project is complete or works.
   Green Man also compile-checks any written `.py` files and reports syntax
   results in the receipt (syntax only, not behavior). While a request is
   running, muted "•" lines in the response area (and the status bar) say what
   Green Man is doing: sending to the model, each tool action (file and command
   names are shown; typed text is not), waiting for your approval, retries,
   blocked or denied actions, command results, and test runs.
   Right-click the input for Cut, Copy, Paste and Select all, and the response
   area for Copy and Select all; Ctrl+A selects all in both, and Ctrl+C copies
   selected response text.
   **Stop** acts immediately: it closes the in-flight Ollama connection (even
   while the model is still generating), dismisses a pending approval dialog,
   and kills a running command.
   In **Coding project**
   mode, after files are written Green Man also finds `test_*.py` scripts in the
   workspace (skipping `.venv`, `venv`, `node_modules`, `__pycache__`) and runs
   them with the workspace `.venv` Python when present, using pytest if installed
   and `unittest` otherwise. The run uses the normal command approval, stops at
   30 seconds, and writes no bytecode files. If tests fail, the output is sent to the
   model for up to two fix attempts; the final answer states whether the tests
   passed, failed, timed out, or were not run. Code blocks in the
   transcript are shown verbatim, so `#`, `_`, and `*` are never stripped.
   After an empty batch, Green Man guides the model to write one file at a time;
   each individual write requires approval. Requests to continue creating files
   also receive this focused retry guidance when the model emits a text tool call.
   If a native tool-call retry still returns a single standalone JSON workspace
   tool call for a workspace file request, Green Man can recover it only if its
   structure and arguments match an available tool. A single `write_file` call
   can also be recovered when its content string contains unescaped line breaks,
   provided the rest of the call is unambiguous. Other malformed calls are not
   recovered. When a model prints a plan as text, only its leading `read_file` /
   `list_files` calls are recovered and run; everything after the first other
   call is discarded. The transcript reports recovery; normal workspace checks and
   approval settings still apply. Recovery does not validate code correctness.
   If a write retry instead returns ordinary text, the error includes a bounded
   preview labelled as unexecuted. That preview may contain workspace content;
   review it before sharing a transcript.
   If the model lists, reads, or views a file or folder that does not exist,
   Green Man returns a "Not found" result so the model can list the parent folder
   or create the file, instead of ending the request with an error.

   Every transcript entry, including live progress lines, begins with the local
   time in 24-hour `[HH:MM:SS]` format, so you can see how long each step took.

   On Wayland, **Screenshot** requests screen-capture access only; **Desktop
   control** also requests pointer and keyboard access.

   Use **list_windows** to locate windows by application and title, including
   windows behind Green Man. Use **activate_window** to bring one forward,
   **close_named_window** to close it, and **list_applications** /
   **launch_application** to open an installed desktop app. Green Man shows the
   resolved window or app in its approval dialog before activation, closing, or
   launch. After a launch, Green Man reports the exact title of a newly opened
   window, or asks the model to use **list_windows** if none appeared.

   If a window name does not match exactly, Green Man tries a fuzzy match. It
   selects a window only when one is clearly the best match; otherwise it lists
   the closest windows so an exact title can be chosen. The approval dialog
   shows the resolved window.

   For controls inside a window, activate it first, then use a fresh screenshot
   for clicks and typing. Closing a window by title uses the GNOME Shell
   extension when it is available; otherwise Green Man attempts to activate the
   window through accessibility and sends the standard close shortcut. A close
   request checks whether the window remains in a window list, which does not
   prove that the entire application process has exited. Screenshots after visual
   clicks and typing are saved to
   `~/.cache/greenman/last-desktop-verification.jpg`; **desktop screenshots may
   contain private information.**

     ```mermaid
     flowchart TD
         A[Desktop-control request] --> B{Action}
         B -- Open app --> C[list_applications]
         C --> D[Resolve one installed application]
         D --> E{Approve launch?}
         E -- No --> Z[Stop without launching]
         E -- Yes --> F[launch_application]
         F --> G[list_windows to identify and verify the opened window]

         B -- Find, close, or interact --> H[list_windows]
         H --> I[Match exact title, application, or unambiguous fuzzy result]
         I --> J{Action}

         J -- Close --> K{Approve exact window?}
         K -- No --> Z
         K -- Yes --> L[Use GNOME Shell extension when available]
         L --> M{GNOME close available?}
         M -- No --> N[Activate through accessibility and send close shortcut]
         M -- Yes --> O[Send close request]
         N --> P[list_windows to check whether the window remains]
         O --> P

         J -- Interact --> Q{Approve activation?}
         Q -- No --> Z
         Q -- Yes --> R[Activate or focus the selected window]
         R --> S[Capture a fresh screenshot]
         S --> T[Model chooses coordinates or text for the next action]
         T --> U{Approve click, typing, or key input?}
         U -- No --> Z
         U -- Yes --> V[Send input through the approved desktop adapter]
         V --> W[Capture verification screenshot]
         W --> X[Inspect the result before continuing]

         G --> Y[Optionally record the approved action and learn a reusable outcome]
         P --> Y
         X --> Y
     ```

   Drop one file onto the message field to attach it to your next question.
   Supported files include UTF-8 text and source files, PDF, DOCX, ODT, EPUB,
   PNG, JPEG, and WebP. Extracted document text must fit within 20 KB; input
   files are limited to 10 MB, and images to 25 megapixels. Scanned documents
   without extractable text are not supported. Use **Clear attachment** to
   remove the pending attachment.

   For an editable project, choose **Coding project** and a model with
   completion and tool calling (for example `qwen2.5-coder:7b`), then drop a
   ZIP or TAR archive. TAR archives may be uncompressed or compressed with
   gzip, bzip2, or xz (`.tar`, `.tar.gz`, `.tgz`, `.tar.bz2`, `.tbz2`,
   `.tar.xz`, `.txz`, and compressed TAR files named `.gz`, `.bz2`, or `.xz`).
   After confirmation, Green Man creates a new folder named after the archive
   in the selected workspace; it never overwrites an existing folder. Only
   supported UTF-8 text and source files are extracted; hidden files, common
   dependency/build folders, and other file types are skipped and counted in
   the confirmation. Archives are limited to 500 entries and 5 MB expanded;
   decompressed TAR containers are limited to 7 MB including headers and padding.
   Unsafe paths, links, encrypted entries, and invalid text are rejected. The
   project is not executed during extraction. After extraction, Green Man asks
   whether to change the workspace to the new folder; choosing Yes updates and
   saves the workspace, and choosing No keeps the current one (the project then
   stays in a subfolder, and the workspace must not change before you send).
   Clearing the attachment does not delete the extracted folder. Edits and commands follow the
   workspace approval rules described under Workspace approvals. Check the project for sensitive information before sharing it.
   Single UTF-8 text files compressed with gzip, bzip2, or xz can also be
   attached as context when their original filename retains a supported text
   extension (for example, `notes.txt.xz`).

   Image attachments require a model with vision, such as `qwen3-vl:8b`.
   Other attachments require a completion model, such as `llama3.1:8b`.
   **Questions only** works for image and document analysis; other modes also
   require tool support. Drops are refused if model capabilities cannot be
   verified or do not satisfy the selected mode and file type. Set **AI study**
   to **None** when using attachments.
3. Choose the Ollama model.
   The dropdown lists models installed on the configured Ollama server, even
   if they are not currently loaded into memory. It refreshes at startup, when
   opened, and when the API URL changes. Newly installed models may take a moment
   to appear; reopen the list if necessary. The list shows each model's reported
   capabilities, such as **vision** and **tools**, as they become available.
   If a check fails, the model is marked **capabilities unavailable** and the
   status shows the error.
   Green Man checks the model capabilities reported by Ollama. It disables
   **Screenshot** and **Desktop control** when Ollama reports that vision or
   tool-calling support is missing. **view_image** is omitted from **Workspace
   files** when Ollama reports that the model lacks vision. If the capability
   check fails, Green Man reports the error instead of concluding that the
   model lacks those capabilities.
4. Optionally enable **Read responses aloud** and choose **System voice** or an
   installed Piper voice from the **Voice** dropdown.
5. Use **Edit system prompt…** beside the read-aloud checkbox to customize the
   instructions sent to the model. Saving applies the prompt to the current chat
   and future chats, and stores it in local preferences.
6. Send your request.

The **Ollama model** and **Local API URL** fields are at the top right, beside the
face. Green Man loads the selected model when it starts and whenever you change
it, shows "Loading ..." in the status line, and says "Ready" when it is loaded
(only if **Read responses aloud** is on). Controls are disabled while a model
loads.
If the model list cannot be retrieved, the status line reports the error and the
current selection is retained. The list is not a request to download models;
install them separately with Ollama. If Ollama was stopped when Green Man
started, start Ollama and reopen the model dropdown to refresh the list.

The bottom of the window shows CPU temperature and utilization and GPU
utilization when available, updating continuously. Elapsed time counts
during a request and resets to 00:00 when the request finishes.

In **Desktop control** mode, a request with several lines is treated as a list of
steps. The line for the step currently being performed is highlighted in the
transcript, and the highlight clears when the task finishes. Which line is
highlighted is a best guess based on the tool the model runs (for example, a
`press_key` call for Enter matches the line "Send the Enter key"), so it can lag
by a line but never moves backwards. Single-line requests show no highlight.

The **Save as .txt** button appears in the top right of the transcript only while
the pointer is over it.

Click **View History** (beside **Edit system prompt…**) to see every request sent
during the current session, numbered and time-stamped. The history is kept in
memory only: it survives **New chat** but is cleared when Green Man closes.

### <span style="color: #2f6b3f;">Input Text Box Switches</span>

Switches entered in the message box are local commands and are handled without
sending the command to Ollama. Start the switch with `/` as the first
non-whitespace character. Switch names are case-sensitive.

| Switch | Syntax | Description | Example |
| --- | --- | --- | --- |
| `/remember` | `/remember <fact>` | Saves a durable fact for future sessions. Entering the same fact again reinforces the existing memory instead of creating a duplicate. | `/remember I prefer concise answers.` |
| `/forget` | `/forget <ID or text>` | Removes every memory whose ID exactly matches the value or whose fact contains the supplied text. Matching ignores case. | `/forget concise answers` |
| `/memories` | `/memories` | Displays the most recent 50 saved memories, including each memory's ID, category, and use count. | `/memories` |

The assistant can also use its `remember_fact` tool for stable preferences,
project context, corrections, and repeatable workflows when those details are
useful in future sessions. Green Man does not save raw conversation history or
secrets automatically. Up to 40 relevant memories are selected for each
request (within a 6,000-character cap); each new fact is limited to 500
characters. The full store is kept at
`~/.local/share/local-green-man-assistant/memories.json` under the standard
XDG data directory. Retrieval combines keyword matching with local semantic
embeddings, category, use count, and recency. Install the embedding model with
`ollama pull nomic-embed-text:v1.5`. Green Man sends saved facts and the latest
request to the configured local Ollama server to generate embeddings; it keeps
the fact embeddings only in an in-memory index, rebuilt when the app restarts.
It does not store request or conversation embeddings. If embeddings are
unavailable, Green Man warns in the transcript and uses keyword ranking instead.

Past tool-action logs (the `action_episode` category) are kept for reference but
are not added to prompts, so file names from an earlier project do not pull a new
request back to it. Durable facts and lessons are still used, and the assistant is
told that your latest request is authoritative. Within one chat, earlier messages
are still sent in Coding project and Workspace files modes; use **New chat** when
switching projects.

To dictate, click the microphone icon to start listening, speak, then click it
again to stop. Review or edit the recognized text before sending.

Spoken responses are disabled by default. The voice selection is saved with your
local preferences. Common Markdown formatting marks and emoji are omitted from
speech without changing the displayed response. **System voice** uses
`espeak-ng`, `espeak`, or `spd-say` from Speech Dispatcher. Click **Stop speaking**
to interrupt the current response
without turning off spoken responses; closing Green Man also stops playback.
While a response is playing, use the green **Pause** button beside **Stop
speaking** to pause, then **Play** to resume. Speech Dispatcher may finish the
current sentence before pausing and requires the system `python3-speechd`
package. Green Man controls only its own Speech Dispatcher connection.

### <span style="color: #2f6b3f;">Response Formatting with Markdown</span>

Chat responses support **Markdown formatting** for better readability. The response text area renders the following Markdown syntax:

| Format | Syntax | Example |
|--------|--------|---------|
| **Bold** | `**text**` or `__text__` | **This is bold** |
| *Italic* | `*text*` or `_text_` | *This is italic* |
| `Code` | `` `text` `` | `code snippet` |
| Heading 1 | `# Heading` | # Large heading |
| Heading 2 | `## Heading` | ## Medium heading |
| Heading 3 | `### Heading` | ### Small heading |
| Blockquote | `> text` | > Quoted text |

**Styling Details:**
- Bold text uses a bold font weight
- Italic text uses an italic font style
- Code snippets display with a light gray background and purple text
- Headings scale in size from Heading 1 (largest) to Heading 3 (smallest)
- Blockquotes display in italic, light gray text

When responses are **read aloud**, Markdown formatting syntax is automatically stripped to produce clean, natural speech without reading special characters. The formatted display is preserved in the response text area while the voice hears only the plain content.

You can also **collapse the Document Reader** section to save screen space by clicking the collapse button (▼) in the Document Reader header. The collapse state is remembered between sessions.
Use the **Play game** dropdown below **Clear attachment** to launch **Tic-Tac-Toe**,
**Pong**, or **Chess**; it resets to **None** after each selection. Tic-Tac-Toe opens a
modal window: you play X against a built-in opponent, with **New game** and
**Close** controls. Pong opens separately and requires the optional Pygame
package in Green Man's Python environment; see the [Pong guide](./pong.md).
Chess opens separately in its own window and requires the optional `chess`
(python-chess) package; Green Man looks for `chess_game.py` next to `app.py`
(`chess_py.py`/`chess.py` also work) and reports a clear status message if the
file or dependency is missing. Selecting **Chess** while it is already running
reports that it is already running. None of the games need Ollama to play
manually. The dropdown is disabled during model loading and
active chat requests.

Use the **AI study** dropdown beside it (defaults to **None**) to save space
while enabling continuous vision-model observation: select **Pong** or **Chess**,
launch that game from **Play game**, switch to **Desktop control** mode with a
vision + tool-calling model on GNOME Wayland, type a prompt, and send. Pong
study drives the right paddle with `i`/`k` key holds; Chess study clicks board
squares (select the piece, then its destination) and each study logs model
observations to the transcript with per-action approval.
Use **Previous Chunk** and **Next Chunk** to stop the current speech and begin
reading the adjacent chunk. The buttons are disabled at the beginning and end
of the document, respectively. **Send** is disabled while reading, including
when paused; stop or finish reading before sending a message.

### <span style="color: #2f6b3f;">Dataset Recording, Export, and Fine-Tuning</span>

Green Man can act as its own local dataset generator. Check **Record approved actions** on the right side of the **Assistant mode** bar (off by default, saved in local preferences) to log every user-approved tool call—including Desktop control actions, file writes, shell commands, and AI Pong/Chess study moves.

Each approved action appends one JSON line to:

```text
~/.local/share/local-green-man-assistant/dataset/approved_actions.jsonl
```

Matching screenshots (when available) are saved as separate PNG/JPEG files in:

```text
~/.local/share/local-green-man-assistant/dataset/images/
```

#### Inspecting, exporting, and benchmarking (`export_dataset.py`)

Use `export_dataset.py` (standard library only) to inspect your collected data, export it for fine-tuning, or benchmark local Ollama models against your approved actions:

1. **View dataset statistics:**
   ```bash
   .venv/bin/python export_dataset.py stats
   ```
2. **Export for fine-tuning:**
   - **OpenAI / Unsloth / Qwen-VL / Axolotl format** (with deduplication and a 10% validation split):
     ```bash
     .venv/bin/python export_dataset.py export \
       -f openai \
       -o finetune.jsonl \
       --deduplicate \
       --val-split 0.1
     ```
     Add `--embed-images` if your trainer expects inline base64 data URIs instead of local file paths, `--require-image` to skip text-only entries, or `--source chess_study` / `--source pong_study` to export a single domain.
   - **ShareGPT / LLaMA-Factory format:**
     ```bash
     .venv/bin/python export_dataset.py export -f sharegpt -o llamafactory.jsonl
     ```
3. **Evaluate a local Ollama model against your recorded actions:**
   ```bash
   .venv/bin/python export_dataset.py eval \
     -m qwen3-vl:8b-instruct \
     --report eval_8b.json
   ```
   This replays each saved `(screenshot, prompt)` pair at `temperature=0.0`, scores tool-name and exact-argument accuracy (ignoring free-text `observation` wording), and reports average tokens/second.

#### Next steps: Fine-tuning a local model with the exported dataset

Once you have curated and exported your dataset (for example, `finetune_train.jsonl` and `finetune_val.jsonl`), you can LoRA fine-tune a local vision-language model such as `Qwen3-VL-4B-Instruct` or `Qwen3-VL-8B-Instruct` and load it back into Ollama:

1. **Audit your data first:** Open `approved_actions.jsonl` (or your exported JSONL) and remove any noisy, accidental, or privacy-sensitive desktop entries before training.
2. **Train a LoRA adapter:**
   - **Unsloth / Axolotl:** Point your training config at `finetune_train.jsonl` (exported with `-f openai`) and `finetune_val.jsonl` as the evaluation set.
   - **LLaMA-Factory:** Export with `-f sharegpt`, register `llamafactory.jsonl` in `dataset_info.json`, and run a multimodal LoRA SFT job.
3. **Merge and convert to GGUF:** Merge the LoRA weights into the base model and convert/quantize the result (for example, `Q4_K_M` or `Q8_0`) using `llama.cpp` or Unsloth's built-in GGUF exporter.
4. **Import into Ollama:** Create a `Modelfile` pointing to your GGUF file:
   ```dockerfile
   FROM ./greenman-qwen3-vl-8b-q4_k_m.gguf
   ```
   Then register and test it:
   ```bash
   ollama create greenman-vl:8b -f Modelfile
   .venv/bin/python export_dataset.py eval -m greenman-vl:8b --report eval_finetuned.json
   ```
5. **Use in Green Man:** Reopen the **Ollama model** dropdown in Green Man and select `greenman-vl:8b`.

### <span style="color: #2f6b3f;">Animated face</span>

The Green Man face at the top left is drawn with Tkinter. By default he blinks and
twitches his nose now and then, and his eyes glance around while idle. While a
response is spoken aloud, he wears reading glasses, his eyes settle on the user,
his mouth opens and closes, and his eyebrows lift for emphasis. The glasses
disappear when he stops speaking.

After 60 seconds without activity in the app, Green Man blinks slowly three
times and yawns with half-closed eyes before closing them, putting on his sleep
hat, and letting sleepy Z's float from his mouth. His sleep outfit depends on
the computer's local month:

| Month | Sleep outfit |
| --- | --- |
| January | Sequined New Year's party hat |
| April | Bunny ears |
| July | Uncle Sam hat |
| October | Red devil horns and a grooved, carved jack-o'-lantern with a candle inside |
| November | Black pilgrim hat with a silver buckle |
| December | Red Santa hat and reindeer antlers |
| Other months | Green nightcap |

The outfit updates if the month changes while he is asleep and disappears when
he wakes.
Mouse or keyboard activity interrupts this sequence or wakes him. He stays
awake while loading a model, waiting for a response, recording, or speaking,
and the idle countdown restarts when those activities finish.

With the main window focused, these hidden shortcuts trigger animations:

| Shortcut | Animation | Conditions |
| --- | --- | --- |
| **Ctrl+Shift+Z** | Start the usual blink-and-yawn sleep sequence immediately. | Animations must be enabled; Green Man must not already be sleeping, falling asleep, loading, waiting, recording, or speaking. Subsequent mouse or keyboard activity interrupts or wakes him. |
| **Ctrl+Shift+A** | Preview the next visitor: a bee, fly, moth, butterfly, bird, owl, woodpecker, spider, or ants. | Animations must be enabled; nothing happens while another visitor or its web is present. |

His eyes also show what the app is doing:

| State | Eyes |
| --- | --- |
| Model loading | Pupils move in a circle without blinking |
| Waiting for a response | Eyes turn yellow and look fully left and right |
| Microphone recording | Eyes turn red |
| Speaking | Eyes look forward behind reading glasses |
| Sleeping | Slow blinks and a yawn after a minute of inactivity, then closed eyes |

Select **Eye Guide** below the title beside Green Man to open a small window
showing examples of these states, along with idle and speaking eyes. Its
examples stop moving when animations are turned off. Close the guide with its
**Close** button or Escape before returning to the main window.
Adjust **Speech volume** with the slider below **Eye Guide**; this setting changes
spoken responses without changing the computer's system volume.
It defaults to 100% and remembers the last selected level.
For Piper, adjustments also affect speech already playing. System voice engines
apply the setting when the next speech segment starts.
Use **Speech speed** below the volume slider to slow speech to 50% or speed it
up to 200%; 100% is the voice's normal rate. The exact change depends on the
voice and speech engine. The saved setting applies to the next spoken response
or document-reading segment, not to audio already playing.
Use **Voice pitch** below the speed slider to lower or raise the selected
voice's pitch from 50% to 150%; 100% keeps the normal pitch. The setting is
remembered and applies to the next spoken response or document-reading segment.
The note beneath the sliders reminds you that speed and pitch changes take effect
with the next speech segment.
The exact result depends on the voice and engine. Adjusting pitch for Piper
voices requires `ffmpeg` (for example, `sudo apt install ffmpeg`); at 100% it
is not required. Piper pitch processing preserves the approximate speech speed.

Untick **Green Man Animations** (beside **Read responses aloud**) to keep the face
still and neutral: no blinking, nose twitching, glancing, sleep animation, lip
movement, colored eyes, or occasional bee, fly, moth, butterfly, bird, owl, woodpecker,
spider, or ants. The choice is saved in local preferences; it is on by default.
The visitors appear in a random order, with each appearing once before the order
is shuffled again.
The same visitor can appear twice in a row across two shuffled groups.
The bird flaps its wings and can be blue, red, yellow, black, or brown. The owl is brown and more than twice the
birds' size, with ear tufts, a pale facial disc, big yellow eyes, and broad feathered
wings that flap slowly. A new
visitor arrives after a random delay of one to five minutes, starting after the
previous visit finishes. The bee, fly, moth, and butterfly occasionally perform a
loop-de-loop; the birds and owl do not. The woodpecker lands on the tree, pecks for
three seconds, and flies away. The spider arrives from either side, builds a
web, and leaves before the web falls and dissolves. A line of 20 ants travels
up or down the tree across Green Man's face. Visitors can appear in any
state without interrupting his activity. The bee and fly buzz during their
flight, the moth and butterfly flutter, the flying bird gives one of five
randomly selected tweets, the flying owl hoots, the woodpecker plays a pecking sound while it
pecks, and the ants march to a fast, high-pitched drumbeat.
These local visitor sounds are independent of
**Read responses aloud** and **Speech volume**, and stop when animations are
disabled. Their playback level is 75% of their original level, before the
computer's system volume is applied. Playback requires `pw-play`, `paplay`,
`aplay`, or `ffplay`; errors appear in the status line. The pecking sound is
adapted from E1754's
[Pileated Woodpecker recording](https://commons.wikimedia.org/wiki/File:Pileated_Woodpecker.webm)
([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)); a tap was
filtered and repeated to match the animation. The five tweets are filtered
excerpts from Jidanni's [huamei calls](https://commons.wikimedia.org/wiki/File:Upbeat_huamei_bird_calling.oga)
(CC0 1.0). The bee and fly buzzes, flutter, and ant drumbeat are synthesized.

#### Adding visitor animation plugins

See the [visitor plugin guide](./VISITOR_PLUGINS.md) for instructions on adding
or removing plugins, the plugin lifecycle, and a complete Firefly example.
Built-in plugin modules are in `animation_plugins/`, and all visitor WAV files
are in `animation_plugins/audio/`.

With a Piper voice, the mouth follows the loudness of the generated audio, so it
matches the actual speech. With the **System voice** engines (`espeak-ng`,
`espeak`, `spd-say`) the audio is not available to analyze, so the mouth moves at
a steady rhythm instead. If the mouth seems ahead of or behind the voice, adjust
`MOUTH_SYNC_LATENCY_SECONDS` in `face.py`.

[Back to TOC](#table-of-contents)

### <span style="color: #2f6b3f;">Performance</span>

Desktop control advances one tool call per model response. Visual actions are
followed by a fresh screenshot; window launches and title-based closes are
checked with window listings. The `press_key` tool can request a hold of 0.02
to 2 seconds instead of a short tap; desktop action approval still applies.
Input goes to the currently focused window. Ordinary Desktop control is not a
continuous game-playing mode and remains subject to the limits below. The
separately enabled AI study modes (Pong/Chess) use their own loops. Speed depends
on the model running on a GPU. Check with `ollama ps`: the PROCESSOR column
should show GPU, not `100% CPU`.

On older NVIDIA cards (for example Pascal, such as a GTX 1070), a recent Ollama
may pick its CUDA 13 backend, which does not support them, and silently fall back
to CPU. Forcing the CUDA 12 backend with `OLLAMA_LLM_LIBRARY=cuda_v12` fixed this
in testing. For the snap install, set it with a systemd drop-in, because the snap
does not expose that option:

```bash
sudo systemctl edit snap.ollama.listener.service
# add:
# [Service]
# Environment=OLLAMA_LLM_LIBRARY=cuda_v12
sudo systemctl restart snap.ollama.listener.service
```

A snap update may replace the service file, so repeat this if the GPU stops being
used. Smaller models such as `qwen3-vl:4b-instruct` fit fully on an 8 GB GPU.

[Back to TOC](#table-of-contents)

### <span style="color: #2f6b3f;">Operational Limits</span>

These limits are enforced by Green Man. A token budget is a maximum amount the
model may generate, not a requirement to use the full amount.

| Area | Limit | Notes |
|------|-------|-------|
| File reads | 1,000,000 bytes (1 MB) | `read_file` rejects larger UTF-8 text files. |
| Attached or viewed images | 10,000,000 bytes (10 MB) | Images may use PNG, JPEG, or WebP formats. |
| Screenshots | 1,024 pixels on the longest edge | Larger captures are resized before they are sent to the model. |
| Batch file writes | 1-50 files per `write_files` call | The `files` list must be non-empty, and every entry needs `path` and `content`. Use `write_file` for large or existing source files. |
| Text response output | 4,096 tokens | Applies to ordinary text and image responses. |
| General tool-call output | 2,048 tokens | Applies to tool calls that are not in a file-writing mode. |
| File-writing tool output | 8,192 tokens | Used when `write_file` or `write_files` is available, so complete file contents are less likely to be truncated. |
| Image tool-call output | 1,024 tokens | Applies to image-based tool calls unless a file-writing tool is available; limits thinking and coordinate/action output. |
| Text request context | 16,384 tokens | Used for text-only tool requests, including file-writing modes. |
| Image request context | 4,096 tokens by default | Selectable values are 2,048, 4,096, 8,192, 16,384, or 32,768. The saved choice overrides the default; `GREENMAN_IMAGE_CONTEXT_TOKENS` supplies a default when no valid choice is saved. |
| Automatic text continuations | 2 | A length-limited plain-text answer may be continued at most twice. |
| Desktop tool rounds | 14 per request | Green Man stops rather than continuing an unbounded Desktop control sequence. One tool is executed from each model response. |
| Coding project tool rounds | 40 per request | Coding tasks receive more rounds for discovery, edits, repeated verification, and a final summary. Approved file changes remain in place if the limit is reached. |
| Ollama capability request | 15-second timeout | Used when checking model metadata and capabilities. |
| Normal Ollama request | 180-second timeout | Used for standard chat requests. |
| Ollama file-writing tool request | 900-second timeout | Fits a maximum-length (8,192-token) file write on slow local models. Use Stop to cancel. |
| Ollama request with images | 360-second timeout | Gives vision requests and their tool calls more time. |
| Shell commands | 30-second timeout; 12,000 displayed characters | Longer command output is truncated in the result. The command is not a sandbox. |
| Key holds | 0.02-2 seconds | Used by the Desktop control `press_key` tool. |
| Wait actions | 1-30 seconds | Desktop `wait` durations are clamped to this range. |
| Pong study key holds | 0.02-0.5 seconds | Separately enforced by the Pong study loop. |
| Persistent memory store | 2,000 items | Old action episodes are evicted first; durable facts are retained preferentially. Action episodes are never injected into prompts. |
| Memory injected into a request | 40 items and 6,000 characters | Only relevant selected memories are included in the system context. |
| `/memories` display | Most recent 50 items | The command reports the total stored count even when some entries are not displayed. |

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Project Layout</span>

| Path | Purpose |
|------|---------|
| `app.py` | Application composition, Tkinter UI, model conversations, tool execution, approvals, and turn coordination |
| `assistant_policy.py` | System prompts, tool schemas, assistant modes, model limits, and message compaction |
| `config.py` | Shared response-length configuration |
| `ollama_client.py` | Local Ollama URL validation, model discovery, loading, capability checks, and error reporting |
| `preferences.py` | Persistent workspace, model, mode, voice, animation, and recording preferences |
| `request_policy.py` | Tool-call detection, request classification, desktop-step tracking, and required-tool checks |
| `file_attachments.py` | Dropped-file type detection, bounded reads, safe ZIP/TAR validation and extraction, document-text extraction, and context formatting |
| `workspace.py` | Workspace selection, path containment, and safe path resolution |
| `system_utils.py` | CPU/GPU status, timing/history formatting, screenshots, image preparation, and coordinate scaling |
| `memory.py` | Thread-safe persistent facts, relevance selection, deletion, and reusable action-outcome lessons |
| `dataset_recorder.py` | Thread-safe JSONL and screenshot recording for approved actions |
| `export_dataset.py` | Dataset statistics, fine-tuning export, and Ollama evaluation CLI |
| `document_reader.py` | PDF, EPUB, DOCX, TXT, Markdown, HTML, and ODT extraction with reading-session chunking |
| `document_reader_ui.py` | Collapsible document-reader controls, local folder/collapse preferences, file selection, progress, and synchronized read-aloud behavior |
| `markdown_text_widget.py` | Markdown rendering in the Tkinter transcript and speech-safe Markdown stripping |
| `face.py` | Animated eyes, mouth, eyebrows, expressions, loading cues, and audio-driven lip sync |
| `visitor_plugins.py` | Visitor plugin contract, sound context, and plugin discovery |
| `animation_plugins/` | Built-in visitor animations and their WAV assets in `audio/` |
| `speech.py` | Piper and system-speech playback, pause/resume, volume controls, and loudness envelopes |
| `speech_dispatcher_helper.py` | Speech Dispatcher compatibility helper process |
| `desktop_applications.py` | Installed desktop-application discovery, matching, and launching |
| `wayland_portal.py` | Wayland screenshot, pointer, keyboard, and restore-token access through XDG portals |
| `gnome_shell_windows.py` | Optional GNOME Shell extension client for exact window listing, activation, focus checks, geometry, and closing |
| `window_accessibility.py` | AT-SPI window discovery, fuzzy matching, focus, and close fallback |
| `gnome_extension/` | Green Man GNOME Shell extension used by `gnome_shell_windows.py` |
| `chess_game.py` | Standalone Chess game and AI-study target; requires optional `chess` |
| `pong.py` | Standalone Pong game and AI-study target; requires `pygame` |
| `tic_tac_toe.py` | In-app tic-tac-toe game |
| `requirements.txt` | Python runtime and optional feature dependencies |
| `assets/` | Application images, screenshots, icons, and architecture artwork |
| `VISITOR_PLUGINS.md` | Guide to adding, removing, and coding visitor plugins |
| `test_*.py` | Unit and integration coverage for the application and its supporting modules |
| `DOCUMENT_READER*.md` | Document Reader usage, implementation, and quick-start documentation |
| `pong.md` | Pong installation, controls, rules, and testing guide |
| `IMPLEMENTATION_SUMMARY.md` | Development implementation notes |
| `BUGFIXES.md` | Historical bug-fix notes |
| `README.md` | Main user, setup, architecture, safety, and contributor documentation |

The app prompts before desktop input, window activation/closing, app launches,
file writes, and shell commands. You can choose to remember desktop-action
approval until the app closes.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Safety and Privacy</span>

Green Man includes safeguards to keep operations transparent and controlled:

- File tools are limited to the selected workspace. Files deliberately dropped
  into the message field may come from elsewhere on the computer.
- File writes require approval
- Desktop input, window activation/closing, and app launches require approval;
  that approval can be remembered until the app closes
- Shell commands require approval
- Prompts, attached file contents, and desktop screenshots used in a request are sent
  to the configured Ollama instance. Green Man accepts only plain-HTTP URLs
  using `localhost`, `127.0.0.1`, or `::1`.
- Desktop verification screenshots are also saved locally at
  `~/.cache/greenman/last-desktop-verification.jpg`.
- When **Record approved actions** is enabled, approved prompts, tool arguments,
  and screenshots are saved locally under
  `~/.local/share/local-green-man-assistant/dataset/`. Review and redact
  sensitive entries before sharing or training on the dataset.

This is not a sandbox. Approved commands can still affect other parts of the system if the user explicitly allows them.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Testing</span>

```bash
.venv/bin/python -m unittest
```

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Versioning</span>

The main window title shows the tag selected by `git describe` from the tags
reachable from the checked-out commit. Set or bump the release tag with:

```bash
git tag -a v1.0.0 -m "Version 1.0.0"
git push origin v1.0.0
```

When no tag is available, such as in a copy without Git history, the title shows `dev`.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Contributing</span>

Contributions are welcome. Please open a pull request with a clear explanation of the change and its purpose.

[Back to TOC](#table-of-contents)

## <span style="color: #2f6b3f;">Help Me Help You</span>

Green Man is independently built and maintained, and developing it takes time—especially testing desktop integrations and keeping it reliable across Linux setups. Your support helps me continue improving the project, fixing issues, and keeping it free and local-first. If Green Man is useful to you, a contribution is greatly appreciated.


<a href="https://www.buymeacoffee.com/bryanspms" target="_blank">
  <img src= "assets/BuyMeAcoffee-qrCode.png" alt="Buy Me A Coffee" width="180">
</a>
&nbsp;&nbsp;
<a href="https://www.buymeacoffee.com/bryanspms" target="_blank">
  <img src= "assets/BuyMeAcoffee.gif" alt="Buy Me A Coffee" width="180">
</a>

[Back to TOC](#table-of-contents)


## <span style="color:#2f6b3f;">Currently In Development</span>

- Stream responses into sentence-by-sentence speech
    - Right now, _chat_once sends "stream": False to Ollama, so Green Man waits for the full reply before rendering it to MarkdownText or starting SpeechPlayer. Switching conversational replies to streaming and piping each finished sentence to Piper as it arrives would cut perceived latency dramatically and make the animated face feel even more alive.   

- Add structured evaluation logs for AI Study mode
    - Since Pong and Chess study modes already log model observations to the transcript, writing a lightweight CSV or JSON summary per session (tracking model name, average tok/s, total turns, and how often the model tries an illegal move in Chess or loses track of the ball in Pong) would let us quantitatively benchmark 4b vs. 8b—or compare a stock model against one we fine-tune ourself.   

[Back to TOC](#table-of-contents)


## <span style="color:#2f6b3f;">License</span>

Green Man is licensed under the [MIT License](LICENSE). Copyright (c) 2026
Bryan Price. See the license file for the full terms.

[Back to TOC](#table-of-contents)

## <span style="color:#2f6b3f;">Attribution</span>

If you build upon Green Man, attribution is appreciated:

> Based on GreenMan (github.com/bryanspms/GreenMan) by Bryan Price

[Back to TOC](#table-of-contents)