TEMPLATE = subdirs

# AppBeamBridge 工程骨架：保留 FastCAE 内核/接口/组件与 GUIFrame/GUIWidget/GUIDialog/Operators*，
# 去掉 Radioss 应用/服务端/HTTP/图形数据适配等子工程；AppBeamBridge 自有的求解与主流程代码在 AppBeamBridge/ 下。
SUBDIRS += \
    $$PWD/AppBeamBridge \
    $$PWD/FITK_Kernel \
    $$PWD/FITK_Interface \
    $$PWD/FITK_Component \
    $$PWD/GUIFrame \
    $$PWD/GUIWidget \
    $$PWD/GUIDialog \
    $$PWD/OperatorsInterface \
    $$PWD/OperatorsModel \
    $$PWD/OperatorsGUI

CONFIG += ordered
