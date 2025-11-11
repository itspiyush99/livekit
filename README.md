# SalesCode.ai - LiveKit Interruption Handler

This is my submission for the SalesCode.ai Final Round Qualifier. It adds an intelligent interruption-handling layer to the LiveKit Agents framework, built as a non-invasive extension.

### Implementation Overview

* **File:** `examples/voice_agents/salescode_agent.py`
* **Class:** `InterruptibleAgent(Agent)`

I created a custom `InterruptibleAgent` class that subclasses `livekit.agents.Agent`. This meets the requirement to build this as an "extension layer" without modifying any core SDK code.

The agent hooks into the `AgentSession` event loop using two listeners:

1.  `session.on("agent_state_changed", ...)`: This tracks the agent's current state. It updates a simple boolean flag, `self.agent_is_speaking`, which is critical for the interruption logic.
2.  `session.on("user_input_transcribed", ...)`: This is the core logic. It fires on every `INTERIM_TRANSCRIPT` event from the STT engine.

### Core Logic

The logic inside `_on_user_transcription` is straightforward:

1.  **If the agent is quiet** (`self.agent_is_speaking` is `False`), the function returns immediately. [cite_start]This allows all user speech, including fillers, to be processed as normal input, meeting the objective to "register those same words as valid user speech when the agent is quiet"[cite: 11].
2.  **If the agent is speaking**, the incoming interim transcript is checked against the `FILLER_WORDS` list.
3.  **If the transcript is ONLY filler** (e.g., "uh", "umm"), the agent calls `self.session.output.audio.resume()`. [cite_start]The VAD automatically pauses the TTS, so this call un-pauses it, effectively "ignoring" the filler[cite: 10, 18].
4.  **If the transcript contains ANY non-filler word** (e.g., "wait", "stop", or "umm stop"), the agent does nothing. [cite_start]This allows the VAD's pause to remain, resulting in a successful, immediate interruption[cite: 12, 19, 22].

[cite_start]The list of ignored words is loaded from the `FILLER_WORDS` environment variable, making it fully configurable[cite: 14, 26].

---

### Test Verification

I manually verified all challenge scenarios using the LiveKit Agents Playground:

* [cite_start]**✅ Filler while speaking:** Agent correctly ignores "umm" and continues talking [cite: 17-18].
* [cite_start]**✅ Real interruption:** Agent correctly stops for "wait stop"[cite: 19].
* [cite_start]**✅ Filler while quiet:** Agent correctly registers "umm" as new input[cite: 21].
* [cite_start]**✅ Mixed interruption:** Agent correctly stops for "umm okay stop"[cite: 22].

---

### Known Issues

* **ASR Bundling:** This approach relies on interim ASR results. If a user speaks a filler and a real word very quickly (e.g., "ummstop"), the ASR service might bundle them into a single, non-filler word. This edge case would be treated as a real interruption, which is an inherent limitation of filtering at this layer.

---

### Steps to Test

1.  **Checkout branch**
    ```bash
    git checkout feature/livekit-interrupt-handler-piyush99
    ```
2.  **Create venv & activate**
    ```bash
    # Create the venv
    python -m venv venv
    
    # Activate (PowerShell)
    .\venv\Scripts\Activate.ps1
    ```
3.  **Install dependencies**
    ```bash
    # Install main lib + all plugins used
    pip install "livekit-agents[openai,silero,deepgram,elevenlabs]~=1.0" python-dotenv
    ```
4.  **Create `.env` file**
    Create a file at `examples/voice_agents/.env` with your API keys.
5.  **Run the agent**
    ```bash
    # Run from the 'examples/voice_agents/' directory
    python salescode_agent.py dev
    ```
6.  **Test**
    [cite_start]Connect to your agent using the [LiveKit Agents Playground](https://agents-playground.livekit.io/) and run the test scenarios[cite: 43].

---

### Environment Details

* **Python:** 3.10+
* **Dependencies:**
    * `livekit-agents~=1.0`
    * `livekit-plugins-openai`
    * `livekit-plugins-deepgram`
    * `livekit-plugins-elevenlabs`
    * `livekit-plugins-silero`
    * `python-dotenv`
* **`.env` File Structure:**
    ```ini
    LIVEKIT_URL="..."
    LIVEKIT_API_KEY="..."
    LIVEKIT_API_SECRET="..."
    
    OPENAI_API_KEY="..."
    DEEPGRAM_API_KEY="..."
    ELEVEN_API_KEY="..."
    
    FILLER_WORDS="uh,umm,hmm,haan"
    ```
