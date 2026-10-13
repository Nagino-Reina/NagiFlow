"""Project-scoped studio context and narration UI through public operations."""

from copy import deepcopy
import json
from pathlib import Path
import time
from uuid import uuid4

from PySide6.QtCore import QObject, Property, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices


class Workspaces(QObject):
    changed = Signal()
    draftChanged = Signal()

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.project = editor.summary["id"]
        self.path = editor.workspace / "studio-workspaces.json"
        try:
            state = json.loads(self.path.read_text(encoding="utf-8"))
            self.state = state.get("projects", {}).get(self.project, {})
        except (OSError, ValueError):
            self.state = {}
        self.state.setdefault("drafts", {})
        self.state.setdefault("scroll", {})
        self.state.setdefault("page", 0)
        self.scripts, self.scenes, self.voices = [], [], []
        self._candidates, self._tasks = [], []
        self._conflict = ""
        self._message = ""
        self._observed = {}
        self.summary = {}
        self._candidate_limit = 20
        self.refresh()
        self.timer = QTimer(self)
        self.timer.setInterval(1800)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()

    def result(self, operation, arguments=None, **context):
        return self.editor.result(operation, arguments, **context)

    def mutate(self, operation, arguments, revision=None):
        return self.result(
            operation,
            arguments,
            expected_revision=self.summary["revision"]
            if revision is None
            else revision,
            idempotency_key=uuid4().hex,
        )

    def notice(self, message, error=False):
        self._message = message
        self.editor.notice(message, error)
        self.changed.emit()

    @Slot()
    def persist(self):
        try:
            try:
                saved = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                saved = {"projects": {}}
            saved.setdefault("projects", {})[self.project] = self.state
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(saved, ensure_ascii=False), encoding="utf-8"
            )
            temporary.replace(self.path)
        except OSError as exc:
            self.notice("本機草稿無法保存。" + str(exc), True)

    @Slot()
    def refresh(self):
        try:
            summary = self.result("project.summary")
            previous = self.summary
            self.summary = summary
            self.editor.summary["assets"] = summary["assets"]
            if any(
                d.get("dirty") and d.get("revision") != summary["revision"]
                for d in self.state["drafts"].values()
            ):
                self._conflict = (
                    "專案已有新修訂。本機草稿仍保留；請對照最新內容或放棄草稿。"
                )
            if previous and previous["revision"] != summary["revision"]:
                if any(d.get("dirty") for d in self.state["drafts"].values()):
                    self._conflict = (
                        "專案已有新修訂。本機草稿仍保留；請對照最新內容或放棄草稿。"
                    )
                if self.editor.composition != (summary["composition"] or {}):
                    self.editor.notice(
                        "外部已修改媒體組裝；本機屬性輸入仍保留，重新載入後再套用。",
                        True,
                    )
                elif not self.editor.hasDraft:
                    self.editor.summary = summary
                    self.editor.changed.emit()
            refs = summary.get("narration", {}).get("revisions", [])
            latest = {}
            for ref in refs:
                latest.setdefault((ref["kind"], ref["id"]), ref)
            scripts, scenes, voices = [], [], []
            for (kind, identity), ref in latest.items():
                if kind == "script":
                    scripts.append(
                        self.result("script.inspect", {"script_id": identity})
                    )
                elif kind == "scene":
                    scenes.append(self.result("scene.inspect", {"scene_id": identity}))
                elif kind == "voice":
                    voices.append(
                        self.result(
                            "voice.profile.inspect",
                            {"profile": {"id": identity, "revision": ref["revision"]}},
                        )
                    )
            self.scripts, self.scenes, self.voices = scripts, scenes, voices
            if (
                not self.state.get("script")
                and self.scripts
                and not self.state.get("new_script")
            ):
                self.state["script"] = self.scripts[0]["script"]["id"]
            if (
                not self.state.get("segment")
                and self.segments
                and not self.state.get("new_segment")
            ):
                self.state["segment"] = self.segments[0]["segment"]["id"]
            if not self.state.get("voice") and self.voices:
                self.state["voice"] = self.voices[0]["voice"]["profile"]["id"]
            self.load_candidates()
            self.load_tasks()
            self.draftChanged.emit()
            self.changed.emit()
        except (RuntimeError, OSError, ValueError) as exc:
            self.notice("更新失敗；草稿與先前資料仍保留。" + str(exc), True)

    @property
    def script(self):
        return next(
            (s for s in self.scripts if s["script"]["id"] == self.state.get("script")),
            None,
        )

    @Property("QVariantList", notify=changed)
    def scriptList(self):
        return [
            {"id": s["script"]["id"], "label": s["source_text"][:30]}
            for s in self.scripts
        ]

    @Property("QVariantList", notify=changed)
    def segments(self):
        return [link["segment"] for link in (self.script or {}).get("segments", [])]

    @property
    def segment(self):
        return next(
            (
                s
                for s in self.segments
                if s["segment"]["id"] == self.state.get("segment")
            ),
            None,
        )

    @Property(str, notify=changed)
    def selectedScript(self):
        return self.state.get("script", "")

    @Property(str, notify=changed)
    def selectedSegment(self):
        return self.state.get("segment", "")

    def ensure_draft(self):
        key = self.draft_key
        if key not in self.state["drafts"]:
            s = self.segment or {}
            self.state["drafts"][key] = {
                "source": s.get("source_text", ""),
                "spoken": s.get("spoken_text", ""),
                "display": s.get("display_text", ""),
                "direction": s.get("direction", ""),
                "base": deepcopy(self.script),
                "revision": self.summary["revision"],
                "dirty": False,
            }
        draft = self.state["drafts"][key]
        if not draft["dirty"]:
            s = self.segment or {}
            draft.update(
                source=s.get("source_text", ""),
                spoken=s.get("spoken_text", ""),
                display=s.get("display_text", ""),
                direction=s.get("direction", ""),
                base=deepcopy(self.script),
                revision=self.summary["revision"],
            )
        return draft

    @property
    def draft_key(self):
        return self.selectedSegment or (
            "new:" + self.state["script"] if self.state.get("script") else "new"
        )

    @Property("QVariantMap", notify=draftChanged)
    def draft(self):
        return {
            k: v
            for k, v in self.ensure_draft().items()
            if k not in {"base", "revision"}
        }

    @Slot(str, str)
    def editText(self, field, value):
        if field not in {"source", "spoken", "display", "direction"}:
            return
        d = self.ensure_draft()
        d[field], d["dirty"] = value, True
        self.persist()
        self.draftChanged.emit()
        self.changed.emit()

    @Slot(str)
    def selectScript(self, identity):
        self.state["new_script"] = False
        self.state["script"], self.state["segment"] = identity, ""
        if self.segments:
            self.state["segment"] = self.segments[0]["segment"]["id"]
        self.load_candidates()
        self.persist()
        self.draftChanged.emit()
        self.changed.emit()

    @Slot(str)
    def selectSegment(self, identity):
        self.state["new_segment"] = False
        self._candidate_limit = 20
        self.state["segment"] = identity
        self.state["candidate"] = ""
        self.load_candidates()
        self.persist()
        self.draftChanged.emit()
        self.changed.emit()

    @Slot()
    def newScript(self):
        self.state["script"], self.state["segment"] = "", ""
        self.state["new_script"] = True
        self.state["new_segment"] = False
        self.state["drafts"].setdefault(
            "new",
            {
                "source": "",
                "spoken": "",
                "display": "",
                "direction": "",
                "base": None,
                "revision": self.summary["revision"],
                "dirty": False,
            },
        )
        self.load_candidates()
        self.draftChanged.emit()
        self.changed.emit()

    @Slot()
    def newSegment(self):
        if self.script:
            self.state["segment"] = ""
            self.state["new_segment"] = True
            self.draftChanged.emit()
            self.changed.emit()

    @Slot()
    def saveScript(self):
        d = self.ensure_draft()
        if not d["dirty"]:
            return
        try:
            source, spoken, display = d["source"], d["spoken"], d["display"]
            if not all(v.strip() for v in (source, spoken, display)):
                raise ValueError("來源、朗讀與字幕文字都必須有內容。")
            base = deepcopy(d["base"])
            old = next(
                (
                    item["segment"]
                    for item in (base or {}).get("segments", [])
                    if item["segment"]["segment"]["id"] == self.selectedSegment
                ),
                None,
            )
            script_ref = {
                "id": base["script"]["id"] if base else "script_" + uuid4().hex,
                "revision": base["script"]["revision"] + 1 if base else 1,
            }
            ref = {
                "id": old["segment"]["id"] if old else "segment_" + uuid4().hex,
                "revision": old["segment"]["revision"] + 1 if old else 1,
            }
            if base and old:
                link = next(
                    item
                    for item in base["segments"]
                    if item["segment"]["segment"]["id"] == ref["id"]
                )
                start, end = link["source_start"], link["source_end"]
                text = base["source_text"][:start] + source + base["source_text"][end:]
                delta = len(source) - (end - start)
                links = base["segments"]
                for item in links:
                    if item["source_start"] >= end:
                        item["source_start"] += delta
                        item["source_end"] += delta
            elif base:
                start = len(base["source_text"]) + 1
                text = base["source_text"] + "\n" + source
                link = {"source_start": start}
                links = base["segments"] + [link]
            else:
                start, text = 0, source
                link = {"source_start": 0}
                links = [link]
            link["source_end"] = start + len(source)
            link["segment"] = {
                "segment": ref,
                "script": script_ref,
                "source_start": start,
                "source_end": start + len(source),
                "source_text": source,
                "spoken_text": spoken,
                "display_text": display,
                "direction": d["direction"],
                "language": old["language"] if old else "zh-TW",
                "pronunciation_revision": old.get("pronunciation_revision")
                if old
                else None,
            }
            result = self.mutate(
                "script.put",
                {
                    "script": {
                        "script": script_ref,
                        "project_id": self.project,
                        "source_text": text,
                        "segments": links,
                    },
                    "expected_script_revision": script_ref["revision"] - 1,
                },
                d["revision"],
            )
            self.state["drafts"].pop(self.draft_key, None)
            self.state["script"], self.state["segment"] = (
                result["script"]["id"],
                ref["id"],
            )
            self.state["new_script"] = False
            self.state["new_segment"] = False
            self._conflict = ""
            self.refresh()
            self.persist()
            self.draftChanged.emit()
            self.notice("講稿已保存。既有候選與選用仍保留，修訂不同的候選標示為過時。")
        except (RuntimeError, ValueError, KeyError) as exc:
            self._conflict = str(exc)
            self.notice("無法保存；本機草稿仍保留。" + str(exc), True)

    @Slot(bool)
    def resolveDraft(self, keep):
        self.refresh()
        d = self.ensure_draft()
        if keep:
            if d["base"] and not self.segment:
                self.notice("語句已移除；請將草稿另建講稿。", True)
                return
            d["base"], d["revision"] = deepcopy(self.script), self.summary["revision"]
        else:
            self.state["drafts"].pop(self.draft_key, None)
        self._conflict = ""
        self.persist()
        self.draftChanged.emit()
        self.changed.emit()

    @Property(str, notify=changed)
    def conflict(self):
        return self._conflict

    @Property(str, notify=changed)
    def latestText(self):
        s = self.segment
        return (
            "尚無已保存的語句"
            if not s
            else "來源："
            + s["source_text"]
            + "\n朗讀："
            + s["spoken_text"]
            + "\n字幕："
            + s["display_text"]
            + "\n指示："
            + s["direction"]
        )

    @Property(int, notify=changed)
    def page(self):
        return self.state["page"]

    @Slot(int)
    def switchPage(self, page):
        self.state["page"] = max(0, min(2, page))
        self.persist()
        self.changed.emit()

    @Slot(str, float)
    def setScroll(self, key, value):
        self.state["scroll"][key] = value
        self.persist()

    @Property("QVariantMap", notify=changed)
    def scrollState(self):
        return self.state["scroll"]

    @Slot()
    def fromClip(self):
        self.state["origin"] = {
            "project_id": self.project,
            "revision": self.editor.revision,
            "composition": deepcopy(self.editor.composition),
            "selection": deepcopy(self.editor.selection),
        }
        self.switchPage(2)

    @Property(str, notify=changed)
    def origin(self):
        o = self.state.get("origin")
        if not o:
            return "直接開啟素材；未指定時間軸來源"
        stale = o["composition"] != self.summary.get("composition")
        return (
            "來自編輯："
            + o["selection"].get("name", "未選取")
            + ("（組裝已變更，保留原始上下文）" if stale else "（原始上下文已保留）")
        )

    @Slot()
    def returnToEdit(self):
        o = self.state.get("origin")
        if o and o["composition"] == self.editor.composition:
            self.editor.select(o["selection"].get("key", ""))
        self.switchPage(0)

    @Property("QVariantList", notify=changed)
    def sceneList(self):
        return [
            {
                "id": s["scene"]["id"],
                "revision": s["scene"]["revision"],
                "linked": bool(
                    self.segment and self.segment["segment"] in s["segments"]
                ),
                "stale": any(
                    r["id"] == self.selectedSegment
                    and self.segment
                    and r != self.segment["segment"]
                    for r in s["segments"]
                ),
                "segments": s["segments"],
            }
            for s in self.scenes
        ]

    @Slot(str, bool)
    def linkScene(self, identity, linked):
        if not self.segment:
            self.notice("請先保存並選取語句。", True)
            return
        try:
            scene = deepcopy(
                next((s for s in self.scenes if s["scene"]["id"] == identity), None)
            )
            if not scene:
                scene = {
                    "scene": {"id": identity or "scene_" + uuid4().hex, "revision": 0},
                    "project_id": self.project,
                    "segments": [],
                    "occurrences": [],
                    "captions": [],
                }
            expected = scene["scene"]["revision"]
            scene["scene"]["revision"] += 1
            scene["segments"] = [
                r for r in scene["segments"] if r["id"] != self.selectedSegment
            ]
            if linked:
                scene["segments"].append(self.segment["segment"])
            self.mutate(
                "scene.put", {"scene": scene, "expected_scene_revision": expected}
            )
            self.refresh()
            self.notice("場景關聯已保存；其他關聯保持原版本。")
        except RuntimeError as exc:
            self.notice("場景關聯未保存。" + str(exc), True)

    @Property("QVariantList", notify=changed)
    def voiceList(self):
        return self.voices

    @Slot(str)
    def selectVoice(self, identity):
        self.state["voice"] = identity
        self.persist()
        self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def voice(self):
        return next(
            (
                v
                for v in self.voices
                if v["voice"]["profile"]["id"] == self.state.get("voice")
            ),
            {},
        )

    @Property(str, notify=changed)
    def engineReason(self):
        if not self.voice:
            return "沒有固定聲音設定；需已驗證的語音引擎、模型及明確選取的參考音訊。"
        probe = self.voice["probe"]
        return (
            "語音引擎可用" if probe["ready"] else "語音引擎不可用：" + probe["reason"]
        )

    @Property(str, notify=changed)
    def profileDraft(self):
        return self.state.get("profile_draft", "")

    @Slot(str)
    def editProfile(self, text):
        if "profile_base" not in self.state:
            self.state["profile_base"] = self.summary["revision"]
        self.state["profile_draft"] = text
        self.persist()

    @Slot()
    def registerProfile(self):
        try:
            arguments = json.loads(self.profileDraft)
            self.mutate(
                "voice.profile.register",
                arguments,
                self.state.get("profile_base", self.summary["revision"]),
            )
            self.state.pop("profile_base", None)
            self.state["profile_draft"] = ""
            self.refresh()
            self.persist()
            self.notice("固定聲音設定已登錄；這不是訓練。")
        except (RuntimeError, ValueError) as exc:
            self.notice("聲音設定未登錄；輸入仍保留。" + str(exc), True)

    def load_candidates(self):
        self._candidates = []
        if self.selectedSegment:
            cursor = None
            while len(self._candidates) < self._candidate_limit:
                page = self.result(
                    "candidate.list",
                    {"segment_id": self.selectedSegment, "limit": 20, "cursor": cursor},
                )
                self._candidates.extend(page["candidates"])
                cursor = page["next_cursor"]
                if not cursor:
                    break
            self.state["candidate_cursor"] = cursor

    @Slot()
    def moreCandidates(self):
        cursor = self.state.get("candidate_cursor")
        if cursor:
            page = self.result(
                "candidate.list",
                {"segment_id": self.selectedSegment, "limit": 100, "cursor": cursor},
            )
            self._candidates.extend(page["candidates"])
            self._candidate_limit = len(self._candidates)
            self.state["candidate_cursor"] = page["next_cursor"]
            self.changed.emit()

    @Property(bool, notify=changed)
    def hasMoreCandidates(self):
        return bool(self.state.get("candidate_cursor"))

    @Property("QVariantList", notify=changed)
    def candidates(self):
        history = self.summary.get("narration", {})
        values = []
        for c in self._candidates:
            voice_ref = c["intent"]["voice"]["profile"]
            current_voice = next(
                (
                    v["voice"]["profile"]
                    for v in self.voices
                    if v["voice"]["profile"]["id"] == voice_ref["id"]
                ),
                None,
            )
            stale = (
                not self.segment
                or c["intent"]["segment"]["segment"] != self.segment["segment"]
                or voice_ref != current_voice
            )
            review = next(
                (
                    r
                    for r in history.get("review_decisions", [])
                    if r["candidate_id"] == c["candidate_id"]
                ),
                {},
            )
            selection = next(
                (
                    s
                    for s in history.get("selection_history", [])
                    if s["segment"]["id"] == self.selectedSegment
                ),
                {},
            )
            values.append(
                {
                    **c,
                    "stale": stale,
                    "review": review,
                    "selected": selection.get("candidate_id") == c["candidate_id"],
                    "duration": c["audio"]["sample_count"] / c["audio"]["sample_rate"],
                }
            )
        return values

    @Slot(str)
    def selectCandidate(self, identity):
        self.state["candidate"] = identity
        self.state["candidate_base"] = self.state.get("review_bases", {}).get(
            identity, self.summary["revision"]
        )
        self.persist()
        self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def candidate(self):
        return next(
            (
                c
                for c in self.candidates
                if c["candidate_id"] == self.state.get("candidate")
            ),
            {},
        )

    @Property("QVariantList", notify=changed)
    def waveform(self):
        c = self.candidate
        return self.editor.waveform(c["audio"]["asset"]["id"]) if c else []

    @Slot(str)
    def reviewCandidate(self, verdict):
        c = self.candidate
        if not c:
            return
        try:
            self.mutate(
                "candidate.review",
                {
                    "candidate_id": c["candidate_id"],
                    "verdict": verdict,
                    "issues": [self.reviewNote] if self.reviewNote else [],
                    "expected_review_revision": c["review"]
                    .get("review", {})
                    .get("revision", 0),
                },
                self.state.get("candidate_base", self.summary["revision"]),
            )
            self.refresh()
            self.state["candidate_base"] = self.summary["revision"]
            self.state.setdefault("review_bases", {}).pop(c["candidate_id"], None)
            self.notice("審核已保存；審核不會自動選用，也不證明自身聲音生成。")
        except RuntimeError as exc:
            self.notice("審核未保存。" + str(exc), True)

    @Property(str, notify=changed)
    def reviewNote(self):
        return self.state.get("review_notes", {}).get(
            self.state.get("candidate", ""), ""
        )

    @Slot(str)
    def editReviewNote(self, text):
        self.state.setdefault("candidate_base", self.summary["revision"])
        identity = self.state.get("candidate", "")
        self.state.setdefault("review_notes", {})[identity] = text
        self.state.setdefault("review_bases", {}).setdefault(
            identity, self.state["candidate_base"]
        )
        self.persist()

    @Slot(str)
    def useCandidate(self, policy):
        c = self.candidate
        if not c:
            return
        try:
            old = next(
                (
                    s
                    for s in self.summary.get("narration", {}).get(
                        "selection_history", []
                    )
                    if s["segment"]["id"] == self.selectedSegment
                ),
                {},
            )
            self.mutate(
                "selection.set",
                {
                    "segment": (self.segment or {})["segment"],
                    "voice": c["intent"]["voice"]["profile"],
                    "candidate_id": c["candidate_id"],
                    "expected_selection_revision": old.get("selection", {}).get(
                        "revision", 0
                    ),
                    "policy": policy,
                    "review": c["review"].get("review")
                    if policy == "approved"
                    else None,
                },
                self.state.get("candidate_base", self.summary["revision"]),
            )
            self.refresh()
            self.state["candidate_base"] = self.summary["revision"]
            self.notice(
                "候選已明確選用（"
                + ("測試草稿" if c["evidence_kind"] == "test_only" else policy)
                + "）；尚未加入時間軸。"
            )
        except (RuntimeError, KeyError) as exc:
            self.notice("候選未選用；過時或審核修訂衝突需重新檢查。" + str(exc), True)

    @Slot()
    def generate(self):
        if self.draft["dirty"]:
            self.notice("請先保存或解決文字草稿，再提交固定輸入。", True)
            return
        try:
            result = self.mutate(
                "generation.submit",
                {
                    "segment": (self.segment or {})["segment"],
                    "voice": self.voice["voice"]["profile"],
                },
            )
            self.state.setdefault("jobs", []).append(result["job_id"])
            self.persist()
            self.refresh()
            self.notice("語音工作已接受；結果仍需驗證、審核與明確選用。")
        except (RuntimeError, KeyError) as exc:
            self.notice("生成不可用；草稿仍保留。" + str(exc), True)

    @Slot()
    def openCandidate(self):
        if self.candidate:
            asset = next(
                (
                    a
                    for a in self.summary["assets"]
                    if a["id"] == self.candidate["audio"]["asset"]["id"]
                ),
                None,
            )
            if asset and Path(asset["path"]).is_file():
                QDesktopServices.openUrl(QUrl.fromLocalFile(asset["path"]))
            else:
                self.notice("候選音訊遺失；保留候選紀錄。", True)

    def load_tasks(self):
        ids = {j["id"] for j in self.summary.get("jobs", [])}
        ids.update(self.state.get("jobs", []))
        ids.update(c["job_id"] for c in self._candidates)
        self._tasks = []
        for identity in sorted(ids):
            job = self.result("job.inspect", {"job_id": identity})
            observed = self._observed.setdefault(identity, time.monotonic())
            elapsed = time.monotonic() - observed
            self._tasks.append(
                {
                    **job,
                    "project_id": self.project,
                    "observed_seconds": int(elapsed),
                    "progress": "未知",
                    "eta": "未知",
                }
            )

    @Property("QVariantList", notify=changed)
    def tasks(self):
        return self._tasks

    @Slot(str)
    def openTask(self, identity):
        task = next((t for t in self._tasks if t["id"] == identity), {})
        if task.get("candidate_id"):
            for script in self.scripts:
                for link in script["segments"]:
                    if link["segment"]["segment"]["id"] == task.get("segment", {}).get(
                        "id"
                    ):
                        self.selectScript(script["script"]["id"])
                        self.selectSegment(link["segment"]["segment"]["id"])
                        while (
                            not any(
                                c["candidate_id"] == task["candidate_id"]
                                for c in self._candidates
                            )
                            and self.hasMoreCandidates
                        ):
                            self.moreCandidates()
                        break
            self.selectCandidate(task["candidate_id"])
            self.switchPage(2)
        elif (task.get("output") or {}).get("path"):
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(Path(task["output"]["path"]).parent))
            )

    @Property(bool, notify=changed)
    def historyTruncated(self):
        return self.summary.get("narration", {}).get("history_truncated", False)
