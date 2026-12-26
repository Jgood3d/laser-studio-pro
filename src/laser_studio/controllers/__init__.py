"""Logic of the application, moved out of the main window.

Each controller is an ordinary Python object: it receives at construction what it needs (a page, the layers,
functions of the window...), and the window plugs the interface signals into its methods. It gradually replaces
the mixins of FullLaserStudio.
"""
