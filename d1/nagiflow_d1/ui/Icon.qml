import QtQuick

Canvas {
    id: icon
    property string name: "play"
    property color ink: Theme.ink
    implicitWidth: 20
    implicitHeight: 20
    onNameChanged: requestPaint()
    onInkChanged: requestPaint()
    onPaint: {
        let c = getContext("2d"); c.reset(); c.scale(width / 24, height / 24);
        c.strokeStyle = ink; c.fillStyle = ink; c.lineWidth = 1.6; c.lineCap = "round"; c.lineJoin = "round";
        function line(x1,y1,x2,y2) { c.beginPath(); c.moveTo(x1,y1); c.lineTo(x2,y2); c.stroke(); }
        if (name === "play") { c.beginPath(); c.moveTo(8,5); c.lineTo(19,12); c.lineTo(8,19); c.closePath(); c.fill(); }
        else if (name === "pause") { c.fillRect(7,5,3,14); c.fillRect(14,5,3,14); }
        else if (name === "previous" || name === "next") {
            let d = name === "next" ? 1 : -1; c.beginPath(); c.moveTo(12-d*4,6); c.lineTo(12+d*3,12); c.lineTo(12-d*4,18); c.stroke(); line(12+d*6,6,12+d*6,18);
        } else if (name === "plus") { line(12,5,12,19); line(5,12,19,12); }
        else if (name === "minus") { line(5,12,19,12); }
        else if (name === "search") { c.beginPath(); c.arc(10,10,6,0,Math.PI*2); c.stroke(); line(15,15,20,20); }
        else if (name === "export") { line(12,4,12,15); line(8,8,12,4); line(16,8,12,4); c.beginPath(); c.moveTo(5,13); c.lineTo(5,20); c.lineTo(19,20); c.lineTo(19,13); c.stroke(); }
        else if (name === "folder") { c.beginPath(); c.moveTo(3,7); c.lineTo(10,7); c.lineTo(12,10); c.lineTo(21,10); c.lineTo(20,20); c.lineTo(3,20); c.closePath(); c.stroke(); }
        else if (name === "undo" || name === "redo") { let d = name === "undo" ? 1 : -1; c.beginPath(); c.moveTo(12-d*7,10); c.bezierCurveTo(12+d*10,6,12+d*10,21,12+d*1,19); c.stroke(); line(12-d*7,10,12-d*3,5); line(12-d*7,10,12-d*1,12); }
        else if (name === "audio") { for(let i=0;i<5;i++) { let h = [4,10,16,10,4][i]; line(4+i*4,12-h/2,4+i*4,12+h/2); } }
        else if (name === "caption") { c.strokeRect(3,5,18,14); line(6,10,18,10); line(6,14,14,14); }
        else if (name === "module") { c.strokeRect(4,4,6,6); c.strokeRect(14,4,6,6); c.strokeRect(4,14,6,6); c.strokeRect(14,14,6,6); }
        else if (name === "image") { c.strokeRect(3,4,18,16); c.beginPath(); c.moveTo(4,18); c.lineTo(10,11); c.lineTo(14,15); c.lineTo(17,12); c.lineTo(20,16); c.stroke(); c.beginPath(); c.arc(16,8,1.5,0,7); c.fill(); }
        else if (name === "wave") { for(let i=0;i<3;i++) { c.beginPath(); c.moveTo(2,6+i*6); c.bezierCurveTo(6,1+i*6,10,11+i*6,14,6+i*6); c.bezierCurveTo(17,3+i*6,19,4+i*6,22,6+i*6); c.stroke(); } }
        else if (name === "check") { c.beginPath(); c.moveTo(5,12); c.lineTo(10,17); c.lineTo(19,7); c.stroke(); }
    }
}
