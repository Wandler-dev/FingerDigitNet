#ifndef MAINWINDOW_H
#define MAINWINDOW_H
#define PY_SSIZE_T_CLEAN  // 避免Python的size_t定义冲突
#include <Python.h>
#include <QWidget>
#include <QLabel>
#include <QPushButton>
#include <QSlider>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QFrame>
#include <QTimer>
#undef slots
#include <torch/torch.h>
#include <torch/script.h>
#define slots Q_SLOTS
#include <opencv2/opencv.hpp>

QT_BEGIN_NAMESPACE
namespace Ui { class MainWindow; }
QT_END_NAMESPACE

class MainWindow : public QWidget
{
    Q_OBJECT

public:
    MainWindow(QWidget *parent = nullptr);
    ~MainWindow();

private slots:
    void toggleDrawingMode(bool checked);
    void toggleEraserMode(bool checked);
    void updateBrushSize(int size);
    void clearCanvas();
    void recognizeDigit();
    void selectColor();
    void updateDisplay();

private:
    Ui::MainWindow *ui;
    QLabel *videoLabel;
    QLabel *canvasLabel;
    QLabel *probabilityLabel;
    QPushButton *modeButton;
    QPushButton *eraserButton;
    QPushButton *clearButton;
    QPushButton *recognizeButton;
    QPushButton *colorButton;
    QSlider *sizeSlider;
    cv::VideoCapture cap;
    cv::Mat canvas;
    torch::jit::script::Module model;
    PyObject *mediaPipeModule;
    PyObject *handTrackingObject;
    QTimer *timer;
};
#endif // MAINWINDOW_H
