"""edge-tts(무료, 키 불필요)로 문장별 음성 생성. 문장 단위로 만들어 자막·장면과 정확히 맞춤."""
import asyncio
import subprocess

import config


def duration(path: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip())


async def _say(text, path):
    import edge_tts
    await edge_tts.Communicate(text, config.TTS_VOICE, rate=config.TTS_RATE).save(path)


def synth(text: str, path: str, mock: bool = False) -> float:
    if mock:  # 네트워크 없이 테스트할 때: 글자 수에 비례한 무음
        secs = max(1.5, len(text) * 0.13)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=24000:cl=mono", "-t", f"{secs:.2f}", path], check=True)
    else:
        for i in range(3):
            try:
                asyncio.run(_say(text, path))
                break
            except Exception as e:
                print("  TTS 재시도:", e)
                if i == 2:
                    raise
    return duration(path)
