pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: strip
    required property var model
    property bool expanded: false
    implicitHeight: expanded ? 180 : 40
    color: Theme.surface
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 5; spacing: 4
        RowLayout {
            Layout.fillWidth: true
            ActionButton { objectName: "tasksToggle"; text: "任務（" + strip.model.tasks.length + "）"; quiet: true; checked: strip.expanded; onClicked: strip.expanded = !strip.expanded }
            Text { text: "工作歸屬目前專案；切換工作區不中斷工作"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight }
            Text { text: "資源／進度／ETA：未知"; color: Theme.muted; font.pixelSize: 11 }
        }
        Text { visible: strip.expanded && strip.model.tasks.length === 0; text: "尚無任務。未接入的下載、訓練或生成不會顯示成功。"; color: Theme.muted; Layout.leftMargin: 12 }
        ListView {
            id: tasks
            visible: strip.expanded; Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            model: strip.model.tasks
            ScrollBar.vertical: ScrollBar {}
            delegate: RowLayout {
                id: task
                required property var modelData
                width: tasks.width; height: 44; spacing: 10
                Text { text: task.modelData.id; color: Theme.ink; Layout.preferredWidth: 240; elide: Text.ElideMiddle; font.pixelSize: 11 }
                Text { text: task.modelData.state + (task.modelData.evidence_kind === "test_only" ? "（測試）" : ""); color: task.modelData.state === "succeeded" ? Theme.focus : Theme.warning; Layout.preferredWidth: 125 }
                Text { text: "本次觀察 " + task.modelData.observed_seconds + " 秒；總耗時未知"; color: Theme.muted; font.pixelSize: 11; Layout.preferredWidth: 205 }
                Text { text: task.modelData.error || "專案：" + task.modelData.project_id; color: task.modelData.error ? Theme.warning : Theme.muted; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 11 }
                ActionButton { text: "產物"; enabled: !!task.modelData.candidate_id || !!task.modelData.output; onClicked: strip.model.openTask(task.modelData.id) }
            }
        }
    }
}
