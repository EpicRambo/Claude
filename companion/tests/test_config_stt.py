from pathlib import Path

from glasses_companion.config import load_config
from glasses_companion.stt import build_command, clean_transcript


def test_toml_then_env_override(tmp_path):
    p = tmp_path / "config.toml"
    p.write_text('[llm]\nmodel = "from-file"\n[display]\nwidth = 40\n[tts]\nenabled = false\n')
    cfg = load_config(p, env={"GLASSES_OLLAMA_MODEL": "from-env", "GLASSES_TTS": "1"})
    assert cfg.llm.model == "from-env"
    assert cfg.display.width == 40
    assert cfg.tts.enabled is True


def test_example_config_parses():
    example = Path(__file__).parent.parent / "config.example.toml"
    cfg = load_config(example, env={})
    assert cfg.stt.binary == "whisper-cli"


def test_clean_transcript():
    assert clean_transcript("  What time is it?\n") == "What time is it?"
    assert clean_transcript("[BLANK_AUDIO]") == ""


def test_whisper_command(tmp_path):
    cmd = build_command(load_config(tmp_path / "none.toml", env={}).stt, Path("a.wav"))
    assert cmd[0] == "whisper-cli" and "-nt" in cmd and "a.wav" in cmd
