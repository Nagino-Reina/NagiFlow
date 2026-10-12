"""Two independent synthetic speech-contract doubles; never production TTS."""

from array import array
import hashlib
import struct
import wave

from nagiflow_d1.contracts import narration as n


def binding(name="fixture.pulse"):
    return n.ModuleBinding(
        module_id=name,
        module_version="1.0.0",
        contract_major=1,
        environment_id="test-only-no-model",
    )


def fixture_intent(module_binding=None, reference_hash="a" * 64):
    script = n.RevisionRef(id="script_fixture", revision=1)
    source = "2026 ocean."
    segment = n.SegmentRevision(
        segment=n.RevisionRef(id="segment_fixture", revision=1),
        script=script,
        source_start=0,
        source_end=len(source),
        source_text=source,
        spoken_text="Twenty twenty-six ocean.",
        display_text=source,
        language="en",
    )
    reference = n.AudioVersion(
        asset=n.RevisionRef(id="reference_fixture", revision=1),
        project_id="project_fixture",
        sha256=reference_hash,
        sample_rate=24000,
        sample_count=2400,
        channels=1,
    )
    voice = n.VoiceProfileRevision(
        profile=n.RevisionRef(id="voice_fixture", revision=1),
        project_id="project_fixture",
        binding=module_binding or binding(),
        model_bundle=n.RevisionRef(id="model_fixture", revision=1),
        references=(
            n.ReferenceVoice(
                audio=reference,
                samples=n.SampleRange(start=0, end=2400),
                transcript="Synthetic test reference; no human speech.",
                consent_reference="non-private-fixture",
            ),
        ),
        settings=n.SynthesisSettings(
            schema_id="fixture.speech",
            schema_revision=1,
            parameters=(n.Parameter(name="tone_hz", value=200),),
        ),
    )
    return n.GenerationIntent(
        workspace_id="workspace_fixture",
        project_id="project_fixture",
        project_revision=2,
        intent_id="intent_fixture",
        segment=segment,
        voice=voice,
    )


def fixture_request(intent=None):
    intent = intent or fixture_intent()
    return n.GenerationRequest(
        intent=intent,
        job_id="job_fixture",
        attempt_id="attempt_fixture",
        correlation_id="request_fixture",
        input_sha256=intent.fingerprint(),
    )


class FixtureAssets:
    def __init__(self, path):
        self.path = path

    def resolve(self, version):
        if version != n.RevisionRef(id="reference_fixture", revision=1):
            raise KeyError(version)
        return self.path


class FixtureControl:
    cancel_requested = False

    def track_process(self, process):
        raise AssertionError("Fixtures do not start processes")


class PulseSpeechEngine:
    """Immediate result, signed square-wave PCM, attempt-indexed manifest memory."""

    def __init__(self):
        self.manifest = n.GenerationManifest(
            binding=binding(),
            execution_mode="test_only",
            parameter_schemas=(n.RevisionRef(id="fixture.speech", revision=1),),
            reconciliation="attempt_lookup",
        )
        self.results = {}
        self.submissions = 0

    def probe(self):
        return n.GenerationProbe(
            ready=True,
            reference_conditioned=True,
            parameter_schemas=(n.RevisionRef(id="fixture.speech", revision=1),),
            reconciliation="attempt_lookup",
        )

    def submit(self, request, assets, output_dir, control):
        assert not hasattr(assets, "db") and not hasattr(control, "store")
        for reference in request.intent.voice.references:
            assert assets.resolve(reference.audio.asset).is_file()
        if request.attempt_id in self.results:
            return self.results[request.attempt_id].submission
        self.submissions += 1
        path = output_dir / "test-only-pulse.wav"
        tone = request.intent.voice.settings.parameters[0].value
        assert tone == 200
        pcm = b"".join(
            struct.pack("<h", 400 if (i // 60) % 2 else -400) for i in range(2400)
        )
        with wave.open(str(path), "wb") as stream:
            stream.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            stream.writeframes(pcm)
        submission = n.GenerationSubmission(
            attempt_id=request.attempt_id,
            input_sha256=request.input_sha256,
            provider_submission_id="pulse_" + request.attempt_id,
        )
        output = n.SpeechArtifact(
            path=str(path),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            bytes=path.stat().st_size,
            sample_rate=24000,
            sample_count=2400,
            channels=1,
        )
        self.results[request.attempt_id] = n.GenerationCollection(
            submission=submission, state="complete", output=output
        )
        return submission

    def inspect(self, submission):
        return n.GenerationInspection(submission=submission, state="succeeded")

    def collect(self, submission):
        return self.results[submission.attempt_id]

    def reconcile(self, request):
        if request.attempt_id in self.results:
            return self.results[request.attempt_id]
        return n.GenerationCollection(
            submission=n.GenerationSubmission(
                attempt_id=request.attempt_id,
                input_sha256=request.input_sha256,
                provider_submission_id="unresolved_" + request.attempt_id,
            ),
            state="unknown",
            reason="No test attempt evidence; no execution started",
        )


class DeferredSpeechEngine:
    """Independent polling queue; produces ramp PCM during inspection, no inheritance."""

    def __init__(self):
        self.manifest = n.GenerationManifest(
            binding=binding("fixture.deferred"),
            execution_mode="test_only",
            parameter_schemas=(n.RevisionRef(id="fixture.speech", revision=1),),
            reconciliation="attempt_lookup",
        )
        self.pending = {}
        self.completed = {}
        self.submissions = 0

    def probe(self):
        return n.GenerationProbe(
            ready=True,
            reference_conditioned=True,
            parameter_schemas=(n.RevisionRef(id="fixture.speech", revision=1),),
            reconciliation="attempt_lookup",
        )

    def submit(self, request, assets, output_dir, control):
        assert not hasattr(assets, "db") and not hasattr(control, "store")
        for reference in request.intent.voice.references:
            with assets.resolve(reference.audio.asset).open("rb") as stream:
                assert stream.read(4) == b"RIFF"
        key = request.attempt_id
        if key not in self.pending:
            self.submissions += 1
            submission = n.GenerationSubmission(
                attempt_id=key,
                input_sha256=request.input_sha256,
                provider_submission_id="queue_" + key,
            )
            self.pending[key] = (submission, output_dir, 0)
        return self.pending[key][0]

    def inspect(self, submission):
        key = submission.attempt_id
        saved, directory, polls = self.pending[key]
        self.pending[key] = (saved, directory, polls + 1)
        if polls == 0:
            return n.GenerationInspection(submission=saved, state="running")
        if key not in self.completed:
            samples = array("h", (i % 600 - 300 for i in range(4800)))
            path = directory / "test-only-ramp.wav"
            with path.open("xb") as file:
                with wave.open(file, "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(48000)
                    wav.writeframes(samples.tobytes())
            output = n.SpeechArtifact(
                path=str(path),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                bytes=path.stat().st_size,
                sample_rate=48000,
                sample_count=len(samples),
                channels=1,
            )
            self.completed[key] = n.GenerationCollection(
                submission=saved, state="complete", output=output
            )
        return n.GenerationInspection(submission=saved, state="succeeded")

    def collect(self, submission):
        return self.completed.get(
            submission.attempt_id,
            n.GenerationCollection(
                submission=submission,
                state="unknown",
                reason="No complete test output yet",
            ),
        )

    def reconcile(self, request):
        if request.attempt_id in self.completed:
            return self.completed[request.attempt_id]
        saved = self.pending.get(request.attempt_id)
        submission = (
            saved[0]
            if saved
            else n.GenerationSubmission(
                attempt_id=request.attempt_id,
                input_sha256=request.input_sha256,
                provider_submission_id="unresolved_" + request.attempt_id,
            )
        )
        return n.GenerationCollection(
            submission=submission,
            state="unknown",
            reason="Pending or missing test evidence; no resubmission",
        )
