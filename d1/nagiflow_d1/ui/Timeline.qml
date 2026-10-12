pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: timeline
    property var model
    property var playback
    property real zoom: 1
    readonly property real labelWidth: 122
    readonly property real sequenceWidth: Math.max(trackView.width-24, (trackView.width-24)*zoom)
    readonly property int duration: model.composition.duration || 1
    color: Theme.studio
    clip: true
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        RowLayout {
            Layout.fillWidth: true; Layout.preferredHeight: 46
            Layout.leftMargin: 18; Layout.rightMargin: 18; spacing: 6
            Text { text: "主序列"; color: Theme.ink; font.pixelSize: 14; font.weight: Font.DemiBold }
            Rectangle { Layout.leftMargin: 8; Layout.preferredWidth: 1; Layout.preferredHeight: 15; color: Theme.line }
            Text { text: (timeline.duration/30).toFixed(0) + " 秒"; color: Theme.muted; font.pixelSize: 12; Layout.leftMargin: 8 }
            Item { Layout.fillWidth: true }
            ActionButton { glyph: "undo"; quiet: true; hint: "復原（Ctrl+Z）"; enabled: timeline.model.canUndo && !timeline.playback.busy; onClicked: timeline.model.undo() }
            ActionButton { glyph: "redo"; quiet: true; hint: "重做（Ctrl+Shift+Z）"; enabled: timeline.model.canRedo && !timeline.playback.busy; onClicked: timeline.model.redo() }
            Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 15; color: Theme.line; Layout.leftMargin: 8; Layout.rightMargin: 8 }
            ActionButton { glyph: "minus"; quiet: true; hint: "縮小時間軸"; enabled: timeline.zoom > 1; onClicked: timeline.zoom = Math.max(1,timeline.zoom/1.4) }
            ActionButton { glyph: "plus"; quiet: true; hint: "放大時間軸"; enabled: timeline.zoom < 6; onClicked: timeline.zoom = Math.min(6,timeline.zoom*1.4) }
            ActionButton { text: "符合視窗"; quiet: true; onClicked: timeline.zoom = 1 }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            Column {
                width: timeline.labelWidth
                Rectangle { width: parent.width; height: 33; color: Theme.studio; Text { x: 18; anchors.verticalCenter: parent.verticalCenter; text: "軌道"; color: Theme.muted; font.pixelSize: 11 } }
                Repeater {
                    model: timeline.model.tracks
                    delegate: Rectangle {
                        id: trackLabel
                        required property var modelData
                        width: timeline.labelWidth; height: 64
                        color: Theme.surface
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.studio }
                        Row { x: 18; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                            Icon { name: trackLabel.modelData.kind === "caption" ? "caption" : trackLabel.modelData.kind === "audio" ? "audio" : "image"; ink: Theme.muted; width: 18; height: 18 }
                            Text { text: trackLabel.modelData.name; color: Theme.ink; font.pixelSize: 12 }
                        }
                    }
                }
            }
            Flickable {
                id: trackView
                objectName: "timelineView"
                anchors.left: parent.left; anchors.leftMargin: timeline.labelWidth
                anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                contentWidth: timeline.sequenceWidth+24; contentHeight: 225
                flickableDirection: Flickable.HorizontalFlick; boundsBehavior: Flickable.StopAtBounds; clip: true
                ScrollBar.horizontal: ScrollBar { policy: ScrollBar.AsNeeded }
                Column {
                    width: timeline.sequenceWidth
                    Rectangle {
                        id: ruler
                        objectName: "timeRuler"
                        width: timeline.sequenceWidth; height: 33; color: Theme.studio
                        Repeater {
                            model: Math.floor(timeline.duration/30)+1
                            Item {
                                id: rulerTick
                                required property int index
                                x: index*30/timeline.duration*timeline.sequenceWidth
                                width: 46; height: 33
                                Rectangle { width: 1; height: 6; anchors.bottom: parent.bottom; color: Theme.muted }
                                Text { x: 4; y: 6; text: "00:" + String(rulerTick.index).padStart(2,"0"); color: Theme.muted; font.pixelSize: 11 }
                            }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onPressed: mouse => timeline.playback.seek(Math.floor(mouse.x/timeline.sequenceWidth*timeline.duration)); onPositionChanged: mouse => { if (pressed) timeline.playback.seek(Math.floor(mouse.x/timeline.sequenceWidth*timeline.duration)); } }
                    }
                    Repeater {
                        model: timeline.model.tracks
                        delegate: Rectangle {
                            id: track
                            required property var modelData
                            width: timeline.sequenceWidth; height: 64; color: Theme.surface
                            Rectangle { anchors.bottom: parent.bottom; height: 1; width: parent.width; color: Theme.studio }
                            MouseArea { anchors.fill: parent; onClicked: mouse => timeline.playback.seek(Math.floor(mouse.x/timeline.sequenceWidth*timeline.duration)) }
                            Repeater {
                                model: track.modelData.clips
                                delegate: Rectangle {
                                    id: clip
                                    required property var modelData
                                    objectName: "clip_" + modelData.key.replace(":", "_")
                                    x: (modelData.start || 0)/timeline.duration*timeline.sequenceWidth
                                    y: 7; width: Math.max(12,modelData.duration/timeline.duration*timeline.sequenceWidth-3); height: 50; radius: 4
                                    color: track.modelData.kind === "caption" ? Theme.caption : track.modelData.kind === "audio" ? Theme.audio : Theme.visual
                                    border.width: modelData.selected ? 2 : 0; border.color: Theme.focus; clip: true
                                    Image { x: 2; y: 2; height: 46; width: 82; visible: clip.modelData.kind === "image"; source: clip.modelData.url || ""; fillMode: Image.PreserveAspectCrop; opacity: .65 }
                                    Text { x: clip.modelData.kind === "image" ? 92 : 10; y: 8; width: parent.width-x-10; text: clip.modelData.name; color: Theme.clipInk; font.pixelSize: 12; elide: Text.ElideRight }
                                    Text { x: clip.modelData.kind === "image" ? 92 : 10; y: 28; width: parent.width-x-10; visible: track.modelData.kind !== "audio"; text: (clip.modelData.duration/30).toFixed(1) + " 秒"; color: Theme.clipMuted; font.pixelSize: 10 }
                                    Canvas {
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; height: 21
                                        visible: track.modelData.kind === "audio"
                                        onWidthChanged: requestPaint()
                                        onPaint: { let c=getContext("2d"); c.reset(); let values=clip.modelData.waveform || []; c.strokeStyle=Theme.waveform; c.lineWidth=1.5; for (let i=0;i<values.length;i++) { let h=Math.min(height/2,values[i]*120); c.beginPath(); c.moveTo(i/values.length*width,height/2-h); c.lineTo(i/values.length*width,height/2+h); c.stroke(); } }
                                    }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: mouse => { timeline.model.select(clip.modelData.key); timeline.playback.seek(Math.floor((clip.x+mouse.x)/timeline.sequenceWidth*timeline.duration)); } }
                                    Accessible.role: Accessible.Button
                                    Accessible.name: "選取" + track.modelData.name + "片段 " + modelData.name
                                    Accessible.onPressAction: timeline.model.select(modelData.key)
                                    activeFocusOnTab: true
                                    Keys.onReturnPressed: timeline.model.select(modelData.key)
                                    Rectangle { anchors.fill: parent; color: "transparent"; border.color: Theme.ink; border.width: clip.activeFocus ? 2 : 0; radius: 4 }
                                }
                            }
                        }
                    }
                }
                Rectangle {
                    x: timeline.playback.frame/timeline.duration*timeline.sequenceWidth
                    y: 26; width: 1.5; height: 199; color: Theme.focus; z: 20
                    Rectangle { x: -5; y: -20; width: 11; height: 20; radius: 3; color: Theme.focus }
                }
            }
        }
    }
}
