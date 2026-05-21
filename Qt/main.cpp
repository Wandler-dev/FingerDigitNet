#include "mainwindow.h"

#include <QApplication>

int main(int argc, char *argv[])
{
    QApplication a(argc, argv);
    a.setApplicationName("手写数字识别系统");
    a.setApplicationVersion("1.0");

    // 设置全局字体，确保中文显示正常
    QFont font("SimHei");
    a.setFont(font);

    MainWindow w;
    w.show();
    return a.exec();
}
