import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import "ui" as Studio

ApplicationWindow {
    id: window
    required property var editor
    required property var controller
    required property var workspaces
    property bool detailsVisible: true
    property int workspacePage: window.workspaces.page
    visible: true
    width: Math.min(1500, Math.max(1080, Screen.desktopAvailableWidth-60)); height: Math.min(920, Math.max(740, Screen.desktopAvailableHeight-70))
    minimumWidth: 1080; minimumHeight: 740
    title: window.editor.projectName + " — NagiFlow"
    color: Studio.Theme.studio
    palette.window: Studio.Theme.studio
    palette.windowText: Studio.Theme.ink
    palette.base: Studio.Theme.studio
    palette.alternateBase: Studio.Theme.surface
    palette.text: Studio.Theme.ink
    palette.button: Studio.Theme.surface
    palette.buttonText: Studio.Theme.ink
    palette.highlight: Studio.Theme.focus
    palette.highlightedText: Studio.Theme.studio
    palette.toolTipBase: Studio.Theme.raised
    palette.toolTipText: Studio.Theme.ink
    font.family: "Microsoft JhengHei UI"
    font.pixelSize: 13
    onClosing: close => { if (window.editor.exporting && !closeConfirm.acceptedClose) { close.accepted=false; closeConfirm.open(); } else { window.editor.saveLayout(leftPane.width,rightPane.width,timelinePane.height); } }
    Component.onCompleted: {
        if (window.editor.layoutState.left) leftPane.SplitView.preferredWidth = window.editor.layoutState.left;
        if (window.editor.layoutState.right) rightPane.SplitView.preferredWidth = window.editor.layoutState.right;
        if (window.editor.layoutState.timeline) timelinePane.SplitView.preferredHeight = window.editor.layoutState.timeline;
    }
    function editorFocused() { return window.activeFocusItem && (window.activeFocusItem instanceof TextInput || window.activeFocusItem instanceof TextEdit); }
    Shortcut { sequence: "Space"; enabled: !window.editorFocused(); onActivated: window.controller.playing ? window.controller.pause() : window.controller.play() }
    Shortcut { sequence: "Left"; enabled: !window.editorFocused(); onActivated: window.controller.seek(window.controller.frame-1) }
    Shortcut { sequence: "Right"; enabled: !window.editorFocused(); onActivated: window.controller.seek(window.controller.frame+1) }
    Shortcut { sequence: "Home"; enabled: !window.editorFocused(); onActivated: window.controller.seek(0) }
    Shortcut { sequence: "End"; enabled: !window.editorFocused(); onActivated: window.controller.seek(window.controller.lastFrame) }
    Shortcut { sequence: "Ctrl+Z"; enabled: !window.editorFocused() && !window.controller.busy; onActivated: window.editor.undo() }
    Shortcut { sequence: "Ctrl+Shift+Z"; enabled: !window.editorFocused() && !window.controller.busy; onActivated: window.editor.redo() }
    FileDialog {
        id: importDialog
        title: "匯入素材"
        nameFilters: ["支援的素材 (*.png *.ppm *.wav *.mkv)"]
        onAccepted: window.editor.importFile(selectedFile)
    }
    Dialog {
        id: closeConfirm
        property bool acceptedClose: false
        anchors.centerIn: parent
        title: "匯出仍在執行"
        modal: true; standardButtons: Dialog.Ok | Dialog.Cancel
        Label { text: "關閉展示版會停止這次執行。完成狀態會在下次開啟時重新確認。"; wrapMode: Text.Wrap; width: 390 }
        onAccepted: { acceptedClose = true; window.close(); }
    }
    Popup {
        id: exportPopup
        objectName: "exportPopup"
        x: window.width-width-24; y: 61; width: 350; padding: 22
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        background: Rectangle { color: Studio.Theme.surface; radius: 7; border.color: Studio.Theme.line }
        contentItem: ColumnLayout {
            spacing: 14
            Text { text: "匯出影片"; color: Studio.Theme.ink; font.pixelSize: 17; font.weight: Font.DemiBold }
            Text { text: window.editor.composition.width + " × " + window.editor.composition.height + "    30 fps\nMatroska 影片（MKV）"; color: Studio.Theme.muted; font.pixelSize: 13; lineHeight: 1.6 }
            BusyIndicator { running: window.editor.exporting; visible: running; Layout.preferredHeight: 32 }
            Text { text: window.editor.exportState === "succeeded" ? "匯出完成" : window.editor.exporting ? "正在匯出…" : window.editor.exportState ? "請查看下方狀態訊息" : "匯出目前已儲存的主序列。"; color: Studio.Theme.ink; font.pixelSize: 13 }
            Studio.ActionButton { objectName: "startExport"; text: window.editor.exportState === "succeeded" ? "開啟輸出資料夾" : "開始匯出"; glyph: window.editor.exportState === "succeeded" ? "folder" : "export"; primary: true; enabled: !window.editor.exporting; Layout.fillWidth: true; onClicked: window.editor.exportState === "succeeded" ? window.editor.openExport() : window.editor.exportVideo() }
        }
    }
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 58; color: Studio.Theme.studio
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 20; spacing: 12
                Studio.Icon { name: "wave"; ink: Studio.Theme.focus; implicitWidth: 27; implicitHeight: 27 }
                Text { text: "NagiFlow"; color: Studio.Theme.ink; font.family: "Segoe UI"; font.pixelSize: 20; font.weight: Font.DemiBold }
                Rectangle { Layout.leftMargin: 12; Layout.rightMargin: 12; implicitWidth: 1; implicitHeight: 22; color: Studio.Theme.line }
                ColumnLayout { spacing: 3
                    Text { text: window.editor.projectName; color: Studio.Theme.ink; font.pixelSize: 13; elide: Text.ElideRight; Layout.maximumWidth: window.width*0.3 }
                    Text { text: "本機專案  /  版本 " + window.editor.revision; color: Studio.Theme.muted; font.pixelSize: 10 }
                }
                Item { Layout.fillWidth: true }
                Studio.ActionButton { objectName: "editTab"; text: "編輯"; quiet: true; checked: window.workspacePage === 0; onClicked: window.workspaces.switchPage(0) }
                Studio.ActionButton { objectName: "moduleTab"; text: "模型"; glyph: "module"; quiet: true; checked: window.workspacePage === 1; onClicked: window.workspaces.switchPage(1) }
                Studio.ActionButton { objectName: "assetsTab"; text: "素材"; quiet: true; checked: window.workspacePage === 2; onClicked: window.workspaces.switchPage(2) }
                Rectangle { implicitWidth: 1; implicitHeight: 20; color: Studio.Theme.line; Layout.leftMargin: 8; Layout.rightMargin: 8 }
                Studio.ActionButton { text: "匯入"; glyph: "plus"; hint: "匯入素材"; onClicked: importDialog.open() }
                Studio.ActionButton { objectName: "exportButton"; text: "匯出影片"; glyph: "export"; primary: true; onClicked: exportPopup.open() }
            }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Studio.Theme.line }
        StackLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            currentIndex: window.workspacePage
            SplitView {
                id: verticalSplit
                orientation: Qt.Vertical
                handle: Rectangle { implicitWidth: 5; implicitHeight: 5; color: SplitHandle.hovered || SplitHandle.pressed ? Studio.Theme.focus : Studio.Theme.studio }
                SplitView {
                    id: panels
                    SplitView.fillHeight: true; SplitView.minimumHeight: 350
                    handle: Rectangle { implicitWidth: 5; implicitHeight: 5; color: SplitHandle.hovered || SplitHandle.pressed ? Studio.Theme.focus : Studio.Theme.studio }
                    Studio.MediaBin { id: leftPane; model: window.editor; playback: window.controller; SplitView.preferredWidth: 278; SplitView.minimumWidth: 210; SplitView.maximumWidth: 390; onImportRequested: importDialog.open() }
                    Rectangle {
                        SplitView.fillWidth: true; SplitView.minimumWidth: 430; color: Studio.Theme.studio
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 18; spacing: 12
                            RowLayout {
                                Text { text: "專案預覽"; color: Studio.Theme.ink; font.pixelSize: 14; font.weight: Font.DemiBold }
                                Item { Layout.fillWidth: true }
                                Studio.ActionButton { objectName: "fromClip"; text: "前往素材"; quiet: true; enabled: !!window.editor.selection.key; onClicked: window.workspaces.fromClip() }
                                Text { text: "代理預覽  /  " + window.editor.composition.width + " × " + window.editor.composition.height; color: Studio.Theme.muted; font.pixelSize: 11 }
                            }
                            Item {
                                Layout.fillWidth: true; Layout.fillHeight: true
                                Rectangle {
                                    anchors.centerIn: parent
                                    width: Math.min(parent.width,parent.height*16/9); height: width*9/16
                                    color: Studio.Theme.preview
                                    Image { objectName: "programImage"; anchors.fill: parent; fillMode: Image.PreserveAspectFit; cache: false; source: window.controller.generation > 0 ? "image://frames/current?"+window.controller.generation : "" }
                                    Text { anchors.centerIn: parent; visible: window.controller.generation === 0; text: "正在載入預覽…"; color: Studio.Theme.muted; font.pixelSize: 13 }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 8
                                Text { text: window.controller.timecode; color: Studio.Theme.ink; font.pixelSize: 13; font.letterSpacing: 1 }
                                Item { Layout.fillWidth: true }
                                Studio.ActionButton { glyph: "previous"; quiet: true; hint: "上一影格（←）"; onClicked: window.controller.seek(window.controller.frame-1) }
                                Studio.ActionButton { objectName: "playButton"; glyph: window.controller.playing ? "pause" : "play"; primary: true; hint: window.controller.playing ? "暫停（Space）" : "播放（Space）"; onClicked: window.controller.playing ? window.controller.pause() : window.controller.play() }
                                Studio.ActionButton { glyph: "next"; quiet: true; hint: "下一影格（→）"; onClicked: window.controller.seek(window.controller.frame+1) }
                                Item { Layout.fillWidth: true }
                                Text { text: (window.controller.lastFrame+1)/30 + " 秒"; color: Studio.Theme.muted; font.pixelSize: 12 }
                            }
                        }
                    }
                    Studio.Inspector { id: rightPane; model: window.editor; playback: window.controller; SplitView.preferredWidth: 264; SplitView.minimumWidth: 222; SplitView.maximumWidth: 370 }
                }
                Studio.Timeline { id: timelinePane; model: window.editor; playback: window.controller; SplitView.preferredHeight: 292; SplitView.minimumHeight: 278; SplitView.maximumHeight: 430 }
            }
            Studio.ModelsPanel { model: window.workspaces; editor: window.editor }
            Studio.AssetsPanel { model: window.workspaces }
        }
        Studio.TaskStrip { model: window.workspaces; Layout.fillWidth: true }
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 34; color: Studio.Theme.surface
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18; spacing: 10
                Rectangle { implicitWidth: 6; implicitHeight: 6; radius: 3; color: window.editor.error ? Studio.Theme.warning : Studio.Theme.focus }
                Text { text: window.editor.message; color: window.editor.error ? Studio.Theme.warning : Studio.Theme.muted; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                Text { visible: !window.controller.busy && !window.editor.exporting; text: "Space 播放  /  ← → 逐格"; color: Studio.Theme.muted; font.pixelSize: 10 }
                Text { visible: window.controller.busy; text: "正在更新預覽…"; color: Studio.Theme.focus; font.pixelSize: 11 }
                Text { visible: window.editor.exporting; text: "影片匯出中…"; color: Studio.Theme.focus; font.pixelSize: 11 }
            }
        }
    }
}
