import QtQuick
import Measure
import UI

// Two scans: the empty platform, then a cube of known size.
ModalDialog {
    id: dlg
    title: "Calibration"
    visible: AppState.calibrationOpen
    onClosed: AppState.calibrationOpen = false
    readonly property bool scanning: Device.phase === "scanning"
    readonly property bool busy: scanning || Device.phase === "processing"

    component Line: Text {
        width: parent.width
        color: Theme.muted
        wrapMode: Text.Wrap
        font.family: Theme.sans
        font.pixelSize: 13
    }

    Line {
        readonly property var c: Device.calibration
        text: c ? "In use: side offset " + AppState.fmt(c.side_offset_cm, 1, true) + " cm, top baseline " + c.top_baseline_cm.toFixed(1) + " cm, background " + c.side_background_cm.toFixed(0) + " cm" : "Not calibrated"
    }
    Line {
        text: Device.emptyScanned ? "Step 2 of 2. Put the " + Device.settings.cube_size_cm + " cm cube over the centre of the platform. Its size can be changed in Settings." : "Step 1 of 2. Take everything off the platform."
    }
    ProgressLine { width: parent.width; value: dlg.scanning ? Device.angle / 360 : dlg.busy ? 1 : 0; pulse: Device.phase === "processing" }
    Line { visible: text !== ""; text: Device.message }
    UiButton {
        width: parent.width
        text: dlg.scanning ? "Stop" : dlg.busy ? "Calculating…" : Device.emptyScanned ? "Scan cube" : "Scan empty platform"
        enabledState: dlg.scanning || Device.phase === "idle" || Device.phase === "completed"
        onClicked: dlg.scanning ? Device.stop() : Device.emptyScanned ? Device.scanCube() : Device.scanEmpty()
    }
}
