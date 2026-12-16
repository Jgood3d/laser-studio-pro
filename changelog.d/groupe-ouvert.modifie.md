**Groupe ouvert plus clair.** Pendant qu'un groupe est ouvert (double-clic), le reste du dessin est estompé et ne se clique plus. Ce qui est dessiné ou collé entre dans le groupe, et un groupe dans le groupe s'ouvre aussi.
Code : `models/vector_document.py` (`open_group`, `is_outside`), `ui/vector_editor/item.py` (`set_outside`), `ui/vector_editor/document_items.py`. Tests : `test_open_group.py`.
