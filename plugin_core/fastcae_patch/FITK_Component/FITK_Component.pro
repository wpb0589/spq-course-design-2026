TEMPLATE = subdirs

# 保留通用组件；B2 原生界面（GUIFrame/GUIWidget）需要 FITKRadiossData（树控件/结果树引用其类），
# 已加回。FITKRadiossRadIO / FITKRadiossLSDynaTransfer / FITKRadiossDataIOHDF5 仍不编。
SUBDIRS += \
    $$PWD/FITKCompMessageWidget \
    $$PWD/FITKWidget \
    $$PWD/FITKRenderWindowVTK \
    $$PWD/FITKGeoCompOCC \
    $$PWD/FITKPlotWindow \
    $$PWD/FITKGmshExeDriver \
    $$PWD/FITKGmshMshIO \
    $$PWD/FITKGeoOCCIOHDF5 \
    $$PWD/FITKMeshIO \
    $$PWD/FITKRadiossData \
    $$PWD/FITKRadiossRadIO \
    $$PWD/FITKRadiossLSDynaTransfer \
    $$PWD/FITKRadiossDataIOHDF5 \

CONFIG += ordered
