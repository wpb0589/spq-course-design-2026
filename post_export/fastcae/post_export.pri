# post_export FastCAE 对接源码（王嘉程）
# 用法（二选一）：
#   1) 把 post_export/fastcae/ 下 4 个源码文件复制到 FITK_Apps/AppBeamBridge/AppBeamBridge/，
#      在 AppBeamBridge.pri 的 HEADERS/SOURCES 中追加对应文件；
#   2) 或在 AppBeamBridge.pro 中直接 include(<仓库根>/post_export/fastcae/post_export.pri)。
# 注意：AppBeamBridge 需要额外链接 FITKPlotWindow（依赖 Qwt），详见同目录 README.md。

HEADERS += \
    $$PWD/FITKPostExportData.h \
    $$PWD/FITKPostExportWidget.h

SOURCES += \
    $$PWD/FITKPostExportData.cpp \
    $$PWD/FITKPostExportWidget.cpp

INCLUDEPATH += $$PWD
