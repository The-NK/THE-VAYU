> Superseded on 30 December 2026. Clearer synthetic voices and native recordings are recognised, and CE-082 now has [measured results per language](../docs/tinyasr-local.md#measured-accuracy). The findings below describe the first robotic test voice.

# TinyASR diagnostic results · CE-082 remains failed

On Linux x86-64 the original ABI 10 library used the pinned English, Hindi and Telugu packs and Silero VAD described in [the local guide](../docs/tinyasr-local.md). The synthetic inputs matched the earlier WAV hashes. No personal audio or external inference was used.

| Input | Peak speech probability | Decoder tokens at beam 4 | Word error rate |
|---|---:|---:|---:|
| please open my calendar | 0.999876 | 10 | 0% |
| आज मौसम अच्छा है | 0.999925 | 0 | 100% |
| ఈ రోజు వాతావరణం బాగుంది | 0.999841 | 0 | 100% |

All three peaks exceeded 0.5. A temporary diagnostic build reported the speech probability after each model call in file.rs and counted tokens before word filtering. Repeating with all frames marked as speech still yielded zero Hindi and Telugu tokens. Silence detection alone cannot explain these two failures. No diagnostic binary was installed into VAYU.

The unmodified library ran 18 additional cases with beam widths 1, 4 and 12 and one or three concatenated utterances. Single clips produced correct English and empty Hindi and Telugu at all three widths. Repeating the clip three times with beam 1 yielded unrelated Latin text for Hindi and only “ఈ రోజు రోజు.” for Telugu. With beam 4 and 12 even repeated English went blank. Repetition and lower beam width are unsafe workarounds. Neither was enabled.

The evidence isolates the failure to decoding or its inputs for these samples. It does not distinguish synthetic pronunciation, acoustic model limitations, language selection and model/runtime compatibility. Retain empty results as failures. Never dispatch preview text. Next compare a second independent voice and consented native-speaker recordings with matching transcripts across both the upstream tool and the wrapper. Include natural pauses, short and longer phrases, room noise and quiet controls. Measure WER, character errors, time to first partial, final latency and false actions separately. Stop on any unintended action.

Reproduce the ordinary file and stream checks with the installed backend and python scripts/probe_speech.py /workspace/scratch. The workspace diagnostic directory contains probe.py, beam.py and the instrumented source copy. Run both scripts there with the same virtual environment. The evidence directory holds candidate-speech.jsonl, integrity.log, vad.log and beam.log. Results apply only to this file path and these samples. Device microphone and offline recognition require separate trials.
