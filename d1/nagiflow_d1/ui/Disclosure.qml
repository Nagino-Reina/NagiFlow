import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: section
    property string title: ""
    default property alias content: body.data
    CheckBox { id: toggle; text: section.title }
    ColumnLayout { id: body; visible: toggle.checked; Layout.fillWidth: true }
}
