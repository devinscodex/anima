"""Anima Angle Reference. model.py works without Qt or Krita; this registers the docker inside Krita."""
try:
    from krita import DockWidgetFactory, DockWidgetFactoryBase, Krita
except ImportError:
    pass  # tests and screenshots run outside Krita
else:
    from .docker import AngleRefDocker

    Krita.instance().addDockWidgetFactory(DockWidgetFactory(
        "anima_angleref", DockWidgetFactoryBase.DockPosition.DockRight
        if hasattr(DockWidgetFactoryBase, "DockPosition") else DockWidgetFactoryBase.DockRight,
        AngleRefDocker))
