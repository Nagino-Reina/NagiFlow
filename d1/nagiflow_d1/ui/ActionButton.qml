import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Button {
    id: control
    property string glyph: ""
    property string hint: ""
    property bool primary: false
    property bool quiet: false
    implicitHeight: 34
    implicitWidth: Math.max(text.length ? 80 : 34, row.implicitWidth + 24)
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: hint || text
    ToolTip.visible: hovered && hint.length > 0
    ToolTip.text: hint
    ToolTip.delay: 500
    opacity: enabled ? 1 : .38
    contentItem: RowLayout {
        id: row
        spacing: 7
        Icon { visible: control.glyph.length > 0; name: control.glyph; ink: control.primary ? Theme.studio : Theme.ink; Layout.alignment: Qt.AlignVCenter }
        Text { visible: control.text.length > 0; text: control.text; color: control.primary ? Theme.studio : Theme.ink; font.pixelSize: 13; font.weight: control.primary ? Font.DemiBold : Font.Normal; Layout.alignment: Qt.AlignVCenter }
    }
    background: Rectangle {
        radius: 5
        color: control.primary ? (control.down ? Theme.primaryPressed : control.hovered ? Theme.primaryHover : Theme.focus) : control.down || control.hovered || control.checked ? Theme.raised : control.quiet ? "transparent" : Theme.surface
        border.width: control.activeFocus ? 2 : control.quiet || control.primary ? 0 : 1
        border.color: control.activeFocus ? (control.primary ? Theme.studio : Theme.focus) : Theme.line
    }
}
