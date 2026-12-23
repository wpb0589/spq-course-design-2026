TEMPLATE    =  lib
CONFIG     +=  c++11 qt
QT         +=  core widgets gui
DEFINES    +=  FITKMeshIO_API

unix:!mac{ QMAKE_LFLAGS += "-Wl,-rpath,\'\$$ORIGIN/\'" }

include($$PWD/FITKMeshIO.pri)
include($$PWD/hdf5.pri)

BUILD_DIR = $$PWD/../../

win32
{
    QMAKE_CXXFLAGS += /MP
    
    INCLUDEPATH    +=  ./   \
                       ../  \
                       ../../ \
}

win32
{
Debug:TARGET       =  FITKMeshIO
Debug:CONFIG      +=  console
Debug:DESTDIR      =  $$BUILD_DIR/output/bin_d
Debug:MOC_DIR      =  $$BUILD_DIR/generate/FITKMeshIO/debug/moc
Debug:RCC_DIR      =  $$BUILD_DIR/generate/FITKMeshIO/debug/rcc
Debug:UI_DIR       =  $$BUILD_DIR/generate/FITKMeshIO/debug/qui
Debug:OBJECTS_DIR  =  $$BUILD_DIR/generate/FITKMeshIO/debug/obj
Debug:LIBS +=  \
    -L../../output/bin_d \
    -lFITKCore \
    -lFITKAppFramework \
    -lFITKInterfaceMesh \
    -lFITKInterfaceModel \
    -lFITKInterfaceIO \
    -lFITKAdaptor \

Debug:message("Windows FITKMeshIO generated")
}

win32
{
Release:TARGET          = FITKMeshIO
Release:DESTDIR         = $$BUILD_DIR/output/bin
Release:MOC_DIR         = $$BUILD_DIR/generate/FITKMeshIO/release/moc
Release:RCC_DIR         = $$BUILD_DIR/generate/FITKMeshIO/release/rcc
Release:UI_DIR          = $$BUILD_DIR/generate/FITKMeshIO/release/qui
Release:OBJECTS_DIR     = $$BUILD_DIR/generate/FITKMeshIO/release/obj
Release:LIBS +=  \
    -L../../output/bin  \
    -lFITKCore \
    -lFITKAppFramework \
    -lFITKInterfaceMesh \
    -lFITKInterfaceModel \
    -lFITKInterfaceIO \
    -lFITKAdaptor \

Release:message("Windows FITKMeshIO generated")
}

unix{

INCLUDEPATH    +=   ./  \
                    ../ \
                    ../../ \
                    
TARGET          = FITKMeshIO
CONFIG          += console
CONFIG          += plugin
DESTDIR         = ../../output/bin
MOC_DIR         = ../../generate/FITKMeshIO/release/moc
UI_DIR          = ../../generate/FITKMeshIO/release/qui
RCC_DIR         = ../../generate/FITKMeshIO/release/rcc
OBJECTS_DIR     = ../../generate/FITKMeshIO/release/obj
LIBS += \
    -L../../output/bin \
    -lFITKCore \
    -lFITKAppFramework \
    -lFITKInterfaceMesh \
    -lFITKInterfaceModel \
    -lFITKInterfaceIO \
    -lFITKAdaptor \

message("Linux FITKMeshIO generated")
}

