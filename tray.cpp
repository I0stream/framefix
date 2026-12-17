#include <unistd.h>
#include <QApplication>
#include <QDBusConnection>
#include <QDir>
#include <QMenu>
#include <QPainter>
#include <QProcess>
#include <QSystemTrayIcon>

static QIcon voiceIcon() {
    QIcon icon;
    for (int size : {16,22,24,32,48,64}) {
        QPixmap pix(size,size);
        pix.fill(Qt::transparent);
        QPainter p(&pix);
        p.setRenderHint(QPainter::Antialiasing);
        p.scale(size/32.,size/32.);
        p.setPen(Qt::NoPen);
        p.setBrush(QColor("#84e5cc"));
        p.drawRoundedRect(QRectF(1,2,30,25),7,7);
        p.drawPolygon(QPolygonF{{6,24},{6,31},{15,24}});
        p.setPen(QPen(QColor("#111925"),2.6,Qt::SolidLine,Qt::RoundCap));
        for (int i=0;i<5;i++) {
            const int height[]={2,5,8,4,2};
            p.drawLine(6+5*i,14-height[i],6+5*i,14+height[i]);
        }
        p.end();
        icon.addPixmap(pix);
    }
    return icon;
}

int main(int argc,char **argv) {
    QApplication app(argc,argv);
    app.setApplicationName("Framefix Voice Commands");
    app.setDesktopFileName("framefix-commands");
    app.setQuitOnLastWindowClosed(false);
    if (argc!=2) return 2;
    const QString root=QString::fromLocal8Bit(argv[1]);
    const bool test=root=="--test";
    if (!test && qEnvironmentVariable("XDG_RUNTIME_DIR")!=QString("/run/user/%1/frametop").arg(getuid())) return 3;
    auto bus=QDBusConnection::sessionBus();
    if (!test && !bus.registerService("org.framefix.CommandsTray")) return bus.isConnected()?0:4;
    QSystemTrayIcon tray(voiceIcon());
    tray.setToolTip("Framefix Voice Commands");
    QProcess opener;
    auto open=[&](bool center){
        if (opener.state()!=QProcess::NotRunning) return;
        opener.start("/usr/bin/python3",{root+"/panels.py",center?"center":"open","framefix-commands"});
    };
    QMenu menu;
    menu.addAction("Show voice commands",[&]{open(false);});
    menu.addAction("Center commands",[&]{open(true);});
    menu.addSeparator();
    menu.addAction("Hide icon until next session",&app,&QApplication::quit);
    tray.setContextMenu(&menu);
    QObject::connect(&tray,&QSystemTrayIcon::activated,[&](auto reason){
        if (reason==QSystemTrayIcon::Trigger) open(false);
        if (reason==QSystemTrayIcon::MiddleClick) open(true);
    });
    if(test) return tray.icon().isNull() || menu.actions().size()!=4;
    tray.show();
    return app.exec();
}
