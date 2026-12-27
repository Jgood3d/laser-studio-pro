"""Entry point of the real time event stream (SSE). The work is done by events.py."""
from apiflask import APIBlueprint, abort
from flask import Response, current_app

from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.events import MAX_SUBSCRIBERS, TooManySubscribers, stream

events = APIBlueprint("events", __name__, url_prefix=API_PREFIX, tag="Événements")


@events.get("/events")
@events.auth_required(auth)
@events.doc(summary="Flux d'événements temps réel (Server-Sent Events)",
            description="D'abord « snapshot » (état complet, aussi à chaque reconnexion), puis machine.state, "
                        "machine.position, job.progress, job.finished, machine.added / removed, port.added / "
                        f"removed, file.added / removed, system.warning. {MAX_SUBSCRIBERS} clients au plus.",
            responses={200: {"description": "text/event-stream"},
                       503: "Trop de clients à l'écoute (too_many_listeners)"})
def event_stream():
    """Return the event stream.

    Returns:
        The server-sent events response.

    Raises:
        HTTPError: too many listeners (503).
    """
    bus = current_app.extensions["compagnon_events"]
    try:
        subscriber = bus.subscribe()
    except TooManySubscribers:
        abort(503, f"déjà {MAX_SUBSCRIBERS} clients à l'écoute", extra_data={"code": "too_many_listeners"})
    return Response(stream(bus, subscriber), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
