import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: field
    property string label: ""
    property string value: ""
    property string controlName: ""
    property int fieldHeight: 70
    signal edited(string value)
    spacing: 6
    Text { text: field.label; color: Theme.muted; font.pixelSize: 12 }
    ScrollView {
        Layout.fillWidth: true; Layout.preferredHeight: field.fieldHeight; clip: true
        TextArea {
            id: input
            objectName: field.controlName
            text: field.value
            onTextChanged: { if (text !== field.value) field.edited(text); }
            wrapMode: TextEdit.Wrap; selectByMouse: true
            color: Theme.ink; padding: 10; font.pixelSize: 13
            selectionColor: Theme.focus; selectedTextColor: Theme.studio
            Accessible.name: field.label
            background: Rectangle { color: Theme.studio; radius: 4; border.color: input.activeFocus ? Theme.focus : Theme.line }
        }
    }
}
