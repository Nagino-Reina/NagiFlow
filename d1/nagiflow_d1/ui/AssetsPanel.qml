pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    required property var model
    property var authorItem: authorScroll.contentItem
    property var candidateItem: candidateScroll.contentItem
    color: Theme.studio
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 18; spacing: 12
        RowLayout {
            Layout.fillWidth: true
            Text { text: "講稿與聲音素材"; font.pixelSize: 19; font.weight: Font.DemiBold; color: Theme.ink }
            Item { Layout.fillWidth: true }
            ActionButton { objectName: "newScript"; text: "新增講稿"; onClicked: panel.model.newScript() }
            ActionButton { objectName: "returnEdit"; text: "返回編輯"; quiet: true; onClicked: panel.model.returnToEdit() }
        }
        Text { text: panel.model.origin; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight }
        Text { visible: panel.model.historyTruncated; text: "歷史摘要已截斷，較早版本仍保留；請以公開命令查詢指定 ID。"; color: Theme.warning; Layout.fillWidth: true; wrapMode: Text.Wrap }
        SplitView {
            Layout.fillWidth: true; Layout.fillHeight: true
            handle: Rectangle { implicitWidth: 5; color: SplitHandle.hovered ? Theme.focus : Theme.studio }
            Rectangle {
                SplitView.preferredWidth: 220; SplitView.minimumWidth: 180; color: Theme.surface
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 12; spacing: 12
                    Text { text: "講稿／語句"; color: Theme.ink; font.pixelSize: 14 }
                    ComboBox {
                        Layout.fillWidth: true; model: panel.model.scriptList; textRole: "label"; valueRole: "id"
                        currentIndex: panel.model.scriptList.findIndex(row => row.id === panel.model.selectedScript)
                        onActivated: panel.model.selectScript(currentValue)
                    }
                    ActionButton { objectName: "newSegment"; text: "新增語句"; enabled: panel.model.segments.length > 0; Layout.fillWidth: true; onClicked: panel.model.newSegment() }
                    Text { visible: panel.model.segments.length === 0; text: "尚無講稿。新增後填寫三種文字並保存；缺少引擎仍可編輯。"; wrapMode: Text.Wrap; color: Theme.muted; Layout.fillWidth: true }
                    ListView {
                        id: segments
                        objectName: "segmentList"
                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 5
                        model: panel.model.segments
                        Component.onCompleted: contentY = panel.model.scrollState.segments || 0
                        onMovementEnded: panel.model.setScroll("segments", contentY)
                        delegate: ItemDelegate {
                            id: sentence
                            required property var modelData
                            width: segments.width; height: 82
                            onClicked: panel.model.selectSegment(modelData.segment.id)
                            background: Rectangle { color: sentence.modelData.segment.id === panel.model.selectedSegment ? Theme.raised : Theme.surface; radius: 4 }
                            contentItem: Column {
                                spacing: 6
                                Text { width: parent.width; text: sentence.modelData.spoken_text; color: Theme.ink; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
                                Text { text: "語句版本 " + sentence.modelData.segment.revision; color: Theme.muted; font.pixelSize: 11 }
                            }
                        }
                    }
                    Text { text: "場景關聯（選用）"; color: Theme.ink; font.pixelSize: 13 }
                    Repeater {
                        model: panel.model.sceneList
                        delegate: CheckBox {
                            required property var modelData
                            Layout.fillWidth: true
                            text: (modelData.stale ? "舊語句版本／" : "") + modelData.id + " v" + modelData.revision
                            checked: modelData.linked
                            onClicked: panel.model.linkScene(modelData.id, checked)
                        }
                    }
                    ActionButton { objectName: "linkNewScene"; text: "新增場景並關聯"; enabled: !!panel.model.selectedSegment; Layout.fillWidth: true; onClicked: panel.model.linkScene("", true) }
                }
            }
            ScrollView {
                id: authorScroll
                objectName: "authorScroll"
                SplitView.fillWidth: true; SplitView.minimumWidth: 320
                clip: true; contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                Component.onCompleted: contentItem.contentY = panel.model.scrollState.author || 0
                Connections { target: panel.authorItem; function onMovementEnded() { panel.model.setScroll("author", panel.authorItem.contentY); } }
                ColumnLayout {
                    width: authorScroll.availableWidth; spacing: 10
                    Text { text: "語句編輯"; color: Theme.ink; font.pixelSize: 15; font.weight: Font.DemiBold; Layout.topMargin: 10 }
                    DraftField { Layout.fillWidth: true; label: "來源文字"; controlName: "sourceText"; value: panel.model.draft.source; onEdited: value => panel.model.editText("source", value) }
                    DraftField { Layout.fillWidth: true; label: "朗讀文字"; controlName: "spokenText"; value: panel.model.draft.spoken; onEdited: value => panel.model.editText("spoken", value) }
                    DraftField { Layout.fillWidth: true; label: "字幕文字"; controlName: "displayText"; value: panel.model.draft.display; onEdited: value => panel.model.editText("display", value) }
                    DraftField { Layout.fillWidth: true; label: "朗讀指示"; controlName: "directionText"; fieldHeight: 52; value: panel.model.draft.direction; onEdited: value => panel.model.editText("direction", value) }
                    RowLayout {
                        ActionButton { objectName: "saveScript"; text: "保存講稿"; primary: true; onClicked: panel.model.saveScript() }
                        Text { text: panel.model.draft.dirty ? "本機草稿已保留" : "已保存版本"; color: Theme.muted; font.pixelSize: 11 }
                    }
                    Text { visible: !!panel.model.conflict; text: panel.model.conflict + "\n最新朗讀：" + panel.model.latestText; color: Theme.warning; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    RowLayout {
                        visible: !!panel.model.conflict
                        ActionButton { objectName: "keepDraft"; text: "保留草稿，對照最新"; onClicked: panel.model.resolveDraft(true) }
                        ActionButton { objectName: "discardDraft"; text: "放棄本機草稿"; onClicked: panel.model.resolveDraft(false) }
                    }
                    Text { text: "聲音與固定輸入"; color: Theme.ink; font.pixelSize: 15; Layout.topMargin: 12 }
                    Repeater {
                        model: panel.model.voiceList
                        delegate: ActionButton {
                            required property var modelData
                            Layout.fillWidth: true; text: modelData.voice.profile.id + " v" + modelData.voice.profile.revision
                            checked: panel.model.voice.voice && panel.model.voice.voice.profile.id === modelData.voice.profile.id
                            onClicked: panel.model.selectVoice(modelData.voice.profile.id)
                        }
                    }
                    Text { text: panel.model.engineReason; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Disclosure {
                        title: "參考素材與固定設定"; visible: !!panel.model.voice.voice; Layout.fillWidth: true
                        Text { text: panel.model.voice.voice ? "模型：" + panel.model.voice.voice.model_bundle.id + " v" + panel.model.voice.voice.model_bundle.revision + "\n設定：" + JSON.stringify(panel.model.voice.voice.settings) : ""; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        Repeater {
                            model: panel.model.voice.voice ? panel.model.voice.voice.references : []
                            delegate: Text {
                                required property var modelData
                                text: "參考版本：" + modelData.audio.asset.id + " v" + modelData.audio.asset.revision + "\n範圍：" + modelData.samples.start + "–" + modelData.samples.end + " samples\n逐字稿：" + modelData.transcript + "\n同意／來源：" + modelData.consent_reference
                                color: Theme.ink; wrapMode: Text.Wrap; Layout.fillWidth: true; font.pixelSize: 11
                            }
                        }
                    }
                    ActionButton { objectName: "generateSpeech"; text: "生成新候選"; enabled: !!panel.model.selectedSegment && !!panel.model.voice.probe && panel.model.voice.probe.ready && !panel.model.draft.dirty; onClicked: panel.model.generate() }
                    Text { text: "候選不會自動替換選用；時間軸插入／替換尚未接入。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                }
            }
            ScrollView {
                id: candidateScroll
                objectName: "candidatesScroll"
                SplitView.preferredWidth: 320; SplitView.minimumWidth: 270; clip: true; contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                Component.onCompleted: contentItem.contentY = panel.model.scrollState.candidates || 0
                Connections { target: panel.candidateItem; function onMovementEnded() { panel.model.setScroll("candidates", panel.candidateItem.contentY); } }
                ColumnLayout {
                    width: candidateScroll.availableWidth; spacing: 10
                    Text { text: "候選與審核"; color: Theme.ink; font.pixelSize: 15; font.weight: Font.DemiBold; Layout.topMargin: 10 }
                    Text { visible: panel.model.candidates.length === 0; text: "尚無候選。已有講稿可繼續編輯；生成需要合格引擎。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Repeater {
                        model: panel.model.candidates
                        delegate: ActionButton {
                            required property var modelData
                            objectName: "candidate_" + modelData.candidate_id
                            Layout.fillWidth: true
                            text: (modelData.evidence_kind === "test_only" ? "測試素材" : "引擎產物") + "  " + modelData.duration.toFixed(2) + " 秒" + (modelData.stale ? "  過時" : "") + (modelData.selected ? "  已選用" : "")
                            checked: panel.model.candidate.candidate_id === modelData.candidate_id
                            onClicked: panel.model.selectCandidate(modelData.candidate_id)
                        }
                    }
                    ActionButton { text: "載入更多候選"; visible: panel.model.hasMoreCandidates; onClicked: panel.model.moreCandidates() }
                    ColumnLayout {
                        visible: !!panel.model.candidate.candidate_id; Layout.fillWidth: true; spacing: 10
                        Text { text: panel.model.candidate.evidence_kind === "test_only" ? "Synthetic fixture / test_only\n非真人語音；不代表自身聲音生成完成。" : "引擎產物；品質需獨立審核。"; color: Theme.warning; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        Text { text: panel.model.candidate.stale ? "來源或聲音已改版。候選保留，不能取代當前選用。" : "輸入版本符合目前語句與聲音設定。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        Text { text: panel.model.candidate.candidate_id || ""; color: Theme.muted; elide: Text.ElideMiddle; Layout.fillWidth: true; font.pixelSize: 10 }
                        Text { text: panel.model.candidate.intent ? "輸入語句 v" + panel.model.candidate.intent.segment.segment.revision + "／聲音 v" + panel.model.candidate.intent.voice.profile.revision : ""; color: Theme.muted; font.pixelSize: 11 }
                        Text { text: panel.model.candidate.audio ? panel.model.candidate.audio.sample_count + " samples / " + panel.model.candidate.audio.sample_rate + " Hz" : ""; color: Theme.ink; font.pixelSize: 12 }
                        Canvas {
                            id: waveform
                            Layout.fillWidth: true; Layout.preferredHeight: 68
                            property var peaks: panel.model.waveform
                            onPeaksChanged: requestPaint()
                            onWidthChanged: requestPaint()
                            onPaint: {
                                const ctx = getContext("2d"); ctx.clearRect(0, 0, width, height);
                                ctx.fillStyle = Theme.waveform;
                                for (let i = 0; i < peaks.length; i++) { const h = Math.max(1, peaks[i] * height); ctx.fillRect(i * width / peaks.length, (height-h)/2, Math.max(1, width/peaks.length-1), h); }
                            }
                        }
                        Text { visible: panel.model.waveform.length === 0; text: "波形不可用：找不到可解碼的 PCM16 音訊。"; color: Theme.warning; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        ActionButton { text: "開啟音訊試聽"; onClicked: panel.model.openCandidate() }
                        Text { text: "審核：" + (panel.model.candidate.review ? panel.model.candidate.review.verdict || "pending" : "pending"); color: Theme.ink }
                        DraftField { Layout.fillWidth: true; label: "品質註記"; controlName: "reviewNote"; fieldHeight: 50; value: panel.model.reviewNote; onEdited: value => panel.model.editReviewNote(value) }
                        RowLayout {
                            ActionButton { objectName: "acceptCandidate"; text: "接受品質"; onClicked: panel.model.reviewCandidate("accepted") }
                            ActionButton { objectName: "rejectCandidate"; text: "退回"; onClicked: panel.model.reviewCandidate("rejected") }
                        }
                        ActionButton { objectName: "issuesCandidate"; text: "標記問題"; onClicked: panel.model.reviewCandidate("issues") }
                        ActionButton { objectName: "draftSelection"; text: "選用為草稿"; primary: true; enabled: !panel.model.candidate.stale && !panel.model.historyTruncated; onClicked: panel.model.useCandidate("draft") }
                        ActionButton { objectName: "approvedSelection"; text: "選用已核准版本"; enabled: !panel.model.candidate.stale && panel.model.candidate.evidence_kind !== "test_only" && !!panel.model.candidate.review && panel.model.candidate.review.verdict === "accepted" && !panel.model.historyTruncated; onClicked: panel.model.useCandidate("approved") }
                    }
                }
            }
        }
    }
}
