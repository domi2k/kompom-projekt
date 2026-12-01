import QtQuick

Image {
    id: icon
    property string name: "x"
    property color color: Theme.muted
    property real stroke: 1.75
    property bool fill: false
    property int size: 14
    width: size
    height: size
    sourceSize: Qt.size(size * 2, size * 2)
    smooth: true
    mipmap: true
    source: Theme.icon(name, color, stroke, fill)
}
