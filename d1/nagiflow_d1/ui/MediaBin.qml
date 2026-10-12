pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: bin
    property var model
    property var playback
    signal importRequested()
    color: Theme.surface
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 16; spacing: 14
        RowLayout {
            Text { text: "素材庫"; color: Theme.ink; font.pixelSize: 15; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            ActionButton { glyph: "plus"; quiet: true; hint: "匯入素材（PNG、PPM、WAV、MKV）"; onClicked: bin.importRequested() }
        }
        TextField {
            id: search
            objectName: "assetSearch"
            Layout.fillWidth: true; implicitHeight: 34
            placeholderText: "搜尋素材"; color: Theme.ink; placeholderTextColor: Theme.muted
            font.pixelSize: 13; leftPadding: 12; selectionColor: Theme.focus; selectedTextColor: Theme.studio
            Accessible.name: "搜尋素材"
            background: Rectangle { radius: 5; color: Theme.studio; border.color: search.activeFocus ? Theme.focus : Theme.line }
        }
        RowLayout {
            Text { text: "專案素材"; color: Theme.muted; font.pixelSize: 12 }
            Item { Layout.fillWidth: true }
            Text { text: bin.model.assets.length + " 個"; color: Theme.muted; font.pixelSize: 12 }
        }
        ListView {
            id: assetList
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true; spacing: 8
            model: bin.model.assets
            ScrollBar.vertical: ScrollBar {}
            delegate: ItemDelegate {
                id: asset
                required property var modelData
                width: assetList.width
                height: visible ? 78 : 0
                visible: search.text.length === 0 || modelData.name.toLowerCase().includes(search.text.toLowerCase())
                padding: 8; hoverEnabled: true
                Accessible.name: "選取素材 " + modelData.name
                onClicked: bin.model.selectAsset(modelData.id)
                onDoubleClicked: bin.model.insertAsset(bin.playback.frame)
                background: Rectangle { color: asset.modelData.selected || asset.hovered ? Theme.raised : Theme.studio; radius: 5; border.color: asset.activeFocus || asset.modelData.selected ? Theme.focus : "transparent" }
                contentItem: RowLayout {
                    spacing: 10
                    Rectangle {
                        Layout.preferredWidth: 82; Layout.preferredHeight: 54; color: Theme.surface; radius: 3; clip: true
                        Image { anchors.fill: parent; source: asset.modelData.url; fillMode: Image.PreserveAspectCrop; visible: source.toString().length > 0 }
                        Icon { anchors.centerIn: parent; visible: asset.modelData.kind !== "image"; name: asset.modelData.kind === "audio" ? "audio" : "image"; ink: Theme.focus; width: 28; height: 28 }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 5
                        Text { text: asset.modelData.name; color: Theme.ink; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { text: asset.modelData.format + (asset.modelData.kind === "audio" ? "  音訊" : "  影像"); color: Theme.muted; font.pixelSize: 11 }
                    }
                }
            }
        }
        ActionButton { objectName: "insertAsset"; text: "加入時間軸"; glyph: "plus"; Layout.fillWidth: true; enabled: bin.model.selectedAsset.length > 0 && !bin.playback.busy; onClicked: bin.model.insertAsset(bin.playback.frame) }
        Text { text: "支援 PNG、PPM、WAV、MKV\n每個素材上限 64 MiB"; color: Theme.muted; font.pixelSize: 11; lineHeight: 1.5; Layout.fillWidth: true }
    }
}
