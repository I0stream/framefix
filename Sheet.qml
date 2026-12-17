import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    visible: true
    width: 940
    height: 760
    minimumWidth: 480
    minimumHeight: 400
    color: "#111925"
    title: "Framefix Commands"
    readonly property var rows: JSON.parse(Qt.application.arguments[Qt.application.arguments.length - 1])
    Shortcut { sequence: "Escape"; onActivated: window.close() }
    Shortcut { sequence: "Ctrl+F"; onActivated: search.forceActiveFocus() }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Frame"; font.pixelSize: 32; font.bold: true; color: "#84e5cc"; Layout.fillWidth: true }
            Button {
                text: "Open Steam"
                enabled: !cooldown.running
                onClicked: { cooldown.start(); console.warn("framefix-open-steam") }
                Timer { id: cooldown; interval: 1200 }
            }
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: ([["One screen", "one"], ["Both screens", "both"], ["Level windows", "level"],
                        ["Save workspace", "save"], ["Reopen workspace", "reopen"],
                        ["Hide Steam window", "hide-steam"], ["Show Steam window", "show-steam"]])
                delegate: Button {
                    required property var modelData
                    text: modelData[0]
                    onClicked: console.warn("framefix-panel-" + modelData[1])
                }
            }
        }
        Label {
            text: "Wait for the chime, then say a command."
            font.pixelSize: 19; color: "#d3dfee"; wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
        TextField {
            id: search
            Layout.fillWidth: true
            placeholderText: "Search commands and actions"
            font.pixelSize: 20
            onTextChanged: list.positionViewAtBeginning()
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 6
            model: window.rows.filter(r => r.join(" ").toLowerCase().includes(search.text.trim().toLowerCase()))
            ScrollBar.vertical: ScrollBar {}
            Label { visible: list.count === 0; text: "No matching commands"; color: "#d3dfee"; font.pixelSize: 20 }
            delegate: Rectangle {
                required property var modelData
                width: list.width - 15
                height: fields.implicitHeight + 30
                color: "#1c293b"
                radius: 9
                Column {
                    id: fields
                    x: 16; y: 14; width: parent.width - 32; spacing: 5
                    Text { text: modelData[0]; color: "#84e5cc"; font.pixelSize: 15; textFormat: Text.PlainText }
                    Text { width: parent.width; text: modelData[1]; color: "#ffffff"; font.pixelSize: 21; font.bold: true; wrapMode: Text.Wrap; textFormat: Text.PlainText }
                    Text { width: parent.width; text: modelData[2]; color: "#c6d6ec"; font.pixelSize: 18; wrapMode: Text.Wrap; textFormat: Text.PlainText }
                }
            }
        }
    }
}
