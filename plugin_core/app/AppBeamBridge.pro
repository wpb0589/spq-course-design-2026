TEMPLATE    =  app
CONFIG     +=  c++11
CONFIG     +=  qt
TARGET      =  AppBeamBridge
QT         +=  core widgets gui svg

include(./AppBeamBridge.pri)
include(./fastcae/post_export.pri)

win32{

    msvc {
        QMAKE_CXXFLAGS += /utf-8
    }

    INCLUDEPATH    +=  ./   \
                       ../   \
                       ../OperatorsModel \
                       ./fastcae \
                       ../Tools/Win64/SARibbon/include/SARibbon-2.0.1/

    Release:CONFIG            +=  console
    Release:DESTDIR         = ../output/bin
    Release:MOC_DIR         = ../generate/AppBeamBridge/release/moc
    Release:RCC_DIR         = ../generate/AppBeamBridge/release/rcc
    Release:UI_DIR          = ../generate/AppBeamBridge/release/qui
    Release:OBJECTS_DIR     = ../generate/AppBeamBridge/release/obj
    Release:LIBS +=  \
        -L../output/bin  \
        -L../Tools/Win64/SARibbon/lib \
        -lFITKAppFramework \
        -lFITKCore \
        -lGUIFrame \
        -lGUIWidget \
        -lFITKWidget \
        -lFITKCompMessageWidget \
        -lFITKPlotWindow \
        -lFITKInterfaceGeometry \
        -lFITKInterfaceModel \
        -lFITKRadiossData \
        -lFITKRenderWindowVTK \
        -lFITKGeoCompOCC \
        -lFITKGmshExeDriver \
        -lFITKGmshMshIO \
        -lFITKRadiossRadIO \
        -lFITKRadiossLSDynaTransfer \
        -lFITKRadiossDataIOHDF5 \
        -lFITKGeoOCCIOHDF5 \
        -lFITKNastranBDFIO \
        -lFITKAbaqusRadiossDataMapper \
        -lFITKMeshIO \
        -lFITKAbaqusIOINP \
        -lFITKInterfaceIO \
        -lFITKInterfacePhysics \
        -lFITKInterfaceStructuralPost \
        -lFITKInterfaceMesh \
        -lFITKVTKAlgorithm \
        -lFITKAdaptor \
        -lOperatorsInterface \
        -lOperatorsModel \
        -lOperatorsGUI \
        -lSARibbonBar

    Debug:CONFIG            +=  console
    Debug:DESTDIR         = ../output/bin_d
    Debug:MOC_DIR         = ../generate/AppBeamBridge/debug/moc
    Debug:RCC_DIR         = ../generate/AppBeamBridge/debug/rcc
    Debug:UI_DIR          = ../generate/AppBeamBridge/debug/qui
    Debug:OBJECTS_DIR     = ../generate/AppBeamBridge/debug/obj
    Debug:LIBS +=  \
        -L../output/bin_d  \
        -L../Tools/Win64/SARibbon/libd \
        -lFITKAppFramework \
        -lFITKCore \
        -lGUIFrame \
        -lGUIWidget \
        -lFITKWidget \
        -lFITKCompMessageWidget \
        -lFITKPlotWindow \
        -lFITKInterfaceGeometry \
        -lFITKInterfaceModel \
        -lFITKRadiossData \
        -lFITKRenderWindowVTK \
        -lFITKGeoCompOCC \
        -lFITKGmshExeDriver \
        -lFITKGmshMshIO \
        -lFITKRadiossRadIO \
        -lFITKRadiossLSDynaTransfer \
        -lFITKRadiossDataIOHDF5 \
        -lFITKGeoOCCIOHDF5 \
        -lFITKNastranBDFIO \
        -lFITKAbaqusRadiossDataMapper \
        -lFITKMeshIO \
        -lFITKAbaqusIOINP \
        -lFITKInterfaceIO \
        -lFITKInterfacePhysics \
        -lFITKInterfaceStructuralPost \
        -lFITKInterfaceMesh \
        -lFITKVTKAlgorithm \
        -lFITKAdaptor \
        -lOperatorsInterface \
        -lOperatorsModel \
        -lOperatorsGUI \
        -lSARibbonBard

    message("Windows AppBeamBridge generated")
}

unix{

    INCLUDEPATH    +=  ./   \
                        ../

    CONFIG          +=  console
    DESTDIR         =  ../output/bin
    MOC_DIR         =  ../generate/AppBeamBridge/release/moc
    UI_DIR          =  ../generate/AppBeamBridge/release/qui
    RCC_DIR         =  ../generate/AppBeamBridge/release/rcc
    OBJECTS_DIR     =  ../generate/AppBeamBridge/release/obj
    LIBS += \
        -L../output/bin \
        -lFITKAppFramework \
        -lFITKCore

    message("Linux AppBeamBridge generated")
}
