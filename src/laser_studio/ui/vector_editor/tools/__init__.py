"""Mouse tools of the vector canvas (VectorCanvasView): each keeps its state and handles the events of its mode; the
canvas hands over to them, in the priority order of its handlers (mousePressEvent, mouseMoveEvent,
mouseReleaseEvent, keyPressEvent).

- snapping.EndpointSnap: snapping to the ends and vertices of paths, yellow mark;
- drawing.DrawingTool: line, rectangle (3 points), circle, ellipse, dimensions from the keyboard;
- measure.MeasureTool: distance between two points, annotations;
- node_edit.NodeEditor: vertices of a path (move, add, delete);
- moving.MoveTool: grouped move of the selection (magnetic grid), panning.
"""
