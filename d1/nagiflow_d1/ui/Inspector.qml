import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    property var model
    property var playback
    color: Theme.surface
    ScrollView {
        anchors.fill: parent; anchors.margins: 18; clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ColumnLayout {
        width: panel.width-36; spacing: 16
        RowLayout {
            Text { text: "屬性"; color: Theme.ink; font.pixelSize: 15; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Text { text: panel.model.selection.kind === "caption" ? "字幕" : panel.model.selection.kind === "audio" ? "音訊" : "影像"; color: Theme.muted; font.pixelSize: 12 }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
        Text { text: panel.model.selection.kind === "caption" ? "字幕內容" : panel.model.selection.name || "選取一個片段"; color: Theme.ink; font.pixelSize: 14; font.weight: Font.DemiBold; wrapMode: Text.Wrap; Layout.fillWidth: true }
        ScrollView {
            Layout.fillWidth: true; Layout.preferredHeight: 100
            visible: panel.model.selection.kind === "caption"
            TextArea {
                id: captionText
                objectName: "captionText"
                text: panel.model.draftText
                onTextChanged: { if (text !== panel.model.draftText) panel.model.editDraft(text, propertySlider.value); }
                wrapMode: TextEdit.Wrap; color: Theme.ink; font.pixelSize: 14; padding: 12
                selectByMouse: true; selectionColor: Theme.focus; selectedTextColor: Theme.studio
                Accessible.name: "字幕內容"
                background: Rectangle { color: Theme.studio; radius: 5; border.color: captionText.activeFocus ? Theme.focus : Theme.line }
            }
        }
        RowLayout {
            Text { text: panel.model.selection.kind === "caption" ? "文字大小" : panel.model.selection.kind === "audio" ? "音量" : "不透明度"; color: Theme.muted; font.pixelSize: 12 }
            Item { Layout.fillWidth: true }
            Text { text: Math.round(propertySlider.value) + (panel.model.selection.kind === "caption" ? " px" : panel.model.selection.kind === "audio" ? " dB" : "%"); color: Theme.ink; font.pixelSize: 13 }
        }
        Slider {
            id: propertySlider
            objectName: "propertySlider"
            Layout.fillWidth: true
            from: panel.model.selection.kind === "caption" ? 8 : panel.model.selection.kind === "audio" ? -60 : 0
            to: panel.model.selection.kind === "caption" ? 64 : panel.model.selection.kind === "audio" ? 12 : 100
            value: panel.model.draftValue; stepSize: 1
            onMoved: panel.model.editDraft(captionText.text, value)
            Accessible.name: panel.model.selection.kind === "caption" ? "文字大小" : panel.model.selection.kind === "audio" ? "音量" : "不透明度"
            background: Rectangle { x: propertySlider.leftPadding; y: propertySlider.topPadding + propertySlider.availableHeight/2-height/2; width: propertySlider.availableWidth; height: 3; radius: 2; color: Theme.line; Rectangle { width: propertySlider.visualPosition*parent.width; height: parent.height; color: Theme.focus; radius: 2 } }
            handle: Rectangle { x: propertySlider.leftPadding + propertySlider.visualPosition*(propertySlider.availableWidth-width); y: propertySlider.topPadding + propertySlider.availableHeight/2-height/2; width: 14; height: 14; radius: 7; color: Theme.ink; border.width: propertySlider.activeFocus ? 3 : 0; border.color: Theme.focus }
        }
        ActionButton { objectName: "applyButton"; text: "套用變更"; glyph: "check"; primary: true; Layout.fillWidth: true; enabled: !panel.playback.busy; onClicked: panel.model.apply(captionText.text, propertySlider.value) }
        ActionButton { objectName: "discardEditorDraft"; text: "放棄草稿並載入最新"; Layout.fillWidth: true; enabled: !panel.playback.busy; onClicked: panel.model.discardDraft() }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
        GridLayout {
            columns: 2; columnSpacing: 20; rowSpacing: 12; Layout.fillWidth: true
            Text { text: "開始"; color: Theme.muted; font.pixelSize: 12 }
            Text { text: ((panel.model.selection.start || 0)/30).toFixed(2) + " 秒"; color: Theme.ink; font.pixelSize: 12; Layout.alignment: Qt.AlignRight }
            Text { text: "長度"; color: Theme.muted; font.pixelSize: 12 }
            Text { text: ((panel.model.selection.duration || 0)/30).toFixed(2) + " 秒"; color: Theme.ink; font.pixelSize: 12; Layout.alignment: Qt.AlignRight }
            Text { text: "影格率"; color: Theme.muted; font.pixelSize: 12 }
            Text { text: "30 fps"; color: Theme.ink; font.pixelSize: 12; Layout.alignment: Qt.AlignRight }
        }
        Text { text: "套用後會儲存至專案。\n可使用復原回到上一步。"; color: Theme.muted; font.pixelSize: 11; lineHeight: 1.5; Layout.fillWidth: true }
    }
    }
}
