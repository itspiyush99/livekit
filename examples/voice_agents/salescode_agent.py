# Make sure these imports are at the top of your file
import os
import asyncio
from dotenv import load_dotenv

# Imports from the livekit-agents library
from livekit.agents import Agent, JobContext, AgentSession
from livekit.agents.stt import SpeechEvent, SpeechEventType
from livekit.plugins import deepgram, elevenlabs, openai, silero
from livekit.agents import cli, WorkerOptions

# Load your .env file
load_dotenv() 

#
# --- 🚀 HERE IS YOUR CUSTOM AGENT CLASS 🚀 ---
#
class InterruptibleAgent(Agent):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # 1. Load the configurable filler words from your .env file
        filler_list = os.environ.get("FILLER_WORDS", "uh,umm,hmm,haan").split(',')
        self.ignored_words = set(word.strip().lower() for word in filler_list)
        print(f"✅ InterruptibleAgent initialized, ignoring: {self.ignored_words}")
        
        # 2. Add state variable to track if the agent is speaking
        self.agent_is_speaking = False

    async def start(self):
        """
        This method is called when the agent is ready to start.
        We use it to register our event listeners.
        """
        # Make sure to call the base class's start method
        await super().start()
        
        # 3. Register your event listeners on the session
        self.session.on("agent_state_changed", self._on_agent_state)
        self.session.on("user_input_transcribed", self._on_user_transcription)
        print("✅ Agent event listeners registered.")

    def _on_agent_state(self, new_state : str):
        """
        Tracks when the agent starts or stops speaking.
        """
        if new_state == "speaking":
            self.agent_is_speaking = True
        else:
            # Set to false for "idle", "listening", "thinking"
            self.agent_is_speaking = False

    async def _on_user_transcription(self, event: SpeechEvent):
        """
        This is the CORE LOGIC for the challenge.
        It fires every time the user's speech is transcribed.
        """
        
        # We only care about interim (fast) transcripts
        if event.type != SpeechEventType.INTERIM_TRANSCRIPT:
            return

        # 1. Check if the agent is currently speaking
        if not self.agent_is_speaking:
            # Agent is quiet. Per the rules, we must "register...
            # valid user speech", so we do nothing and let it be processed.
            return

        transcript = event.alternatives[0].text.strip().lower()
        if not transcript:
            return

        # 2. Check if the interruption is just filler
        words = transcript.split()
        is_filler_only = all(word in self.ignored_words for word in words)

        # 3. Take action
        if is_filler_only:
            # This is a false interruption.
            # The VAD has automatically paused the TTS. We must resume it.
            print(f"🗣️ LOG (Ignored): User said filler '{transcript}'. Resuming speech.")
            
            # This is the magic call to un-pause the TTS output
            await self.session.output.audio.resume()
        
        else:
            # This is a REAL interruption ("wait", "stop", or "umm stop")
            # We do nothing and let the VAD keep the TTS paused.
            print(f"🗣️ LOG (Valid): User interrupted with '{transcript}'. Staying paused.")

# ... (all your imports and the InterruptibleAgent class from Step 3 should be above this) ...

async def entrypoint(ctx: JobContext):
    """
    This is the main function that runs when a new agent job is started.
    """
    print("🚀 Agent entrypoint starting...")
    
    # 1. Connect to the room
    await ctx.connect()
    print(f"✅ Agent connected to room: {ctx.room.name}")

    # 2. Initialize all the AI plugins
    # (Using plugins from the README's "Simple voice agent" example)
    vad = silero.VAD.load()
    stt = deepgram.STT(model="nova-3")
    llm = openai.LLM(model="gpt-4o-mini")
    
    # Using ElevenLabs here as an example, but you can use openai.TTS() too
    tts = elevenlabs.TTS() 
    print("✅ AI plugins (VAD, STT, LLM, TTS) loaded.")

    # 
    # --- 🚀 THIS IS THE KEY CHANGE ---
    #
    # 3. Instantiate YOUR custom InterruptibleAgent
    #
    agent = InterruptibleAgent(
        instructions="You are a friendly voice assistant built by LiveKit. " \
                     "Speak in long sentences to give the user a chance to interrupt you."
    )

    # 4. Create the AgentSession
    session = AgentSession(
        vad=vad,
        stt=stt,
        llm=llm,
        tts=tts,
    )

    # 5. Start the session and pass in YOUR agent
    # The session will now use your agent's custom logic.
    await session.start(agent=agent, room=ctx.room)
    print("✅ Agent session started.")
    
    # 6. Kick off the conversation with a long prompt
    # This gives you something to interrupt.
    await asyncio.sleep(1) # Give a 1s pause before speaking
    await session.generate_reply(
        instructions="Greet the user, ask them how their day is going, " \
                     "and then begin to explain in detail what WebRTC is " \
                     "and why it's important for real-time communication."
    )

#
# --- 🚀 ADD THIS TO MAKE THE FILE RUNNABLE ---
#
if __name__ == "__main__":
    """
    This block allows you to run the agent directly from the command line
    using 'python salescode_agent.py dev'
    """
    print("Starting agent worker...")
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))

