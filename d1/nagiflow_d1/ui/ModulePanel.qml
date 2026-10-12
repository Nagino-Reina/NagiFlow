pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

Rectangle {
    id: panel
    property var model
    color: Theme.studio
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 32; spacing: 20
        Text { text: "模組工作區"; color: Theme.ink; font.pixelSize: 22; font.weight: Font.DemiBold }
        Text { text: "檢查執行能力與版本。停用模組只會阻擋新工作，已接受的工作會保留原模組綁定。"; color: Theme.muted; font.pixelSize: 13; wrapMode: Text.Wrap; Layout.fillWidth: true }
        Repeater {
            model: panel.model.modules
            delegate: Rectangle {
                id: module
                required property var modelData
                required property int index
                Layout.fillWidth: true; implicitHeight: 245; radius: 6; color: Theme.surface; border.color: Theme.line
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 24; spacing: 16
                    RowLayout {
                        Icon { name: "module"; implicitWidth: 28; implicitHeight: 28; ink: Theme.focus }
                        ColumnLayout {
                            Layout.leftMargin: 10; spacing: 4
                            Text { text: "媒體預覽與匯出"; color: Theme.ink; font.pixelSize: 17; font.weight: Font.DemiBold }
                            Text { text: module.modelData.manifest.binding.module_id + "   " + module.modelData.manifest.binding.module_version; color: Theme.muted; font.pixelSize: 12 }
                        }
                        Item { Layout.fillWidth: true }
                        Text { text: module.modelData.enabled ? "已啟用" : "已停用"; color: module.modelData.enabled ? Theme.focus : Theme.warning; font.pixelSize: 13 }
                    }
                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
                    RowLayout {
                        spacing: 32
                        ColumnLayout { Text { text: "介面版本"; color: Theme.muted; font.pixelSize: 12 } Text { text: "Media v" + module.modelData.manifest.binding.contract_major; color: Theme.ink; font.pixelSize: 14 } }
                        ColumnLayout { Text { text: "安裝檢查"; color: Theme.muted; font.pixelSize: 12 } Text { text: module.modelData.ready ? "可執行" : "不可執行"; color: Theme.ink; font.pixelSize: 14 } }
                        ColumnLayout { Text { text: "可用能力"; color: Theme.muted; font.pixelSize: 12 } Text { text: "預覽、逐格算圖、影片匯出"; color: Theme.ink; font.pixelSize: 14 } }
                        Item { Layout.fillWidth: true }
                    }
                    Text { text: "安裝檢查不代表所有素材與效果已通過品質驗證。"; color: Theme.muted; font.pixelSize: 12 }
                    RowLayout {
                        ActionButton { objectName: "probeModule"; text: "檢查模組"; onClicked: panel.model.moduleAction("probe",module.index) }
                        ActionButton { objectName: "toggleModule"; text: module.modelData.enabled ? "停用模組" : "啟用模組"; onClicked: panel.model.moduleAction(module.modelData.enabled ? "disable" : "enable",module.index) }
                        Item { Layout.fillWidth: true }
                        Text { text: "版本與環境固定綁定"; color: Theme.muted; font.pixelSize: 11 }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true; implicitHeight: 92; color: Theme.surface; radius: 6
            Column { anchors.left: parent.left; anchors.right: parent.right; anchors.margins: 24; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Text { text: "AI 生成與模型訓練"; color: Theme.ink; font.pixelSize: 14 }
                Text { text: "尚未安裝實作模組。這個展示版不會模擬生成結果。"; color: Theme.muted; font.pixelSize: 13 }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
