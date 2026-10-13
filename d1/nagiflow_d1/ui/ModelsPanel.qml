pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    required property var model
    required property var editor
    property var scrollItem: scroll.contentItem
    color: Theme.studio
    ScrollView {
        id: scroll
        objectName: "modelsScroll"
        anchors.fill: parent; anchors.margins: 24; contentWidth: availableWidth; clip: true
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        Component.onCompleted: contentItem.contentY = panel.model.scrollState.models || 0
        Connections { target: panel.scrollItem; function onMovementEnded() { panel.model.setScroll("models", panel.scrollItem.contentY); } }
        ColumnLayout {
            width: scroll.availableWidth; spacing: 18
            Text { text: "模型與可重用設定"; color: Theme.ink; font.pixelSize: 22; font.weight: Font.DemiBold }
            Text { text: "模型權重、聲音設定與執行引擎各自管理。參考聲音設定不等於訓練新模型。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true; spacing: 24
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 12
                    Text { text: "模型版本"; color: Theme.ink; font.pixelSize: 16 }
                    Text { visible: panel.model.voiceList.length === 0; text: "沒有已登錄的固定模型版本。\n未接入模型安裝／下載操作。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Repeater {
                        model: panel.model.voiceList
                        delegate: Rectangle {
                            id: bundle
                            required property var modelData
                            Layout.fillWidth: true; implicitHeight: bundleText.implicitHeight + 28
                            color: Theme.surface; radius: 5
                            Text { id: bundleText; anchors.fill: parent; anchors.margins: 14; text: bundle.modelData.voice.model_bundle.id + " v" + bundle.modelData.voice.model_bundle.revision + "\n環境：" + bundle.modelData.voice.binding.environment_id + (bundle.modelData.voice.binding.module_id.indexOf("test") >= 0 ? "\n測試 fixture；不是可用語音模型" : ""); color: Theme.ink; wrapMode: Text.Wrap }
                        }
                    }
                }
                Rectangle { implicitWidth: 1; Layout.fillHeight: true; color: Theme.line }
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 12
                    Text { text: "資料集"; color: Theme.ink; font.pixelSize: 16 }
                    Text { text: "尚未接入資料集管理。素材庫成員不會自動加入訓練。\n資料準備與固定資料版本需要資料準備模組。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    RowLayout {
                        ActionButton { text: "準備資料"; enabled: false }
                        ActionButton { text: "固定資料版本"; enabled: false }
                    }
                    Text { text: "訓練與評估尚未接入合格的訓練／評估模組；版本發布操作也未實作。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    RowLayout {
                        ActionButton { objectName: "trainingEntry"; text: "訓練"; enabled: false }
                        ActionButton { text: "評估"; enabled: false }
                        ActionButton { text: "選用模型版本"; enabled: false }
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
            Text { text: "固定聲音設定"; color: Theme.ink; font.pixelSize: 16 }
            Text { text: panel.model.engineReason; color: Theme.warning; wrapMode: Text.Wrap; Layout.fillWidth: true }
            Repeater {
                model: panel.model.voiceList
                delegate: ColumnLayout {
                    id: voice
                    required property var modelData
                    Layout.fillWidth: true; spacing: 8
                    ActionButton { text: voice.modelData.voice.profile.id + " v" + voice.modelData.voice.profile.revision; checked: panel.model.voice.voice && panel.model.voice.voice.profile.id === voice.modelData.voice.profile.id; onClicked: panel.model.selectVoice(voice.modelData.voice.profile.id) }
                    Text { text: "執行模組：" + voice.modelData.voice.binding.module_id + " " + voice.modelData.voice.binding.module_version + "\n固定設定：" + JSON.stringify(voice.modelData.voice.settings); color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Repeater {
                        model: voice.modelData.voice.references
                        delegate: Text {
                            required property var modelData
                            text: "參考素材：" + modelData.audio.asset.id + " v" + modelData.audio.asset.revision + "\n範圍：" + modelData.samples.start + "–" + modelData.samples.end + " samples / " + modelData.audio.sample_rate + " Hz\n逐字稿：" + modelData.transcript + "\n同意／來源：" + modelData.consent_reference
                            color: Theme.ink; wrapMode: Text.Wrap; Layout.fillWidth: true; font.pixelSize: 12
                        }
                    }
                }
            }
            Disclosure {
                title: "登錄聲音設定（公開契約輸入）"; Layout.fillWidth: true
                DraftField { Layout.fillWidth: true; label: "voice.profile.register arguments JSON；只接受已驗證模型與管理素材"; controlName: "profileArguments"; fieldHeight: 130; value: panel.model.profileDraft; onEdited: value => panel.model.editProfile(value) }
                ActionButton { objectName: "registerProfile"; text: "檢查並登錄固定設定"; onClicked: panel.model.registerProfile() }
                Text { text: "無合格引擎時登錄會被公開 handler 拒絕，輸入仍保留。模型／服務不會在此下載或啟動。"; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
            Text { text: "執行引擎／模組"; color: Theme.ink; font.pixelSize: 16 }
            ModulePanel { model: panel.editor; Layout.fillWidth: true; implicitHeight: 460 }
        }
    }
}
