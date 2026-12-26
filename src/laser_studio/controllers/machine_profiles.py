"""Machine profiles: list, choice, creation, update, deletion, and continuous memory of the layers and mechanical
settings of the active machine.
"""

import copy
import json
from dataclasses import dataclass
from collections.abc import Callable

from PyQt6.QtCore import QTimer

from laser_studio.i18n import tr

# Délai avant l'écriture sur disque après un changement de calque (ms) :
# regroupe les rafales de changements (saisie d'un nombre...).
PERSIST_DELAY_MS = 600


@dataclass
class ProfileFields:
    """What the machine profiles read and apply again in the window."""

    # Tous les champs d'un profil, tels qu'affichés (pages, matériaux,
    # calques).
    capture: Callable[[], dict]
    # Réapplique les champs d'un profil (sauf les calques).
    apply: Callable[[dict], None]
    # Réapplique les calques mémorisés : (calques, en_entier).
    apply_layers: Callable[[list, bool], None]
    # Ce qui est mémorisé en continu dans le profil actif : calques et
    # réglages mécaniques (décalage, surbalayage).
    memory: Callable[[], dict]
    # Après un changement de profil : résolution et qualité suivent la
    # focale.
    profile_selected: Callable[[], None]
    # Les calques liés suivent la focale validée.
    link_layers_to_focal: Callable[[], None]


class MachineProfilesController:
    """List of the machine profiles (`profiles`) and its actions.

        machines = MachineProfilesController(
            self, page.profile_combo, fields,
            save_settings=self.save_machine_settings,
        )
        page.profile_selected.connect(machines.on_selected)

    `combo`: the list of profiles (Engraver settings page). `fields`: see ProfileFields. `save_settings()`:
    writes the machine settings to disk (after a layer change).

    The layers and mechanical settings of the active machine are stored in its profile at each change
    (schedule_persist), once startup is finished (persist_ready).
    """

    def __init__(self, parent, combo, fields, save_settings, dialogs=None):
        # Boîtes de dialogue (UserDialogs) : celles de la fenêtre, ou un objet
        # qui répond à la place de l'utilisateur dans les tests.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(parent)
        self._dialogs = dialogs
        self._combo = combo
        self._fields = fields
        self._save_settings = save_settings
        self.profiles = []
        # Faux tant que le démarrage n'est pas terminé : avant, on
        # écraserait les calques enregistrés par ceux, par défaut, du
        # démarrage.
        self.persist_ready = False
        self._applying = False
        self._persist_timer = None
        # Fonctions appelées quand le profil affiché ou la liste change (add_listener) : macros filtrées
        # par profil, par exemple.
        self._listeners = []

    # -- liste

    def load(self, raw_json, last_name, default_profile):
        """Saved list (JSON), profile selected last time, and profile created if the list is empty. Applies the
        whole selected profile (layers included: no object is on the canvas yet at startup).

        Args:
            raw_json: saved list as JSON text, may be empty or invalid.
            last_name: name of the profile selected last time.
            default_profile: profile created when the list is empty.
        """
        try:
            self.profiles = json.loads(raw_json) if raw_json else []
        except (TypeError, ValueError):
            self.profiles = []
        if not self.profiles:
            self.profiles = [default_profile]
        self.refresh_combo(select_name=last_name)
        # refresh_combo sélectionne avec les signaux bloqués : on applique
        # donc nous-mêmes le profil sélectionné.
        index = self._combo.currentIndex()
        if 0 <= index < len(self.profiles):
            self.apply(self.profiles[index], full=True)

    def to_json(self):
        """The list of profiles as JSON text.

        Returns:
            The JSON text.
        """
        return json.dumps(self.profiles)

    def names(self):
        """Names of the profiles, in the order of the list.

        Returns:
            The list of names.
        """
        return [profile.get("name", "") for profile in self.profiles]

    def add_listener(self, callback):
        """`callback()` will be called at each change of the displayed profile or of the list.

        Args:
            callback: function without argument.
        """
        self._listeners.append(callback)

    def _notify(self):
        for callback in self._listeners:
            callback()

    def current_name(self):
        """Name of the selected profile, or None.

        Returns:
            The name, or None.
        """
        if self._combo.currentIndex() < 0:
            return None
        return self._combo.currentText()

    def refresh_combo(self, select_name=None):
        """Fill the list (signals blocked), and select `select_name` if it exists.

        Args:
            select_name: name of the profile to select, or None.
        """
        self._combo.blockSignals(True)
        self._combo.clear()
        for profile in self.profiles:
            self._combo.addItem(profile["name"])
        if select_name:
            index = self._combo.findText(select_name)
            if index >= 0:
                self._combo.setCurrentIndex(index)
        self._combo.blockSignals(False)
        self._notify()

    def current_profile(self):
        """Selected profile (dict), or None.

        Returns:
            The profile, or None.
        """
        index = self._current_index()
        return None if index is None else self.profiles[index]

    def _current_index(self):
        index = self._combo.currentIndex()
        return index if 0 <= index < len(self.profiles) else None

    # -- application

    def apply(self, profile, full=False):
        """Apply a profile: fields, then layers.

        The remembered layers are read BEFORE touching any field, and the continuous memory is suspended during
        the operation: changing the focal or the offset emits signals which would otherwise have written the
        layers of the OLD machine into the profile of the NEW one.

        Args:
            profile: profile dictionary.
            full: True to replace the whole list of layers.
        """
        saved_layers = copy.deepcopy(profile.get("layers"))
        self._applying = True
        try:
            self._fields.apply(profile)
        finally:
            self._applying = False
        self._fields.apply_layers(saved_layers, full)
        self._notify()

    def on_selected(self, index):
        """Profile chosen in the list.

        Args:
            index: index in the list, -1 or out of range is ignored.
        """
        if index < 0 or index >= len(self.profiles):
            return
        self.apply(self.profiles[index])
        self._fields.profile_selected()

    # -- actions

    def new_profile(self):
        """New profile, with the displayed settings."""
        name = self._dialogs.ask_text(tr("machine.new_title"), tr("machine.new_prompt"))
        if name is None or not name.strip():
            return
        profile = {"name": name.strip()}
        profile.update(self._fields.capture())
        self.profiles.append(profile)
        self.refresh_combo(select_name=profile["name"])

    def new_profile_from_catalog(self, model):
        """New profile from a model of the catalogue (models.machine_catalog.MachineModel): the displayed settings,
        replaced by what the manufacturer publishes (area, dot, maximum speed). Named after the model ("(2)",
        "(3)"… if it already exists), selected and applied.

        Args:
            model: model of the catalogue.

        Returns:
            The new profile.
        """
        names = set(self.names())
        name, number = model.title, 2
        while name in names:
            name, number = f"{model.title} ({number})", number + 1
        profile = {"name": name}
        profile.update(self._fields.capture())
        profile.update(model.profile_values())
        self.profiles.append(profile)
        self.refresh_combo(select_name=name)
        self.apply(profile)
        self._fields.profile_selected()
        return profile

    def update_profile(self):
        """Save the displayed settings into the selected profile."""
        index = self._current_index()
        if index is None:
            return
        name = self.profiles[index]["name"]
        updated = self._fields.capture()
        updated["name"] = name
        self.profiles[index] = updated
        # Le pas de remplissage des calques suit la focale validée : plus
        # besoin de lier chaque calque à la main.
        self._fields.link_layers_to_focal()
        self._dialogs.info(tr("machine.updated_title"), tr("machine.updated_body").format(name=name))

    def delete_profile(self):
        """Delete the selected profile (never the last one)."""
        index = self._current_index()
        if index is None:
            return
        if len(self.profiles) <= 1:
            self._dialogs.warning(tr("machine.cannot_delete_title"), tr("machine.cannot_delete_body"))
            return
        name = self.profiles[index]["name"]
        if self._dialogs.confirm_yes_no(tr("machine.delete_title"), tr("machine.delete_body").format(name=name)):
            self.profiles.pop(index)
            self.refresh_combo()

    # -- mémoire continue

    def store_memory(self):
        """Store the displayed layers and mechanical settings into the active profile (in memory; written to disk by
        save_settings).
        """
        if self._applying:
            return
        index = self._current_index()
        if index is not None:
            self.profiles[index].update(self._fields.memory())

    def schedule_persist(self, *_args):
        """A layer or a mechanical setting changed: stored at once into the active profile (if the machine is
        changed right after, it is already in ITS profile), written to disk shortly after.

        Args:
            _args: arguments of the signal, ignored.
        """
        if not self.persist_ready or self._applying:
            return
        self.store_memory()
        if self._persist_timer is None:
            self._persist_timer = QTimer()
            self._persist_timer.setSingleShot(True)
            self._persist_timer.setInterval(PERSIST_DELAY_MS)
            self._persist_timer.timeout.connect(self._save_settings)
        self._persist_timer.start()
