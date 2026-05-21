QT       += core gui

QMAKE_PROJECT_DEPTH = 0

greaterThan(QT_MAJOR_VERSION, 4): QT += widgets

TARGET = HandwritingRecognitionSystem

TEMPLATE = app

CONFIG += c++17

# OpenCV路径配置
INCLUDEPATH += $$PWD/3rdparty/opencv/build/include  # 头文件路径保持不变
# 根据构建模式选择不同的库
debug {
    LIBS += -L$$PWD/3rdparty/opencv/build/lib -lopencv_world4110d
} else {
    LIBS += -L$$PWD/3rdparty/opencv/build/lib -lopencv_world4110
}


# 添加 Python 相关设置
INCLUDEPATH += $$PWD/3rdparty/python3.9/include
LIBS += -L$$PWD/3rdparty/python3.9/libs


# Libtorch库路径和链接选项
INCLUDEPATH += $$PWD/3rdparty/libtorch/include
INCLUDEPATH += $$PWD/3rdparty/libtorch/include/torch/csrc/api/include
LIBS += -L$$PWD/3rdparty/libtorch/lib
# CPU版本的基本库
LIBS += -ltorch \
        -lc10 \
        -ltorch_cpu \
        -lfmt \
        -lpthreadpool \
        -lkineto


# 添加numpy头文件路径
INCLUDEPATH += $$PWD/3rdparty/numpy/include

# 自动部署 LibTorch DLL
win32 {
    LIBTORCH_PATH = $$PWD/3rdparty/libtorch  # 相对于.pro文件的路径
    deploy_libtorch.files = $$LIBTORCH_PATH/bin/*.dll
    deploy_libtorch.path = $$OUT_PWD
    QMAKE_POST_LINK += $$QMAKE_COPY $$deploy_libtorch.files $$deploy_libtorch.path
}

# 自动部署 OpenCV DLL
win32 {
    OPENCV_PATH = $$PWD/3rdparty/opencv/build  # 相对于.pro文件的路径
    deploy_opencv.files = $$OPENCV_PATH/bin/*.dll
    deploy_opencv.path = $$OUT_PWD
    QMAKE_POST_LINK += $$QMAKE_COPY $$deploy_opencv.files $$deploy_opencv.path
}

# 自动部署 Python DLL
win32 {
    PYTHON_PATH = $$PWD/3rdparty/python3.9/DLLs  # 相对于.pro文件的路径
    deploy_python.files = $$PYTHON_PATH/python39.dll $$PYTHON_PATH/python3.dll
    deploy_python.path = $$OUT_PWD
    QMAKE_POST_LINK += $$QMAKE_COPY $$deploy_python.files $$deploy_python.path
}

SOURCES += \
    main.cpp \
    mainwindow.cpp

HEADERS += \
    mainwindow.h

FORMS += \
    mainwindow.ui

# Default rules for deployment.
qnx: target.path = /tmp/$${TARGET}/bin
else: unix:!android: target.path = /opt/$${TARGET}/bin
!isEmpty(target.path): INSTALLS += target

RESOURCES += \
    resources.qrc
