import QtQuick

Image {
    id: icon
    property string name: "x"
    property color color: Theme.muted
    property int size: 14
    width: size
    height: size
    sourceSize: Qt.size(size * 2, size * 2)
    smooth: true
    mipmap: true
    source: Theme.icon(name, color)
}
