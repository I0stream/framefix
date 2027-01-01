import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Qt.labs.folderlistmodel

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
    FolderListModel {
        id: recorder
        folder: Qt.application.arguments[Qt.application.arguments.length - 2]
        nameFilters: ["idle", "running", "changing", "other", "unknown"]
        showDirs: false
    }
    FolderListModel {
        id: cutouts
        folder: recorder.folder
        nameFilters: ["cutouts-busy"]
        showDirs: false
    }
    Dialog {
        id: headset
        title: "Headset · Steam Link"
        anchors.centerIn: parent
        modal: true
        standardButtons: Dialog.Ok
        Label {
            width: 370
            wrapMode: Text.Wrap
            text: "Confirm desktop sharing has stopped. On the iPad, open Steam Link and tap Start Playing. This shows your entire headset view."
        }
    }
    Shortcut { sequence: "Escape"; onActivated: window.close() }
    Shortcut { sequence: "Ctrl+F"; onActivated: search.forceActiveFocus() }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Framefix"; font.pixelSize: 32; font.bold: true; color: "#84e5cc"; Layout.fillWidth: true }
            Button {
                text: cutouts.count ? "Session busy" : "Occlusion on"
                enabled: cutouts.status === FolderListModel.Ready && !cutouts.count && !launchDelay.running
                onClicked: { launchDelay.start(); console.warn("framefix-occlusion-on") }
                Timer { id: launchDelay; interval: 2000 }
            }
            Button {
                text: "Occlusion off"
                onClicked: console.warn("framefix-occlusion-off")
            }
            Button {
                text: "Open Steam"
                enabled: !cooldown.running
                onClicked: { cooldown.start(); console.warn("framefix-open-steam") }
                Timer { id: cooldown; interval: 1200 }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Repeater {
                model: recorder
                delegate: Label {
                    required property string fileName
                    Layout.fillWidth: true
                    color: fileName === "running" ? "#ff968d" : "#d3dfee"
                    wrapMode: Text.Wrap
                    text: ({running: "● Framefix recording", idle: "Recorder idle",
                            other: "Framecorder in use · check its tab",
                            changing: "Recorder changing state…", unknown: "Status unavailable"})[fileName]
                }
            }
            Button {
                text: "Start recording"
                onClicked: console.warn("framefix-record-start")
            }
            Button {
                text: "Stop recording"
                onClicked: console.warn("framefix-record-stop")
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Wake phrase"; color: "#d3dfee" }
            TextField {
                id: wake
                Layout.fillWidth: true
                maximumLength: 48
                text: Qt.application.arguments[Qt.application.arguments.length - 4]
                placeholderText: "English words, e.g. Hey Atlas"
                validator: RegularExpressionValidator { regularExpression: /[A-Za-z]+( [A-Za-z]+)*/ }
                onAccepted: saveWake.clicked()
            }
            Button {
                id: saveWake
                text: "Apply"
                enabled: wake.acceptableInput
                onClicked: console.warn("framefix-wake " + wake.text)
            }
            Button {
                text: "Reset to Xbox"
                onClicked: { wake.text = "Xbox"; saveWake.clicked() }
            }
        }
        FolderListModel {
            id: splitAudio
            folder: Qt.application.arguments[Qt.application.arguments.length - 3]
            nameFilters: ["separate-frame-mic"]
            showDirs: false
        }
        CheckBox {
            id: splitMic
            text: "Separate game and Frame mic tracks"
            palette.windowText: "#d3dfee"
            enabled: splitAudio.status === FolderListModel.Ready
            checked: splitAudio.count > 0
            nextCheckState: function() {
                console.warn(checked ? "framefix-split-off" : "framefix-split-on")
                return checkState
            }
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: [["double-click", "Right trigger double-click · bumper drag"],
                        ["stick-dictation", "Right stick click to start or finish dictation"],
                        ["live-dictation", "Live dictation (experimental)"]]
                delegate: CheckBox {
                    id: controllerOption
                    required property var modelData
                    text: modelData[1]
                    palette.windowText: "#d3dfee"
                    FolderListModel {
                        id: preference
                        folder: splitAudio.folder
                        nameFilters: [controllerOption.modelData[0]]
                        showDirs: false
                    }
                    enabled: preference.status === FolderListModel.Ready
                    checked: preference.count > 0
                    nextCheckState: function() {
                        console.warn(modelData[0] + (checked ? "-off" : "-on"))
                        return checkState
                    }
                }
            }
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: ([["One screen", "one"], ["Both screens", "both"], ["Level windows", "level"],
                        ["Save workspace", "save"], ["Close workspace", "hide"], ["Reopen workspace", "reopen"],
                        ["Hide Steam window", "hide-steam"], ["Show Steam window", "show-steam"]])
                delegate: Button {
                    required property var modelData
                    text: modelData[0]
                    onClicked: console.warn("framefix-panel-" + modelData[1])
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Label { text: "iPad"; color: "#84ebcd"; Layout.fillWidth: true }
            Button {
                text: "Headset · Steam Link"
                onClicked: { console.warn("framefix-cast-stop"); headset.open() }
            }
            Button {
                text: "Desktop · Safari"
                onClicked: console.warn("framefix-cast-start")
            }
            Button {
                text: "Stop desktop"
                onClicked: console.warn("framefix-cast-stop")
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
